"""
cab_ob_shadow.py — CAB Track B: SMC Order Block SHADOW runner
==============================================================
Shadow-mode order block entry detector running alongside Track A
(magic 999555). Magic 999666 is reserved in config.json.

SHADOW MODE ONLY: detects signals, logs virtual fills, places NO
real orders. Activation requires 30+ virtual fills with positive
avg P&L (see research/cab_ob_shadow_analysis.py) AND minimum
2 weeks of Track A exit-fix measurement.

Research basis: cab_sweep_results.txt Step 3 — SL_HIT cohort
WR 90.7%, avg +$21.13. Order block entries catch momentum
continuation at the origin of the move, not after delay.

GATEWAY:
  Accepts gateway=None (standalone) or MT5Gateway instance (unified).
  Same class-based pattern as CABEntryEngine in cab_entry.py.
"""

import MetaTrader5 as mt5
import os
import time
import logging
from datetime import datetime
from logging.handlers import RotatingFileHandler


# ── Tunables (mirror OrderBlockDetector defaults) ──────────────────────────
H4_BARS_FETCH = 60       # H4 bars pulled per detect() cycle
MIN_BARS      = 30       # refuse to classify on thinner history


def _as_ohlc_list(rates):
    """Normalise copy_rates output to [{time,open,high,low,close}].
    Accepts numpy structured arrays, list-of-tuples
    (time,open,high,low,close,...) and list-of-dicts.
    Raises ValueError on anything unusable."""
    if rates is None:
        raise ValueError("rates is None")
    try:
        import numpy as _np
        is_struct = (isinstance(rates, _np.ndarray)
                     and rates.dtype.names is not None)
    except Exception:
        is_struct = False
    out = []
    if is_struct:
        for r in rates:
            out.append({"time":  int(r["time"]),
                        "open":  float(r["open"]),
                        "high":  float(r["high"]),
                        "low":   float(r["low"]),
                        "close": float(r["close"])})
    else:
        rows = list(rates)
        for r in rows:
            if isinstance(r, dict):
                out.append({"time":  int(r["time"]),
                            "open":  float(r["open"]),
                            "high":  float(r["high"]),
                            "low":   float(r["low"]),
                            "close": float(r["close"])})
            else:
                if len(r) < 5:
                    raise ValueError("rate row too short")
                out.append({"time":  int(r[0]),
                            "open":  float(r[1]),
                            "high":  float(r[2]),
                            "low":   float(r[3]),
                            "close": float(r[4])})
    if not out:
        raise ValueError("rates empty")
    return out


def _wilder_atr(bars, period=14):
    """Wilder-smoothed ATR series (recursive pattern mirroring
    MarketPulseEngine._wilder_adx in shared_intelligence.py:
    seed + prev - prev/p + current).
    NOTE: _smooth_dm there seeds with the SUM (harmless inside ADX
    ratios where the scale cancels). For a standalone ATR *level*
    the seed must be the MEAN — otherwise the value runs ~14x hot
    and the 1.5x impulse gate / 2.5x SL / 5.0x TP math below would
    be scaled 14x off true ATR. Standard Wilder's ATR is used:
    first value = SMA of first `period` TRs, then recursive.
    Returns list aligned with bars[1:]; last element is current ATR."""
    trs = []
    for i in range(1, len(bars)):
        trs.append(max(bars[i]["high"] - bars[i]["low"],
                       abs(bars[i]["high"] - bars[i - 1]["close"]),
                       abs(bars[i]["low"] - bars[i - 1]["close"])))
    if len(trs) < period:
        raise ValueError("insufficient bars for ATR(%d)" % period)
    atr = [0.0] * len(trs)
    atr[period - 1] = sum(trs[:period]) / period
    for i in range(period, len(trs)):
        atr[i] = (atr[i - 1] * (period - 1) / period
                  + trs[i] / period)
    return atr


def _fmt_bar_time(ts):
    return datetime.utcfromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M")


class OrderBlockDetector:
    """
    Detects order block zones on H4 bars for a single symbol.
    Stateless per call — recomputes from fresh H4 data each cycle.
    """

    def __init__(self, symbol: str, gateway=None,
                 atr_period: int = 14,
                 impulse_atr_mult: float = 1.5,
                 impulse_min_bars: int = 2,
                 impulse_max_bars: int = 5,
                 ob_expiry_bars: int = 10):
        self.symbol = symbol
        self._gw = gateway
        self.atr_period = atr_period
        self.impulse_atr_mult = impulse_atr_mult
        self.impulse_min_bars = impulse_min_bars
        self.impulse_max_bars = impulse_max_bars
        self.ob_expiry_bars = ob_expiry_bars
        self.logger = logging.getLogger(
            f"CAB_OB.{symbol}")

    @property
    def _api(self):
        return self._gw if self._gw is not None else mt5

    def _bar_dir(self, bar):
        if bar["close"] > bar["open"]:
            return 1
        if bar["close"] < bar["open"]:
            return -1
        return 0  # doji breaks runs

    def detect(self) -> list:
        """
        Returns list of active OrderBlock dicts.
        Each dict contains:
          symbol, direction (BUY/SELL),
          ob_high, ob_low,
          ob_candle_time,
          impulse_start_time,
          impulse_end_time,
          bars_since_impulse,
          atr_at_detection,
          is_entry_triggered (bool — price currently in zone)
        Returns empty list on any error.
        """
        try:
            rates = self._api.copy_rates_from_pos(
                self.symbol, mt5.TIMEFRAME_H4, 0, H4_BARS_FETCH)
            bars = _as_ohlc_list(rates)
            if len(bars) < MIN_BARS:
                return []
            atr_series = _wilder_atr(bars, self.atr_period)
            atr = float(atr_series[-1])
            if atr <= 0:
                return []

            # Current price: live tick mid, else last bar close.
            try:
                tick = self._api.symbol_info_tick(self.symbol)
                current_price = ((tick.ask + tick.bid) / 2
                                 if tick is not None else bars[-1]["close"])
            except Exception:
                current_price = bars[-1]["close"]

            # Pattern scan over CLOSED bars only (forming bar excluded).
            closed = bars[:-1]
            dirs = [self._bar_dir(b) for b in closed]

            # Maximal consecutive same-direction runs (dojis break runs).
            runs = []
            i = 0
            while i < len(closed):
                if dirs[i] == 0:
                    i += 1
                    continue
                j = i
                while j + 1 < len(closed) and dirs[j + 1] == dirs[i]:
                    j += 1
                runs.append((dirs[i], i, j))
                i = j + 1

            obs = []
            for direction, run_start, run_end in runs:
                run_len = run_end - run_start + 1
                if run_len < self.impulse_min_bars:
                    continue
                # Impulse = first min(len, max) bars of the run
                # (origin of the move, not its tail).
                imp_end = min(run_start + self.impulse_max_bars - 1, run_end)
                impulse = closed[run_start:imp_end + 1]
                imp_range = (max(b["high"] for b in impulse)
                             - min(b["low"] for b in impulse))
                if imp_range <= self.impulse_atr_mult * atr:
                    continue
                # OB candle: bar immediately before the run, opposite side.
                if run_start < 1:
                    continue
                ob_bar = closed[run_start - 1]
                if direction == 1 and self._bar_dir(ob_bar) != -1:
                    continue
                if direction == -1 and self._bar_dir(ob_bar) != 1:
                    continue

                bars_since = (len(closed) - 1) - imp_end
                if bars_since >= self.ob_expiry_bars:
                    continue  # OB expired

                ob_high, ob_low = ob_bar["high"], ob_bar["low"]
                broken = False
                for b in closed[imp_end + 1:]:
                    if direction == 1 and b["close"] < ob_low:
                        broken = True
                        break
                    if direction == -1 and b["close"] > ob_high:
                        broken = True
                        break
                if broken:
                    continue  # zone broken

                obs.append({
                    "symbol": self.symbol,
                    "direction": "BUY" if direction == 1 else "SELL",
                    "ob_high": ob_high,
                    "ob_low": ob_low,
                    "ob_candle_time": _fmt_bar_time(ob_bar["time"]),
                    "impulse_start_time": _fmt_bar_time(impulse[0]["time"]),
                    "impulse_end_time": _fmt_bar_time(impulse[-1]["time"]),
                    "bars_since_impulse": bars_since,
                    "atr_at_detection": atr,
                    "is_entry_triggered": bool(ob_low <= current_price <= ob_high),
                })
            return obs
        except Exception as e:
            self.logger.debug(f"[{self.symbol}] detect error: {e}")
            return []


class CABOrderBlockShadow:
    """
    Shadow runner for CAB Track B.
    Detects order block entries and logs virtual fills.
    Places NO real orders. Magic 999666 reserved but unused.
    """

    MAGIC = 999666
    SHADOW_LOG_FILE = "logs/cab_ob_shadow.log"

    def __init__(self, symbols: list, gateway=None,
                 heartbeat_path: str = ""):
        self.symbols = symbols
        self._gw = gateway
        # Stored for API compatibility with CABEntryRunner; never written —
        # the shadow must not fake the Track A failover heartbeat.
        self.heartbeat_path = heartbeat_path
        self.detectors = {
            sym: OrderBlockDetector(sym, gateway=gateway)
            for sym in symbols
        }
        self._logged_obs = {}
        # Track which OB zones have already triggered a
        # virtual fill (keyed by ob_candle_time + symbol)
        # to prevent duplicate fills on the same zone.
        self.logger = logging.getLogger("CAB_OB_SHADOW")
        self._init_log()

    @property
    def _api(self):
        return self._gw if self._gw is not None else mt5

    def _init_log(self):
        """
        Set up rotating file handler for shadow log.
        Shadow log is separate from cab_watcher.log to
        keep Track B data clean for analysis.
        """
        os.makedirs("logs", exist_ok=True)
        if not self.logger.handlers:
            fh = RotatingFileHandler(
                self.SHADOW_LOG_FILE,
                maxBytes=5 * 1024 * 1024,
                backupCount=3,
                encoding="utf-8"
            )
            fh.setFormatter(logging.Formatter(
                "%(asctime)s [%(levelname)s] %(message)s"
            ))
            self.logger.addHandler(fh)
        self.logger.setLevel(logging.INFO)

    def run_cycle(self):
        """
        One detection cycle across all symbols.
        Call every 30 seconds from the runner thread.
        """
        for symbol in self.symbols:
            try:
                obs = self.detectors[symbol].detect()
                for ob in obs:
                    if ob["is_entry_triggered"]:
                        self._log_virtual_fill(ob)
            except Exception as e:
                self.logger.error(
                    f"[{symbol}] cycle error: {e}",
                    exc_info=True)

    def _log_virtual_fill(self, ob: dict):
        """
        Log a virtual fill for an order block entry.
        One log per OB zone (keyed by ob_candle_time).
        """
        key = f"{ob['symbol']}_{ob['ob_candle_time']}_" \
              f"{ob['direction']}"
        if key in self._logged_obs:
            return  # already logged this zone

        tick = self._api.symbol_info_tick(ob["symbol"])
        if tick is None:
            return

        entry_price = tick.ask if ob["direction"] == "BUY" \
                      else tick.bid
        atr = ob["atr_at_detection"]

        # SL: below OB_LOW for BUY, above OB_HIGH for SELL
        # Using same 2.5x ATR multiplier as Track A baseline
        if ob["direction"] == "BUY":
            sl = ob["ob_low"] - (atr * 2.5)
            tp_hint = entry_price + (atr * 5.0)
        else:
            sl = ob["ob_high"] + (atr * 2.5)
            tp_hint = entry_price - (atr * 5.0)

        self.logger.info(
            f"CAB_OB_VIRTUAL_FILL | "
            f"symbol={ob['symbol']} | "
            f"direction={ob['direction']} | "
            f"magic={self.MAGIC} | "
            f"entry={entry_price:.5f} | "
            f"sl={sl:.5f} | "
            f"tp_hint={tp_hint:.5f} | "
            f"ob_high={ob['ob_high']:.5f} | "
            f"ob_low={ob['ob_low']:.5f} | "
            f"ob_candle_time={ob['ob_candle_time']} | "
            f"bars_since_impulse={ob['bars_since_impulse']} | "
            f"atr={atr:.5f} | "
            f"impulse_start={ob['impulse_start_time']} | "
            f"is_shadow=True"
        )
        self._logged_obs[key] = {
            "entry_price": entry_price,
            "sl": sl,
            "tp_hint": tp_hint,
            "log_time": time.time()
        }
