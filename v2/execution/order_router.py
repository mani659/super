import logging
from typing import List, Optional
from v2.core.data_models import TradeSignal
from v2.core.knowledge_register import KnowledgeRegister
from v2.execution.mt5_gateway import MT5Gateway
from v2.execution.risk_guard import RiskGuard, money_per_price_unit

logger = logging.getLogger("OrderRouter")

# Week-12 regime routing (authorized today). Imported lazily so deployments that
# do not carry the regime layer do not gain a hard import-time dependency on it.
_REGIME_MOD = None
_IS_REGIME_APPROVED = None


def _load_regime_routing():
    global _REGIME_MOD, _IS_REGIME_APPROVED, _REGIME_ROUTING_ATTACHED
    if _REGIME_MOD is None:
        try:
            import v2.core.w12_regime_routing_constants as _rr
            _REGIME_MOD = _rr
            _IS_REGIME_APPROVED = _rr.is_regime_approved_for_bot
        except Exception as _e:
            logger.debug(f"regime routing import skipped: {_e}")
            _REGIME_MOD = False
            _IS_REGIME_APPROVED = None
    return _REGIME_MOD, _IS_REGIME_APPROVED


# Week-12 pressure meter (authorized today). No meter decision module ships
# yet, so these bind None and route_signal() records PASS/METER_UNLOADED —
# measurement rows without gating. When a real meter_evaluate module lands,
# _load_pressure_meter() picks it up without further router changes.
# (W13 fix: bound by the real name — the module exposes
# evaluate_pressure_decision, and the old lookup of the never-existing
# meter_evaluate silently left _METER_EVALUATE None, so every row fell
# through to the METER_UNLOADED fallback and no real meter signal was
# ever computed. Kept the hasattr fallback for a thin shim deployment.)
_METER_MOD = None
_METER_EVALUATE = None


def _load_pressure_meter():
    global _METER_MOD, _METER_EVALUATE
    if _METER_MOD is None and _METER_EVALUATE is None:
        try:
            import v2.core.pressure_meter as _pm
            _METER_MOD = _pm
            _METER_EVALUATE = (
                getattr(_pm, "meter_evaluate", None)
                or getattr(_pm, "evaluate_pressure_decision", None)
            )
        except Exception as _e:
            logger.debug(f"pressure meter unavailable: {_e}")
    return _METER_MOD, _METER_EVALUATE


def _regime_routing_attached(self) -> bool:
    """Return True when the regime routing layer is attached and usable."""
    return bool(self._regime_routing_table)


class OrderRouter:
    """
    V2 Order Router:
    Ingests proposed TradeSignals from bots, validates them against 
    global circuit breakers and Layer 3 Correlation Buckets.
    Acts as a strict passive filter (no math modification).
    """
    def __init__(self, gateway: MT5Gateway, kr: KnowledgeRegister):
        self.gateway = gateway
        self.kr = kr
        
        # Hardcoded constraints (to be moved to config later)
        # V1 parity: unified_runner MAX_GLOBAL_POSITIONS = 30. V2 used 15,
        # which blocked entries earlier than V1 and drifted trade counts.
        self.max_global_positions = 30
        self.assumed_risk_per_trade_pct = 1.0 
        
        # Raw Logging Mode: Bypasses all risk filters to allow edge validation
        # (audit Sep 28 2026: this early-return also bypasses the risk-cost
        # guard below, so flipping raw_logging_mode on blinds guard
        # measurement entirely — no CSV rows, no vetoes. Keep False while
        # the guard's log-mode week is being measured.)
        self.raw_logging_mode = False

        # risk-cost-guard (Sep 27 2026): passive cost/risk filter, default mode
        # "off" so behaviour is unchanged until config/config.json turns it on.
        # Wired by the runner via attach_risk_guard(); None means "not present".
        self.risk_guard: Optional[RiskGuard] = None

        # Week-12 pressure-meter KPI writer (authorized today). Wired by the
        # runner via attach_meter_writer(); None means "not present" and the
        # router stays import-free for deployments that do not carry the meter.
        self._meter_writer = None
        self._meter_holds: dict = {}

        # Week-12 regime routing layer (authorized today). Set by the runner via
        # attach_regime_routing(); None means "not present" and the router stays
        # import-free for deployments that do not carry the regime layer.
        self._regime_routing_table = None

    def attach_risk_guard(self, guard: RiskGuard) -> None:
        """Runner-side wiring so the router stays constructible without config."""
        self.risk_guard = guard

    def attach_meter_writer(self, writer) -> None:
        """Week-12 pressure-meter KPI writer. Places no orders; fail-safe."""
        self._meter_writer = writer

    def attach_regime_routing(self, table) -> None:
        """Week-12 regime routing table. Places no orders; fail-safe."""
        self._regime_routing_table = table

    def _regime_at_signal(self, signal: TradeSignal) -> Optional[str]:
        """Return the regime the oracle currently sees for the signal's symbol.

        This is the regime the router consults for regime routing. Returns None
        when the market state is unavailable.
        """
        try:
            snap = self.kr.get_market_state(signal.symbol, "M15")
            if snap and snap.regime:
                return snap.regime
        except Exception:
            pass
        return None

    def _regime_approved(self, signal: TradeSignal) -> bool:
        """Fail-open regime gate. Returns False (veto) ONLY when the bot is
        explicitly routed (non-empty approved set in the attached table) and
        the current regime is not in it. No table, unlisted bot, empty set,
        or broken routing import all pass — a measurement layer must never
        veto by default (the old `is False`-on-tuple check and the
        veto-on-empty-table both did)."""
        table = self._regime_routing_table
        if not table:
            return True
        approved = table.get(signal.bot_name)
        if not approved:
            return True
        regime = self._regime_at_signal(signal)
        _mod, _approved_fn = _load_regime_routing()
        if not _mod or _approved_fn is None:
            logger.debug(f"regime routing unavailable for {signal.symbol} via {signal.bot_name}")
            return True
        return bool(_approved_fn(regime, signal.bot_name, table))

    def _meter_key(self, signal: TradeSignal) -> str:
        """Stable identity for a signal across the meter's hold/release lifecycle."""
        return f"{signal.bot_name}|{signal.magic_number}|{signal.symbol}|{signal.order_type}|{getattr(signal,'price',0.0):.5f}|{getattr(signal,'sl_price',0.0):.5f}"

    def _meter_survey(self, signal: TradeSignal) -> dict:
        """Survey the meter inputs for one signal from the live market state.

        Returns a dict of meter inputs; missing values are left as 0/-1 so the
        decision engine degrades safely rather than raising.
        """
        from time import time as _time
        tv = 0.0
        rolling_mean_tv = 0.0
        atr_pct = -1.0
        body_pct = -1.0
        regime_meter = ""
        regime_fired = ""
        confidence = 0.0
        tp_dist_px = 0.0
        spread_at_signal = 0.0
        atr_at_signal = 0.0
        try:
            snap = self.kr.get_market_state(signal.symbol, "M15")
            if snap:
                regime_fired = snap.regime or ""
                atr_pct = float(getattr(snap, "atr_percentile", 0.0) or -1.0)
                body_pct = float(getattr(snap, "body_range_ratio", 0.0) or 0.0)
                if body_pct <= 0:
                    body_pct = -1.0
                # Meter-calibration fix: the survey fields below were never
                # populated before — the meter snapshot columns ticked in at
                # their realizes-0.0 defaults for the whole measurement week.
                atr_at_signal = float(getattr(snap, "atr_raw", 0.0) or 0.0)
                # Latest CLOSED M15 bar: from_pos=1, because index 0 is the
                # bar still forming when the signal fires. Read failures
                # leave tv at 0.0; the decision engine treats 0 as
                # "unmeasured" — never a veto.
                rates = self.gateway.copy_rates_from_pos(signal.symbol, 15, 1, 20)
                if rates is not None and len(rates) > 0:
                    tv = float(max(0, rates[0]["tick_volume"]))
                    if len(rates) > 1:
                        rolling_mean_tv = sum(float(r["tick_volume"]) for r in rates[1:]) / float(len(rates[1:]))
            # Live tick spread is fresher than any snapshot field; keep the
            # snapshot's current_spread only as a fallback when the tick is
            # unavailable.
            tick = self.gateway.symbol_info_tick(signal.symbol)
            _live_spread = (
                (float(getattr(tick, "ask", 0.0) or 0.0)
                 - float(getattr(tick, "bid", 0.0) or 0.0))
                if tick is not None else 0.0
            )
            if _live_spread > 0:
                spread_at_signal = _live_spread
            elif snap is not None:
                spread_at_signal = float(getattr(snap, "current_spread", 0.0) or 0.0)
        except Exception as _e:
            logger.debug(f"meter survey failed for {signal.symbol}: {_e}")
        # W12 conviction carrier: prefer the schema field; fall back to the
        # legacy context-parse for foreign signals. 0.0 = unmeasured.
        try:
            confidence = float(getattr(signal, "conviction", 0.0) or 0.0)
        except Exception:
            confidence = 0.0
        if not confidence:
            try:
                confidence = float(signal.context) if signal.context else 0.0
            except Exception:
                confidence = 0.0
        tp_dist_px = float(getattr(signal, "tp_price", 0.0) or 0.0)
        if tp_dist_px > 0:
            tp_dist_px = abs(tp_dist_px - float(getattr(signal, "price", 0.0) or 0.0))
        return {
            "tv": tv,
            "rolling_mean_tv": rolling_mean_tv,
            "atr_pct": atr_pct,
            "body_pct": body_pct,
            "regime_meter": regime_meter,
            "regime_fired": regime_fired,
            "confidence": confidence,
            "tp_dist_px": tp_dist_px,
            "spread_at_signal": spread_at_signal,
            "atr_at_signal": atr_at_signal,
        }

    def _meter_write_row(self, rec) -> None:
        if self._meter_writer is None:
            return
        try:
            self._meter_writer.write(rec)
        except Exception as _e:
            logger.debug(f"router meter write failed: {_e}")

    def route_signal(self, signal: TradeSignal, current_drawdown_pct: float, max_drawdown_pct: float) -> bool:
        """
        Validates a signal through all risk layers.
        Returns True if the signal is approved for execution, False if vetoed.
        """
        if self._meter_writer is not None:
            _load_pressure_meter()
            _survey = self._meter_survey(signal)
            # Real pressure label from the survey. (W13 fix: the old
            # "NEUTRAL if tv == 0" fallback conflated "quiet bar" with
            # "bar not read" and mislabeled rows.)
            _regime_meter = _survey["regime_meter"]
            if not _regime_meter and _METER_MOD is not None:
                try:
                    _regime_meter = _METER_MOD.label_pressure(
                        _survey["tv"], _survey["rolling_mean_tv"]
                    )
                except Exception:
                    _regime_meter = ""
            # risk-guard ↔ meter hook (W13 wiring): the cost-ratio the guard
            # computes at signal time is the meter's spread_cost_ratio@signal
            # input. Unavailable → 0.0 = unmeasured, never a veto.
            _spread_cost_ratio = 0.0
            if self.risk_guard is not None:
                try:
                    _spread_cost_ratio = float(
                        self.risk_guard.spread_cost_ratio_for_signal(signal) or 0.0
                    )
                except Exception:
                    _spread_cost_ratio = 0.0
            # MEASUREMENT WEEK: meter decisions are log-only. meter_enable
            # stays "OFF" in both the record and the evaluate call, so every
            # decision is PASS/METER_OFF and no gating fires. Flipping
            # enforcement on is a supervised, owner-authorized change to
            # BOTH flags below — never to the record alone.
            _rec = None
            try:
                from v2.core.pressure_config import MeterRecord
                _hold_key = self._meter_key(signal)
                _held = self._meter_holds.get(_hold_key)
                _start = float(_held.get("hold_started_ts", 0.0)) if _held else 0.0
                _timeout = float(_held.get("hold_timeout_ts", 0.0)) if _held else 0.0
                _age = 0.0
                _now = __import__("time").time()
                if _start > 0:
                    _age = _now - _start
                _rec = MeterRecord(
                    run_id="",
                    meter_enable="OFF",
                    bot=signal.bot_name,
                    magic=signal.magic_number,
                    symbol=signal.symbol,
                    direction=("BUY" if signal.order_type == 0 else "SELL"),
                    regime_fired=_survey["regime_fired"] or "",
                    regime_meter=_regime_meter,
                    atr_at_signal=_survey["atr_at_signal"],
                    conviction_at_signal=_survey["confidence"],
                    spread_at_signal=_survey["spread_at_signal"],
                    tick_volume_at_bar=_survey["tv"],
                    tv_surge_ratio=_survey["tv"] / _survey["rolling_mean_tv"] if _survey["rolling_mean_tv"] > 0 else 0.0,
                    atr_pct_m15=_survey["atr_pct"],
                    body_pct_m15=_survey["body_pct"],
                    spread_cost_ratio_at_signal=_spread_cost_ratio,
                    meter_decision="",
                    decision_reason="",
                    hold_started_ts=_start,
                    hold_timeout_ts=_timeout,
                    signal_age_s=_age,
                    outcome_event="",
                    outcome_minutes=-1.0,
                    outcome_pnl_usd=0.0,
                    confidence_at_signal=_survey["confidence"],
                    holding_penalty_usd=0.0,
                    overlap_cost_usd=0.0,
                    tp_dist_px_at_signal=_survey["tp_dist_px"],
                    benchmark_pnl_usd=0.0,
                    blocked_metric_value=0.0,
                )
                if _METER_EVALUATE is not None:
                    _dec, _reason, _bm = _METER_EVALUATE(
                        bot=signal.bot_name,
                        symbol=signal.symbol,
                        magic=signal.magic_number,
                        direction=("BUY" if signal.order_type == 0 else "SELL"),
                        meter_enable="OFF",
                        regime_fired=_survey["regime_fired"] or "",
                        regime_meter=_regime_meter,
                        atr_at_signal=_survey["atr_at_signal"],
                        conviction_at_signal=_survey["confidence"],
                        spread_at_signal=_survey["spread_at_signal"],
                        tick_volume_at_bar=_survey["tv"],
                        tv_surge_ratio=_survey["tv"] / _survey["rolling_mean_tv"] if _survey["rolling_mean_tv"] > 0 else 0.0,
                        atr_pct_m15=_survey["atr_pct"],
                        body_pct_m15=_survey["body_pct"],
                        tp_dist_px_at_signal=_survey["tp_dist_px"],
                        spread_cost_ratio_at_signal=_spread_cost_ratio,
                        now_ts=_now,
                        hold_started_ts=_start,
                        hold_timeout_ts=_timeout,
                        signal_age_s=_age,
                        confidence_at_signal=_survey["confidence"],
                    )
                    _rec.meter_decision = _dec
                    _rec.decision_reason = _reason
                    _rec.blocked_metric_value = _bm
                    if _dec == "HELD":
                        self._meter_holds[_hold_key] = {
                            "hold_started_ts": _now,
                            "hold_timeout_ts": 0.0,
                            "signal_age_s": 0.0,
                        }
                    elif _dec in ("HELD_RELEASED", "HELD_EXPIRED", "FILTERED", "PASS"):
                        self._meter_holds.pop(_hold_key, None)
                else:
                    _rec.meter_decision = "PASS"
                    _rec.decision_reason = "METER_UNLOADED"
                # W13: the row flag must reflect ACTUAL enforcement. The
                # evaluate call runs meter_enable="OFF" (log-only week), so
                # the old `"ON" if _METER_EVALUATE` mislabeled every row ON
                # while the engine returned METER_OFF for all of them.
                _rec.meter_enable = "OFF"
            except Exception as _e:
                logger.debug(f"router meter row build failed: {_e}")
                if _rec is None:
                    try:
                        from v2.core.pressure_config import MeterRecord
                        _rec = MeterRecord(
                            bot=signal.bot_name,
                            magic=signal.magic_number,
                            symbol=signal.symbol,
                            direction=("BUY" if signal.order_type == 0 else "SELL"),
                            meter_enable="OFF",
                            meter_decision="PASS",
                            decision_reason="METER_ROW_BUILD_FAILED",
                        )
                    except Exception:
                        _rec = None
            if _rec is not None:
                self._meter_write_row(_rec)

        if self.raw_logging_mode:
            logger.info(f"[ROUTER APPROVED] {signal.symbol} via {signal.bot_name} (RAW LOGGING MODE)")
            return True
            
        # 1. Global Circuit Breakers
        if current_drawdown_pct >= max_drawdown_pct:
            logger.warning(f"[ROUTER VETO] {signal.symbol} | Daily Drawdown ({current_drawdown_pct:.2f}%) exceeds limit.")
            return False
            
        open_positions = self.gateway.positions_get()
        if open_positions is None:
            logger.error("[ROUTER ERROR] Failed to fetch MT5 positions. Vetoing signal for safety.")
            return False

        if len(open_positions) >= self.max_global_positions:
            logger.warning(f"[ROUTER VETO] {signal.symbol} | Max global positions ({self.max_global_positions}) reached.")
            return False

        # 2. Layer 3: Correlation Bucket Check
        bucket = self.kr.get_bucket_for_symbol(signal.symbol)
        if bucket:
            _acct = self.gateway.account_info()
            _equity = _acct.equity if _acct is not None else 0.0
            current_bucket_exposure = self._calculate_bucket_exposure(
                bucket, open_positions, _equity
            )
            max_allowed_risk = self.kr.get_max_risk_for_bucket(bucket)
            
            proposed_total_risk = current_bucket_exposure + self.assumed_risk_per_trade_pct
            
            if proposed_total_risk > max_allowed_risk:
                logger.warning(
                    f"[ROUTER VETO] {signal.symbol} | Bucket '{bucket}' risk limit breached. "
                    f"Current: {current_bucket_exposure}%, Proposed: {proposed_total_risk}%, Max: {max_allowed_risk}%"
                )
                return False
                
        # 2b. risk-cost-guard (Sep 27 2026): cost-of-stop and per-trade /
        # per-symbol risk. Veto only — never modifies order math. In modes
        # "off"/"log" this always returns allow=True.
        if self.risk_guard is not None:
            allow, reason, _detail = self.risk_guard.evaluate(signal)
            if not allow:
                logger.warning(
                    f"[ROUTER VETO] {signal.symbol} | RISK_GUARD | {reason}"
                )
                return False

        # 2c. regime routing (W12): veto ONLY for explicitly routed bots
        # (non-empty approved set). Unrouted bots and missing tables pass —
        # see _regime_approved. Measurement-first: no default veto.
        if not self._regime_approved(signal):
            logger.warning(
                f"[ROUTER VETO] {signal.symbol} | REGIME | "
                f"{signal.bot_name} not approved for current regime"
            )
            return False

        logger.info(f"[ROUTER APPROVED] {signal.symbol} via {signal.bot_name}")
        return True

    def _position_risk_pct(self, pos, equity: float) -> float:
        """
        Real risk of one open position, as a percentage of equity, from its own SL.

        fix-router-realrisk: the bucket check used to add a hardcoded 1.0% per open
        trade no matter what that trade actually risked, so the Layer-3 veto was
        measuring a constant rather than the book. With risk per 1R observed across
        $4.44-$114.81 in the Sep-12 audit, the constant could under- or overstate a
        bucket by roughly an order of magnitude — the veto either never fired or fired
        on fiction. Falls back to the assumed constant only when risk is uncomputable.
        """
        try:
            if equity <= 0 or pos.volume <= 0:
                return self.assumed_risk_per_trade_pct
            risk_distance = abs(pos.price_open - pos.sl)
            if risk_distance <= 0:
                return self.assumed_risk_per_trade_pct
            si = self.gateway.symbol_info(pos.symbol)
            if si is None or si.point <= 0:
                return self.assumed_risk_per_trade_pct
            usd_per_price_unit = money_per_price_unit(si)
            if usd_per_price_unit <= 0:
                return self.assumed_risk_per_trade_pct
            risk_money = risk_distance * usd_per_price_unit * float(pos.volume)
            return (risk_money / equity) * 100.0
        except Exception:
            return self.assumed_risk_per_trade_pct

    def _calculate_bucket_exposure(self, bucket: str, open_positions: tuple,
                                   equity: float = 0.0) -> float:
        """Active risk deployed in one correlation bucket, in % of equity."""
        exposure = 0.0
        for pos in open_positions:
            if self.kr.get_bucket_for_symbol(pos.symbol) == bucket:
                exposure += self._position_risk_pct(pos, equity)
        return exposure
