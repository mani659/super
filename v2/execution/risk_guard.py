import os
import csv
import json
import time
import logging
import threading
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple, Dict, Any

from v2.execution.mt5_gateway import MT5Gateway

logger = logging.getLogger("RiskGuard")

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "logs")
GUARD_CSV = os.path.join(LOG_DIR, "v2_risk_guard.csv")

GUARD_HEADER = [
    "timestamp_utc", "mode", "decision", "rule", "symbol", "bot", "magic",
    "mid_price", "spread", "stop_dist_price", "cost_pct_of_stop", "atr",
    "stop_atr_mult", "volume", "volume_min", "at_min_lot", "risk_usd",
    "risk_pct_equity", "symbol_open_risk_pct", "actionable", "reason",
]

DEFAULTS = {
    "mode": "off",                  # off | log | enforce
    "max_cost_fraction": 0.025,     # stop must be >= spread / this  (2.5%)
    "min_stop_distance": 0.0,       # absolute floor in price units (0 = off)
    "min_stop_atr_mult": 0.0,       # stop >= this x ATR of the signal TF (0 = off)
    "max_risk_per_trade_pct": 1.0,  # proposed risk as % of equity
    "max_symbol_risk_pct": 1.5,     # total open risk on one symbol
    "apply_to": ["SAFE_DEFAULT"],   # bot names to guard; ["*"] = all
}

# Rules whose breach cannot be fixed by the bot. At the symbol's minimum lot the
# volume cannot be reduced any further, so a per-trade or per-symbol risk breach
# is unactionable: vetoing would silently disable the symbol rather than correct
# anything. These are recorded (so they are countable) but never block.
NON_ACTIONABLE_RULES = {"max_risk_per_trade_minlot", "max_symbol_risk_minlot"}


def money_per_price_unit(symbol_info) -> float:
    """Money moved by 1.0 lot across 1.0 price unit. 0.0 if unknown.

    Canonical tick path (same as TradeManager._v2_risk_money):
    trade_tick_value / trade_tick_size. Contract-size fallback only when
    tick fields are missing (mocks/odd symbols). The old contract formula
    (contract * point * 10**digits) overstated gold ~10x — see D8."""
    try:
        si = symbol_info
        tick_value = float(getattr(si, "trade_tick_value", 0.0) or 0.0)
        tick_size = float(getattr(si, "trade_tick_size", 0.0) or 0.0)
        if tick_value > 0 and tick_size > 0:
            return tick_value / tick_size
        point = getattr(si, "point", 0.0) or 0.0
        trade_contract_size = getattr(si, "trade_contract_size", 0.0) or 0.0
        digits = getattr(si, "digits", 0) or 0
        if point <= 0 or trade_contract_size <= 0:
            return 0.0
        return trade_contract_size * point * (10 ** digits)
    except Exception:
        return 0.0


def load_risk_guard_config(config_path: str) -> Dict[str, Any]:
    """Re-read from disk so a mode/limit change lands with no redeploy."""
    cfg = dict(DEFAULTS)
    try:
        with open(config_path, encoding="utf-8") as f:
            data = json.load(f)
        raw = data.get("risk_guard") or {}
        for k, v in raw.items():
            cfg[k] = v          # tolerate extra keys, never crash on config
    except Exception as e:
        logger.warning(f"load_risk_guard_config: {e} — using defaults (mode=off)")
    try:
        cfg["mode"] = str(cfg.get("mode", "off")).lower()
        if cfg["mode"] not in ("off", "log", "enforce"):
            logger.warning(f"risk_guard.mode={cfg['mode']!r} invalid — forcing 'off'")
            cfg["mode"] = "off"
        for k in ("max_cost_fraction", "min_stop_distance", "min_stop_atr_mult",
                  "max_risk_per_trade_pct", "max_symbol_risk_pct"):
            cfg[k] = float(cfg.get(k, DEFAULTS[k]))
    except Exception as e:
        logger.warning(f"risk_guard config invalid ({e}) — using defaults")
        cfg = dict(DEFAULTS)
    return cfg


class RiskGuard:
    """
    Passive, config-driven entry filter. Never mutates an order.

    Usage from OrderRouter.route_signal():
        allow, reason, detail = guard.evaluate(signal)
        if not allow: veto
    """

    _write_lock = threading.Lock()

    def __init__(self, gateway, kr, config_path: str):
        self.gateway = gateway
        self.kr = kr
        self.config_path = config_path
        self._cfg = load_risk_guard_config(config_path)
        self._cfg_mtime = self._mtime()
        self._ensure_csv()

    # ------------------------------------------------------------------ infra
    def _mtime(self) -> float:
        try:
            return os.path.getmtime(self.config_path)
        except Exception:
            return 0.0

    def refresh(self) -> Dict[str, Any]:
        m = self._mtime()
        if m != self._cfg_mtime:
            self._cfg = load_risk_guard_config(self.config_path)
            self._cfg_mtime = m
            logger.info(f"RISK_GUARD config reloaded | mode={self._cfg['mode']}")
        return self._cfg

    def _ensure_csv(self) -> None:
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
            if not os.path.exists(GUARD_CSV) or os.path.getsize(GUARD_CSV) == 0:
                with open(GUARD_CSV, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow(GUARD_HEADER)
        except Exception as e:
            logger.warning(f"risk guard CSV init failed: {e}")

    def _record(self, row: Dict[str, Any]) -> None:
        try:
            with self._write_lock:
                with open(GUARD_CSV, "a", newline="", encoding="utf-8") as f:
                    cw = csv.DictWriter(f, fieldnames=GUARD_HEADER,
                                        extrasaction="ignore")
                    cw.writerow(row)
        except Exception as e:
            logger.debug(f"risk guard CSV write failed: {e}")

    # ------------------------------------------------------------------ rules
    def _symbol_open_risk_pct(self, symbol: str, equity: float) -> float:
        """Total open risk on one symbol, in % of equity, from each SL.

        LIMITATION (audit Sep 28 2026): legs with no SL (sl<=0, e.g. CAB
        grid legs which carry sl=0.0) contribute 0 here — there is no stop
        to measure. max_symbol_risk_pct therefore under-measures baskets
        whose risk is uncapped by construction. Deliberately NOT estimated
        with a notional stop: inventing risk numbers would make the cap
        fire on fiction. Read a 0.0 sym_open on a symbol with open SL-less
        legs as 'unmeasured', not 'safe'."""
        if equity <= 0:
            return 0.0
        total = 0.0
        try:
            for pos in (self.gateway.positions_get(symbol=symbol) or []):
                si = self.gateway.symbol_info(pos.symbol)
                ppu = money_per_price_unit(si)
                if ppu <= 0 or float(pos.volume) <= 0:
                    continue
                rd = abs(float(pos.price_open) - float(pos.sl))
                if rd <= 0:
                    continue
                total += (rd * ppu * float(pos.volume)) / equity * 100.0
        except Exception as e:
            logger.debug(f"symbol open-risk probe failed ({symbol}): {e}")
        return total

    def evaluate(self, signal) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Returns (allow, reason, detail). Never raises.
        allow is always True when mode != "enforce".
        """
        detail: Dict[str, Any] = {}
        try:
            cfg = self.refresh()
            mode = cfg["mode"]
            if mode == "off":
                return True, "guard_off", detail

            names = cfg.get("apply_to", [])
            bot = getattr(signal, "bot_name", "") or ""
            if names and "*" not in names and bot not in names:
                return True, "guard_skipped_bot", detail

            symbol = signal.symbol
            si = self.gateway.symbol_info(symbol)
            tick = self.gateway.symbol_info_tick(symbol)
            if si is None or tick is None:
                detail = {"symbol": symbol, "rule": "no_market_data"}
                self._record(self._row(mode, "PASS", "no_market_data", signal,
                                       None, None, None, None, detail))
                return True, "no_market_data", detail

            spread = float(tick.ask) - float(tick.bid)
            signal_price = float(getattr(signal, "price", 0.0) or 0.0)
            mid = signal_price if signal_price > 0 else (float(tick.ask) + float(tick.bid)) / 2.0
            sl_price = float(getattr(signal, "sl_price", 0.0) or 0.0)

            # sl_price <= 0 (NOT stop_dist <= 0) is the unset test. A zero SL would
            # otherwise measure as a stop at price 0, i.e. a stop the width of the
            # whole instrument, which reads as a 0.006% cost ratio and a 107%-of-
            # equity risk. Some bots attach the stop after the fill (to dodge
            # retcode 10016), so this case is expected, not exceptional: cost and
            # risk are unmeasurable and the trade is NOT rejected for it.
            if sl_price <= 0:
                self._record(self._row(mode, "PASS", "stop_unset", signal, mid,
                                       spread, 0.0, None, detail))
                return True, "stop_unset", detail

            stop_dist = abs(mid - sl_price)
            if stop_dist <= 0:
                self._record(self._row(mode, "PASS", "stop_unset", signal, mid,
                                       spread, 0.0, None, detail))
                return True, "stop_unset", detail

            cost_frac = spread / stop_dist if stop_dist > 0 else float("inf")

            atr = None
            try:
                snap = self.kr.get_market_state(symbol, "M15")
                if snap and snap.atr_raw:
                    atr = float(snap.atr_raw)
            except Exception:
                atr = None
            stop_atr_mult = (stop_dist / atr) if (atr and atr > 0) else None

            volume = float(getattr(signal, "volume", 0.0) or 0.0)
            equity = 0.0
            try:
                acc = self.gateway.account_info()
                equity = float(acc.equity) if acc else 0.0
            except Exception:
                equity = 0.0
            ppu = money_per_price_unit(si)
            risk_usd = (stop_dist * ppu * volume) if (ppu > 0 and volume > 0) else None
            risk_pct = (risk_usd / equity * 100.0) if (risk_usd and equity > 0) else None
            sym_open = self._symbol_open_risk_pct(symbol, equity) if equity > 0 else 0.0

            # Minimum-lot test. On this account the symbols are small (0.01 lots),
            # so min-lot ROUNDING is often what puts a trade over the risk cap, not
            # the bot's sizing decision. Measured on gold at 0.01 lots: a stop of
            # $13.69 is 0.34% of a $4,018 account, but XAG at 0.01 lots with a
            # $1.00 stop is already 1.24%, which would breach a 1.0% cap no matter
            # what the bot intended.
            volume_min = float(getattr(si, "volume_min", 0.0) or 0.0)
            vol_step = float(getattr(si, "volume_step", volume_min) or 0.0)
            tol = max(vol_step, 1e-9)
            at_min_lot = (volume_min > 0 and volume > 0
                          and volume <= volume_min + tol)

            detail = dict(mid=mid, spread=spread, stop_dist=stop_dist,
                          cost_frac=cost_frac, atr=atr, stop_atr_mult=stop_atr_mult,
                          volume=volume, volume_min=volume_min,
                          at_min_lot=at_min_lot, risk_usd=risk_usd,
                          risk_pct=risk_pct, sym_open=sym_open)

            rule = None
            reason = "ok"
            if cfg["max_cost_fraction"] > 0 and cost_frac > cfg["max_cost_fraction"]:
                rule = "cost_of_stop"
                reason = (f"spread {spread:.4f} is {100*cost_frac:.2f}% of a "
                          f"{stop_dist:.4f} stop (max "
                          f"{100*cfg['max_cost_fraction']:.2f}%)")
            elif cfg["min_stop_distance"] > 0 and stop_dist < cfg["min_stop_distance"]:
                rule = "min_stop_distance"
                reason = (f"stop {stop_dist:.4f} < floor "
                          f"{cfg['min_stop_distance']:.4f}")
            elif (cfg["min_stop_atr_mult"] > 0 and stop_atr_mult is not None
                  and stop_atr_mult < cfg["min_stop_atr_mult"]):
                rule = "min_stop_atr"
                reason = (f"stop {stop_atr_mult:.3f}xATR < "
                          f"{cfg['min_stop_atr_mult']:.2f}xATR")
            elif (risk_pct is not None
                  and risk_pct > cfg["max_risk_per_trade_pct"]):
                suffix = "_minlot" if at_min_lot else ""
                rule = "max_risk_per_trade" + suffix
                reason = (f"proposed risk {risk_pct:.3f}% of equity > "
                          f"{cfg['max_risk_per_trade_pct']:.2f}%"
                          + (f" at min lot {volume_min} (cannot size down)"
                             if at_min_lot else ""))
            elif (equity > 0
                  and (sym_open + (risk_pct or 0.0)) > cfg["max_symbol_risk_pct"]):
                suffix = "_minlot" if at_min_lot else ""
                rule = "max_symbol_risk" + suffix
                reason = (f"{symbol} open risk {sym_open:.3f}% + "
                          f"{risk_pct or 0.0:.3f}% > "
                          f"{cfg['max_symbol_risk_pct']:.2f}%"
                          + (f" at min lot {volume_min} (cannot size down)"
                             if at_min_lot else ""))

            if rule is None:
                self._record(self._row(mode, "PASS", "ok", signal, mid, spread,
                                       stop_dist, cost_frac, detail))
                return True, "ok", detail

            actionable = rule not in NON_ACTIONABLE_RULES
            decision = ("VETO" if (mode == "enforce" and actionable)
                        else "WOULD_VETO")
            self._record(self._row(mode, decision, rule, signal, mid, spread,
                                   stop_dist, cost_frac, detail))
            return (mode != "enforce" or not actionable), reason, detail

        except Exception as e:
            # Fail OPEN: a guard bug must never stop the book from trading, and
            # it must announce itself rather than fail silently.
            logger.error(f"RiskGuard.evaluate failed for "
                         f"{getattr(signal, 'symbol', '?')}: {e}", exc_info=True)
            return True, "guard_error", detail

    def _row(self, mode, decision, rule, signal, mid, spread, stop_dist,
             cost_frac, detail) -> Dict[str, Any]:
        return {
            "timestamp_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": mode,
            "decision": decision,
            "rule": rule,
            "symbol": getattr(signal, "symbol", ""),
            "bot": getattr(signal, "bot_name", ""),
            "magic": getattr(signal, "magic_number", ""),
            "mid_price": "" if mid is None else round(mid, 5),
            "spread": "" if spread is None else round(spread, 5),
            "stop_dist_price": "" if stop_dist is None else round(stop_dist, 5),
            "cost_pct_of_stop": "" if cost_frac is None else round(100 * cost_frac, 4),
            "atr": "" if detail.get("atr") is None else round(detail["atr"], 5),
            "stop_atr_mult": ("" if detail.get("stop_atr_mult") is None
                              else round(detail["stop_atr_mult"], 4)),
            "volume": detail.get("volume", ""),
            "volume_min": detail.get("volume_min", ""),
            "at_min_lot": detail.get("at_min_lot", ""),
            "risk_usd": ("" if detail.get("risk_usd") is None
                         else round(detail["risk_usd"], 4)),
            "risk_pct_equity": ("" if detail.get("risk_pct") is None
                                else round(detail["risk_pct"], 4)),
            "symbol_open_risk_pct": round(detail.get("sym_open", 0.0), 4),
            "actionable": rule not in NON_ACTIONABLE_RULES,
            "reason": rule,
        }

    # ------------------------------------------------------------------
    # Week-12 pressure-meter KPI hook (authorized today).
    # Return the spread-cost ratio that the meter uses as spread_cost_ratio@signal.
    # The guard already owns the canonical stop/cost derivation, so the meter
    # asks the guard rather than re-deriving stop math outside it.
    # Returns None when the guard cannot measure cost (no market data, unset SL).
    def spread_cost_ratio_for_signal(self, signal) -> Optional[float]:
        try:
            cfg = self.refresh()
            mode = cfg["mode"]
            if mode == "off":
                return None
            si = self.gateway.symbol_info(signal.symbol)
            tick = self.gateway.symbol_info_tick(signal.symbol)
            if si is None or tick is None:
                return None
            spread = float(tick.ask) - float(tick.bid)
            signal_price = float(getattr(signal, "price", 0.0) or 0.0)
            mid = signal_price if signal_price > 0 else (float(tick.ask) + float(tick.bid)) / 2.0
            sl_price = float(getattr(signal, "sl_price", 0.0) or 0.0)
            if sl_price <= 0:
                return None
            stop_dist = abs(mid - sl_price)
            if stop_dist <= 0:
                return None
            return spread / stop_dist if stop_dist > 0 else float("inf")
        except Exception:
            return None
