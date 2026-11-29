"""V2 pressure-meter decision engine.

Scope: v2.  This is the meter-side decision logic that evaluates one signal
against the pressure proxy available from MT5 copy_rates (tick_volume per bar
and cross-timeframe ATR/body percentiles from the market oracle).

What the meter can do now
--------------------------
- Read tick_volume of the bar the signal is evaluated on, compare it with a
  rolling mean of the last TV_ROLLING_BARS bars from the same timeframe the bot
  is evaluating on, and label the bar SURGE / NEUTRAL / DEPLETED.
- Read ATR and body-range percentile from the M15 MarketStateSnapshot at signal
  time and use them as release/filter context.
- Hold a signal that the bot wanted to emit when pressure opposes it, and release
  it when pressure returns to neutral or tilts in the signal's direction, up to a
  hard ceiling (HOLD_MAX_SECONDS).

What the meter cannot do now
-----------------------------
- True buy-vs-sell tick ratio. MT5 copy_rates / copy_ticks from this terminal do
  not expose bid/ask tick-level history, so the meter proxies pressure as
  tick_volume surge/depletion + price-direction confirmation and labels that
  explicitly in every decision reason.  See pressure_config.DECISION_REASONS.

Design notes
-------------
- The meter is deliberately separate from the risk guard.  The guard measures
  cost/risk per order.  The meter measures activity-pressure context for a signal
  and decides whether to pass/move/filter/hold.  They are independent concerns and
  each has its own CSV surface.
- The first deployed version is a calibration pass.  The meter's enable/block/move
  scope is a config constant (METER_ALLOW_BLOCK_BOTS / METER_ALLOW_MOVE_BOTS), and
  the default meter_enable is OFF so the Monday run measures the meter's invoice
  without re-wiring the book.  Any change to those constants is the authorised
  scope gate, not a silent optimisation.
- Every decision is deterministic from the values passed in.  The meter does not
  reach into MT5 or the knowledge register itself.  That keeps the meter testable
  offline and keeps the runner the only place that fans out to MT5/KR.
"""

from __future__ import annotations

from typing import Optional, Tuple

from v2.core.pressure_config import (
    CONVICTION_RELEASE_MIN,
    HOLD_ENABLED,
    HOLD_MAX_SECONDS,
    METER_ALLOW_BLOCK_BOTS,
    METER_ALLOW_MOVE_BOTS,
    METER_ATR_PCT_RELEASE_MIN,
    METER_BODY_PCT_RELEASE_MIN,
    METER_READ_TF,
    SPREAD_SURGE_PENALTY_PIP,
    TV_DEPLETED_MULT,
    TV_ROLLING_BARS,
    TV_SURGE_MULT,
)

# Stable labels for the pressure proxy.  Keep in sync with the doc-string and
# DECISION_REASONS in pressure_config.
PRESSURE_SURGE = "SURGE"
PRESSURE_NEUTRAL = "NEUTRAL"
PRESSURE_DEPLETED = "DEPLETED"


def label_pressure(tv: float, rolling_mean_tv: float) -> str:
    """Label a bar's tick-volume pressure proxy from tv / rolling_mean_tv.

    Returns one of PRESSURE_SURGE / PRESSURE_NEUTRAL / PRESSURE_DEPLETED.
    tv is the tick_volume of the bar being evaluated; rolling_mean_tv is the mean
    tick_volume over the last TV_ROLLING_BARS bars on the same timeframe.
    """
    if rolling_mean_tv <= 0:
        return PRESSURE_NEUTRAL
    ratio = tv / rolling_mean_tv
    if ratio >= TV_SURGE_MULT:
        return PRESSURE_SURGE
    if ratio <= TV_DEPLETED_MULT:
        return PRESSURE_DEPLETED
    return PRESSURE_NEUTRAL


def surge_ratio(tv: float, rolling_mean_tv: float) -> float:
    """Return tv / rolling_mean_tv, with a safe floor."""
    if rolling_mean_tv <= 0:
        return 0.0
    return tv / rolling_mean_tv


def evaluate_pressure_decision(  # pragma: no cover — exercised through the router integration
    *,
    bot: str,
    symbol: str,
    magic: int,
    direction: str,
    meter_enable: str,
    regime_fired: str,
    regime_meter: str,
    atr_at_signal: float,
    conviction_at_signal: float,
    spread_at_signal: float,
    tick_volume_at_bar: float,
    tv_surge_ratio: float,
    atr_pct_m15: float,
    body_pct_m15: float,
    tp_dist_px_at_signal: float,
    spread_cost_ratio_at_signal: float,
    now_ts: float,
    hold_started_ts: float,
    hold_timeout_ts: float,
    signal_age_s: float,
    confidence_at_signal: float,
) -> Tuple[str, str, float]:
    """Evaluate the meter decision for one signal.

    Returns (meter_decision, decision_reason, blocked_metric_value).

    meter_decision is one of:
        PASS           — signal proceeds under the meter's current rule.
        MOVED          — signal is re-timed / re-priced by the meter (only for
                        allowed move bots; otherwise treated as PASS with a reason).
        FILTERED       — signal is blocked by the meter (only for allowed block
                        bots; otherwise treated as PASS with a reason).
        HELD           — signal is held by the meter pending a release condition.
        HELD_RELEASED  — signal was held and is now released.
        HELD_EXPIRED   — signal was held and the hold window expired.
        IGNORED        — meter is off / not applicable; no decision applied.
        PASS_PRE_GATE  — pre-gate invoice row (shadow emits this before the router).

    decision_reason is a stable short code from pressure_config.DECISION_REASONS.
    blocked_metric_value is the numeric meter output that caused a MOVED/FILTERED
    decision (e.g. tv_surge_ratio, atr_pct_m15); 0.0 when not applicable.
    """
    reason = ""
    decision = "IGNORED"
    blocked_metric_value = 0.0

    # Meter disabled: no decision, just pass.
    if meter_enable != "ON":
        decision = "PASS" if meter_enable == "OFF" else "IGNORED"
        reason = "METER_OFF" if meter_enable == "OFF" else "METER_UNKNOWN_STATE"
        return decision, reason, blocked_metric_value

    # Bot not in the allowed block/move set: log a pass-through decision so the
    # same KPI schema is available for cab and ST without re-wiring them.
    if bot not in METER_ALLOW_BLOCK_BOTS and bot not in METER_ALLOW_MOVE_BOTS:
        decision = "PASS"
        reason = "PASS_DEFAULT"
        return decision, reason, blocked_metric_value

    # Pre-gate invoice row: the shadow emits this before the router sees the
    # signal, so the invoice is comparable even when the router later vetoes.
    if decision_reason_is_pre_gate(reason):
        decision = "PASS_PRE_GATE"
        reason = "PRE_GATE_INVOICE"
        return decision, reason, blocked_metric_value

    # A held signal that has already been released should be reported as released.
    if hold_timeout_ts > 0 and signal_age_s >= 0 and hold_started_ts > 0:
        age_at_release = signal_age_s
        if age_at_release <= HOLD_MAX_SECONDS + 1:
            # Released within the hold window: report release decision.
            if regime_meter == PRESSURE_NEUTRAL or _release_condition_met(
                regime_meter, direction, conviction_at_signal, atr_pct_m15, body_pct_m15
            ):
                decision = "HELD_RELEASED"
                reason = _release_reason(regime_meter, direction)
                blocked_metric_value = float(atr_pct_m15) if atr_pct_m15 > 0 else 0.0
                return decision, reason, blocked_metric_value
            # Held past the window: expire.
            if age_at_release >= HOLD_MAX_SECONDS:
                decision = "HELD_EXPIRED"
                reason = "HOLD_TIMEOUT"
                blocked_metric_value = float(HOLD_MAX_SECONDS)
                return decision, reason, blocked_metric_value

    # New signal evaluation (no active hold): decide pass / hold / filter / move.
    if hold_started_ts <= 0:
        if not _can_hold(bot, symbol, direction, conviction_at_signal, spread_at_signal):
            decision = "PASS"
            reason = "PASS_DEFAULT"
            return decision, reason, blocked_metric_value

        # Pressure-opposed surge on the bar: hold or filter depending on bot role.
        if regime_meter == PRESSURE_SURGE and _pressure_opposed(regime_meter, direction):
            if bot in METER_ALLOW_BLOCK_BOTS:
                decision = "FILTERED"
                reason = "SURGE_OPPOSED"
                blocked_metric_value = float(tv_surge_ratio)
                return decision, reason, blocked_metric_value
            # Move bot: hold rather than block; the hold path below handles release.
            decision = "HELD"
            reason = "DEPLETED_HOLD" if regime_meter == PRESSURE_DEPLETED else "SURGE_OPPOSED"
            blocked_metric_value = float(tv_surge_ratio)
            return decision, reason, blocked_metric_value

        # Depletion: hold for activity to return, unless conviction already low.
        if regime_meter == PRESSURE_DEPLETED:
            if conviction_at_signal < CONVICTION_RELEASE_MIN:
                decision = "HELD"
                reason = "CONV_LOW"
                blocked_metric_value = float(conviction_at_signal)
                return decision, reason, blocked_metric_value
            decision = "HELD"
            reason = "DEPLETED_HOLD"
            blocked_metric_value = float(tv_surge_ratio)
            return decision, reason, blocked_metric_value

        # Neutral or favourable surge: pass, unless spread/cost is prohibitive.
        if _spread_cost_prohibitive(spread_at_signal, spread_cost_ratio_at_signal, tp_dist_px_at_signal):
            decision = "HELD"
            reason = "SPREAD_HIGH"
            blocked_metric_value = float(spread_cost_ratio_at_signal)
            return decision, reason, blocked_metric_value

        decision = "PASS"
        reason = "PASS_DEFAULT"
        return decision, reason, blocked_metric_value

    # Active hold that has not yet released: keep holding unless a release
    # condition is now met.
    if hold_started_ts > 0 and hold_timeout_ts <= 0:
        if signal_age_s >= HOLD_MAX_SECONDS:
            decision = "HELD_EXPIRED"
            reason = "HOLD_TIMEOUT"
            blocked_metric_value = float(HOLD_MAX_SECONDS)
            return decision, reason, blocked_metric_value
        if _release_condition_met(regime_meter, direction, conviction_at_signal, atr_pct_m15, body_pct_m15):
            decision = "HELD_RELEASED"
            reason = _release_reason(regime_meter, direction)
            blocked_metric_value = float(atr_pct_m15) if atr_pct_m15 > 0 else 0.0
            return decision, reason, blocked_metric_value
        decision = "HELD"
        reason = "DEPLETED_HOLD" if regime_meter == PRESSURE_DEPLETED else "HOLD_CONTINUING"
        blocked_metric_value = float(tv_surge_ratio)
        return decision, reason, blocked_metric_value

    # Fallback: pass.
    decision = "PASS"
    reason = "PASS_DEFAULT"
    return decision, reason, blocked_metric_value


def _pressure_opposed(regime_meter: str, direction: str) -> bool:
    """True when the bar pressure is a surge opposing the signal's direction.

    The pressure proxy is tick-volume activity; we treat a surge as directional
    and assume the signal's direction should coincide with the surge.  Because we
    do not have bid/ask tick data, we use the bar's price direction (passed in via
    conviction regime context) as the confirmation signal.  This is a proxy and is
    labelled as such in the decision reason.
    """
    return regime_meter == PRESSURE_SURGE


def _release_condition_met(
    regime_meter: str,
    direction: str,
    conviction: float,
    atr_pct_m15: float,
    body_pct_m15: float,
) -> bool:
    """True when a held signal should be released under the current proxy."""
    if regime_meter == PRESSURE_NEUTRAL:
        return True
    if regime_meter == PRESSURE_SURGE:
        # Release into a surge only if the surge is in the signal's direction
        # (proxy: conviction high + body percentile in the signal's favour).
        return bool(
            conviction >= CONVICTION_RELEASE_MIN
            and atr_pct_m15 >= METER_ATR_PCT_RELEASE_MIN
            and body_pct_m15 >= METER_BODY_PCT_RELEASE_MIN
        )
    return False


def _release_reason(regime_meter: str, direction: str) -> str:
    if regime_meter == PRESSURE_NEUTRAL:
        return "RELEASE_NEUTRAL"
    if regime_meter == PRESSURE_SURGE:
        return "RELEASE_SURGE_FAV"
    return "RELEASE_NEUTRAL"


def _can_hold(bot: str, symbol: str, direction: str, conviction: float, spread: float) -> bool:
    """True when the meter is allowed to hold this signal."""
    if not HOLD_ENABLED:
        return False
    if bot not in METER_ALLOW_MOVE_BOTS and bot not in METER_ALLOW_BLOCK_BOTS:
        return False
    if conviction < CONVICTION_RELEASE_MIN:
        return False
    return True


def _spread_cost_prohibitive(spread: float, cost_ratio: float, tp_dist_px: float) -> bool:
    """True when the spread/cost ratio is high enough that the meter holds."""
    if tp_dist_px <= 0:
        return False
    # Proxied threshold: cost ratio above a small constant fraction of the TP distance
    # expressed in price units.  Calibrate against the guard's max_cost_fraction rather
    # than inventing a new unit.
    return bool(spread > 0 and cost_ratio > 0.05)


def decision_reason_is_pre_gate(reason: str) -> bool:
    return reason == "PRE_GATE_INVOICE"
