"""
V2 Inverted-Ghost Shadow Tracker  (authorized change R1, Sep 27 2026)

NO CAPITAL IS RISKED BY THIS MODULE. It places no orders and touches no
existing position. It appends to logs/v2_shadow_inverted_ghost.csv only.

WHY THIS EXISTS
---------------
Ghost (magic 202) fades an M1 sweep-and-retrace on gold: 996 UP_PROBE arms,
0 DOWN_PROBE arms, 2,033 SELL vs 1 BUY, and a nominal 1.5R target against a
1.0R stop.

Measured on its own ledger (n=240, account 474228887):
    TP 68 (28.3%) | SL 134 (55.8%) | BE scratch 37 (15.4%)
    decisive hit rate = 68/202 = 33.7% vs the 40.0% a driftless random walk
    gives on a 1.5R:1.0R bracket  ->  bias -6.3pp, z = -1.84
    P&L t-stat = -4.47 on n=2,034

So the entry carries a small, real ANTI-edge. Its mirror — same entry moment,
sides swapped, favourable barrier where the real stop sits (1.0R) and adverse
barrier where the real target sits (1.5R) — inherits the opposite bias.

At those rates the mirror's expected value at native scale is

    EV_gross = 0.663 x $2.60 - 0.337 x $3.90 = +$0.41 per mirror trade
    EV_net   = $0.41 - $0.26 spread          = +$0.15 per mirror trade

IMPORTANT FOR THE WEEK-1 READ: this module charges NO spread, because it never
places an order. `implied_usd` is therefore a GROSS number and must have $0.26
subtracted per trade before it is compared with anything the real book earned.
An unadjusted reading of this CSV will overstate the inversion's value.

The mirror is measured in two variants because the sign and the size are two
different questions:

    MIRROR_NATIVE : barriers exactly mirrored (target 1.0 x R_real, stop 1.5 x R_real)
                    Expected ~+$0.16/trade net of spread at native scale.
    MIRROR_WIDE   : both barriers scaled by `wide_mult` (default 4), with the
                    adverse barrier floored at `min_stop_distance`.
                    This is the UNTESTED hypothesis. The mirror's gross edge scales
                    linearly with the barrier size while the spread does not, so a
                    wider bracket is where the edge could become material. It holds
                    only if the bias is scale-invariant; it may decay as holds
                    lengthen from ~4 minutes to hours. That is what the shadow
                    exists to find out.

R convention: realized_R is denominated in the MIRROR's OWN risk unit (its stop
distance), so NATIVE and WIDE are directly comparable in R. implied_usd converts
that to dollars at the same 0.01-lot gold size the real Ghost trade used. NATIVE's favourable
barrier is 1.0x the REAL risk distance but its adverse barrier is 1.5x, so a
native win books +0.667R by construction and a native loss books -1.0R. That
asymmetry is the mirrored geometry, not a bug. implied_usd converts
to dollars at the real trade's risk distance, which keeps the comparison to the
real book honest.
"""

import os
import csv
import json
import logging
import threading
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger("InvertedShadow")

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "logs")
SHADOW_CSV = os.path.join(LOG_DIR, "v2_shadow_inverted_ghost.csv")

SHADOW_HEADER = [
    "signal_ts_utc", "variant", "symbol", "real_side", "mirror_side",
    "entry_price", "stop_price", "target_price", "real_risk_dist",
    "mirror_risk_dist", "mirror_wide_mult", "entry_atr", "conviction",
    "resolved_ts_utc", "exit_reason", "hold_min", "realized_R", "mfe_R",
    "mae_R", "implied_usd", "spread_cost", "implied_usd_net", "status", "meta",
]

DEFAULTS = {
    "enabled": False,
    "wide_mult": 4.0,
    "min_stop_distance": 0.0,     # floor on the WIDE variant's stop distance
    "max_hold_minutes": 240.0,    # time-stop so legs cannot leak
    "price_to_usd": 1.0,          # gold 0.01 lot = 1 oz -> $1 per $1 of price
    # The shadow places no order, so it pays no spread. `implied_usd` is GROSS.
    # This fixed cost is subtracted into `implied_usd_net` so the CSV cannot be
    # read as a tradable number by mistake. Measured median gold spread $0.26.
    "spread_cost": 0.26,
    "apply_spread_to_native": True,
}


def load_shadow_config(config_path: str) -> Dict[str, Any]:
    cfg = dict(DEFAULTS)
    try:
        with open(config_path, encoding="utf-8") as f:
            data = json.load(f)
        for k, v in (data.get("inverted_shadow") or {}).items():
            cfg[k] = v
        cfg["enabled"] = bool(cfg.get("enabled", False))
        for k in ("wide_mult", "min_stop_distance", "max_hold_minutes",
                  "price_to_usd", "spread_cost"):
            cfg[k] = float(cfg.get(k, DEFAULTS[k]))
    except Exception as e:
        logger.warning(f"load_shadow_config: {e} — shadow disabled")
        cfg["enabled"] = False
    return cfg


@dataclass
class ShadowLeg:
    variant: str
    side: int                    # +1 long, -1 short (the MIRROR's side)
    entry: float
    stop: float
    target: float
    risk_dist: float             # mirror's own stop distance
    real_risk_dist: float
    wide_mult: float
    atr: float
    opened_ts: float
    meta: Dict[str, Any] = field(default_factory=dict)
    mfe_price: float = 0.0
    mae_price: float = 0.0
    samples: int = 0

    def unrealized_R(self, price: float) -> float:
        if self.risk_dist <= 0:
            return 0.0
        return (price - self.entry) * self.side / self.risk_dist


class InvertedGhostShadow:
    """
    Mirrors Ghost's fire signals and tracks the opposite trade to resolution.

    Deliberately independent of whether the real order fires: on_signal() is
    called at the SIGNAL point, so the shadow sample is not filtered by the
    router's vetoes, the leg cap, or the spread guard.
    """

    _lock = threading.Lock()

    def __init__(self, gateway, config_path: str):
        self.gateway = gateway
        self.config_path = config_path
        self._cfg = load_shadow_config(config_path)
        self._mtime = self._file_mtime()
        self._open: list = []
        self._counts = {"signals": 0, "resolved": 0, "dropped": 0,
                        # Audit Sep 28 2026: "skipped" counts fire signals that
                        # never became legs (disabled at the time, invalid
                        # input, or hook error) so the C2 row-count check can
                        # distinguish "no signals" from "signals lost".
                        "skipped": 0}
        self._ensure_csv()

    # ------------------------------------------------------------------ infra
    def _file_mtime(self) -> float:
        try:
            return os.path.getmtime(self.config_path)
        except Exception:
            return 0.0

    def _refresh(self) -> Dict[str, Any]:
        m = self._file_mtime()
        if m != self._mtime:
            self._cfg = load_shadow_config(self.config_path)
            self._mtime = m
            logger.info(f"INVERTED_SHADOW config reloaded | "
                        f"enabled={self._cfg['enabled']} "
                        f"wide_mult={self._cfg['wide_mult']}")
        return self._cfg

    def _ensure_csv(self) -> None:
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
            if not os.path.exists(SHADOW_CSV) or os.path.getsize(SHADOW_CSV) == 0:
                with open(SHADOW_CSV, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerow(SHADOW_HEADER)
        except Exception as e:
            logger.warning(f"inverted shadow CSV init failed: {e}")

    def _write(self, rows) -> None:
        if not rows:
            return
        try:
            with self._lock:
                with open(SHADOW_CSV, "a", newline="", encoding="utf-8") as f:
                    cw = csv.DictWriter(f, fieldnames=SHADOW_HEADER,
                                        extrasaction="ignore")
                    for r in rows:
                        cw.writerow(r)
        except Exception as e:
            logger.debug(f"inverted shadow CSV write failed: {e}")

    # ------------------------------------------------------------------ signals
    def on_signal(self, *, real_side: int, entry_price: float, real_stop: float,
                  atr: float = 0.0, conviction: float = 0.0,
                  symbol: str = "XAUUSDm", ts: Optional[float] = None,
                  meta: Optional[Dict[str, Any]] = None) -> None:
        """
        real_side: +1 if the REAL trade is long, -1 if short.
        entry_price / real_stop: the real trade's fill and stop.
        The mirror takes the opposite side at the same price and moment.
        """
        try:
            cfg = self._refresh()
            if not cfg["enabled"]:
                self._counts["skipped"] += 1
                return
            if not entry_price or not real_stop:
                self._counts["skipped"] += 1
                return
            real_risk = abs(entry_price - real_stop)
            if real_risk <= 0:
                self._counts["skipped"] += 1
                return

            # Audit Sep 28: sanitize once — downstream formats (logger) and
            # math assume floats; None (KR outage) must degrade, not raise.
            # (A raw None here crashed the SIGNAL log line AFTER the legs
            # were appended, double-counting skipped+signals.)
            atr = float(atr or 0.0)
            conviction = float(conviction or 0.0)

            ts = ts or __import__("time").time()
            mirror_side = -int(real_side)
            meta = dict(meta or {})
            meta.setdefault("symbol", symbol)
            meta.setdefault("conviction", conviction)

            # NATIVE  : favourable 1.0R (where the real stop is), adverse 1.5R
            #           — exact mirror, NOT floored, so it measures the sign of
            #           the bias and nothing else.
            # WIDE    : both barriers scaled by wide_mult, with the stop floored.
            # The floor raises the shared barrier UNIT and both barriers are then
            # derived from it, rather than clamping each barrier separately:
            # clamping separately silently changes risk:reward (a 15.6 adverse vs
            # 10.4 favourable instead of 15.6 vs 10.4 — i.e. the mirror would be
            # betting at different odds than the geometry it is meant to mirror).
            for variant, mult in (("MIRROR_NATIVE", 1.0),
                                  ("MIRROR_WIDE", cfg["wide_mult"])):
                unit = real_risk * mult
                if variant == "MIRROR_WIDE" and cfg["min_stop_distance"] > 0:
                    unit = max(unit, cfg["min_stop_distance"] / 1.5)
                stop_dist = 1.5 * unit
                tgt_dist = 1.0 * unit
                leg = ShadowLeg(
                    variant=variant,
                    side=mirror_side,
                    entry=float(entry_price),
                    stop=float(entry_price - mirror_side * stop_dist),
                    target=float(entry_price + mirror_side * tgt_dist),
                    risk_dist=float(stop_dist),
                    real_risk_dist=float(real_risk),
                    wide_mult=mult,
                    atr=float(atr or 0.0),
                    opened_ts=float(ts),
                    meta=meta,
                    mfe_price=float(entry_price),
                    mae_price=float(entry_price),
                )
                self._open.append(leg)

            self._counts["signals"] += 1
            logger.info(
                f"INVERTED_SHADOW_SIGNAL | {symbol} real_side="
                f"{'BUY' if real_side > 0 else 'SELL'} mirror_side="
                f"{'BUY' if mirror_side > 0 else 'SELL'} entry={entry_price:.3f} "
                f"real_risk={real_risk:.3f} atr={atr:.3f} "
                f"open_legs={len(self._open)}"
            )
        except Exception as e:
            self._counts["skipped"] += 1
            logger.debug(f"inverted shadow on_signal failed: {e}")

    # ------------------------------------------------------------------ resolve
    def tick(self, price: float, ts: Optional[float] = None) -> None:
        """Advance every open leg against the current price. Never raises."""
        try:
            cfg = self._refresh()
            if not self._open:
                return
            ts = ts or __import__("time").time()
            max_hold_s = cfg["max_hold_minutes"] * 60.0
            done = []
            for leg in self._open:
                leg.samples += 1
                if leg.side > 0:
                    leg.mfe_price = max(leg.mfe_price, price)
                    leg.mae_price = min(leg.mae_price, price)
                    hit_stop = price <= leg.stop
                    hit_tgt = price >= leg.target
                else:
                    leg.mfe_price = min(leg.mfe_price, price)
                    leg.mae_price = max(leg.mae_price, price)
                    hit_stop = price >= leg.stop
                    hit_tgt = price <= leg.target

                reason = None
                exit_price = price
                if hit_stop and hit_tgt:
                    # Ambiguous within one tick sample: charge the loss
                    # (conservative — never book an unearned win).
                    reason, exit_price = "SL", leg.stop
                elif hit_stop:
                    reason, exit_price = "SL", leg.stop
                elif hit_tgt:
                    reason, exit_price = "TP", leg.target
                elif (ts - leg.opened_ts) >= max_hold_s:
                    reason = "TIME"

                if reason:
                    realized = ((exit_price - leg.entry) * leg.side
                                / leg.risk_dist) if leg.risk_dist > 0 else 0.0
                    mfe = ((leg.mfe_price - leg.entry) * leg.side
                           / leg.risk_dist) if leg.risk_dist > 0 else 0.0
                    mae = ((leg.mae_price - leg.entry) * leg.side
                           / leg.risk_dist) if leg.risk_dist > 0 else 0.0
                    r_mult_of_real = leg.risk_dist / leg.real_risk_dist \
                        if leg.real_risk_dist > 0 else 0.0
                    _spread = cfg["spread_cost"]
                    # `realized` is in the MIRROR's own R unit, so dollars come from
                    # the MIRROR's risk distance. Using real_risk_dist here (the
                    # original bug) understated every row by the ratio
                    # mirror_risk/real_risk - 1.5x for NATIVE and 6x for WIDE - which
                    # would have made the wide variant look insignificant.
                    # This is the P&L of the mirror traded at the SAME 0.01-lot size
                    # as the real Ghost trade, which is the honest comparison.
                    gross = realized * leg.risk_dist * cfg["price_to_usd"]
                    self._write([{
                        "signal_ts_utc": datetime.utcfromtimestamp(
                            leg.opened_ts).strftime("%Y-%m-%d %H:%M:%S"),
                        "variant": leg.variant,
                        "symbol": leg.meta.get("symbol", ""),
                        "real_side": "BUY" if leg.side < 0 else "SELL",
                        "mirror_side": "BUY" if leg.side > 0 else "SELL",
                        "entry_price": round(leg.entry, 5),
                        "stop_price": round(leg.stop, 5),
                        "target_price": round(leg.target, 5),
                        "real_risk_dist": round(leg.real_risk_dist, 5),
                        "mirror_risk_dist": round(leg.risk_dist, 5),
                        "mirror_wide_mult": leg.wide_mult,
                        "entry_atr": round(leg.atr, 5),
                        "conviction": leg.meta.get("conviction", ""),
                        "resolved_ts_utc": datetime.utcfromtimestamp(
                            ts).strftime("%Y-%m-%d %H:%M:%S"),
                        "exit_reason": reason,
                        "hold_min": round((ts - leg.opened_ts) / 60.0, 3),
                        "realized_R": round(realized, 5),
                        "mfe_R": round(mfe, 5),
                        "mae_R": round(mae, 5),
                        "implied_usd": round(
                            gross, 4),
                        "spread_cost": round(_spread, 4),
                        "implied_usd_net": round(gross - _spread, 4),
                        "status": "RESOLVED",
                        "meta": json.dumps(leg.meta, default=str)[:200],
                    }])
                    self._counts["resolved"] += 1
                    done.append(leg)
                    logger.info(
                        f"INVERTED_SHADOW_EXIT | {leg.variant} | {reason} | "
                        f"R={realized:+.3f} | mfe={mfe:+.3f} mae={mae:+.3f} | "
                        f"hold={(ts-leg.opened_ts)/60.0:.1f}min "
                        f"(x{r_mult_of_real:.2f} real risk)"
                    )
            for leg in done:
                try:
                    self._open.remove(leg)
                except ValueError:
                    pass
            if len(self._open) > 400:
                # Safety valve: never let the shadow grow unbounded.
                self._counts["dropped"] += len(self._open) - 400
                del self._open[400:]
        except Exception as e:
            logger.debug(f"inverted shadow tick failed: {e}")

    @property
    def stats(self) -> Dict[str, int]:
        return dict(self._counts, open_legs=len(self._open))
