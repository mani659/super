"""V2 pressure-meter calibration constants and KPI contract.

Scope: v2.  These constants are the single place that new pressure signals
(tick-volume surge, cross-timeframe ATR/body percentile) read from the
market oracle plug into the bot/router/guard decision path, and into the
per-signal KPI log line that feeds the week-over-week comparison.

The first deployed version is a calibration pass: the meter is allowed to
change arb entries (Ghost only), but its decisions are logged with a reason
so we can compare the filtered versus unfiltered slate next week without
retro-fitting.  Cab and ST pass through this module's logging hooks so the
same KPI schema is available for them; they are not blocked by the meter.

What we can measure now
-----------------------
- tick_volume per bar (MT5 Rate.tick_volume) — activity count, not money.
- cross-timeframe ATR & body-range percentile from MarketStateSnapshot.
- conviction from the bot that emitted the signal.
- spread at signal time.

What we can not measure now
---------------------------
- true buy-vs-sell tick ratio (bid/ask tick-level data is not available
  from copy_rates / copy_ticks in this terminal).  The meter therefore
  proxies "pressure" as tick-volume surge/depletion plus price-direction
  confirmation, and explicitly labels that as a proxy in every log line.

KPI schema (every measured/blocked/measured-override signal writes one line)
-----------------------------------------------------------------------------
Columns are stable for week-over-week comparison.  Do not reorder or rename
them.  New optional columns may be appended only with a new column name that
does not collide with an existing one.

meter_enable, bot, magic, symbol, direction, regime_fired, regime_meter,
ATR@signal, conviction@signal, spread@signal, tick_volume@bar, tv_surge_ratio,
atr_pct@M15, body_pct@M15, meter_decision, decision_reason, hold_started_ts,
hold_timeout_ts, signal_age_s, outcome_event, outcome_minutes, outcome_pnl_usd,
confidence@signal, spread_cost_ratio@signal, holding_penalty_usd, overlap_cost_usd,
tp_dist_px@signal, benchmark_pnl_usd, blocked_metric_value

Where:
- meter_enable: "ON"|"OFF" — whether the meter was active for this signal.
- regime_fired: regime string the bot saw at signal time (or "" if not used).
- regime_meter: meter's pressure label for the bar the signal is evaluated on
  (SURGE|NEUTRAL|DEPLETED), proxy-indicated.
- TV_surge_ratio = tick_volume_at_bar / rolling_mean_tick_volume.  1.0 = flat.
- atr_pct@M15, body_pct@M15: percentile values from the M15 snapshot at signal
  time (or -1 when not available) — the meter's cross-timeframe inputs.
- meter_decision: PASS|MOVED|FILTERED|HELD|IGNORED|HELD_RELEASED|HELD_EXPIRED.
- decision_reason: stable short reason code — see DECISION_REASONS.
- hold_started_ts / hold_timeout_ts: unix timestamps (or 0 if no hold).
- signal_age_s: seconds between signal emit and either fill or release, for
  held/released signals the age at release; for passed signals age at fill.
- outcome_event: the known outcome label so far — FILLED|RELEASED|EXPIRED|STILL_OPEN.
- outcome_minutes: minutes from signal to outcome (or -1 if still open).
- outcome_pnl_usd: realised PnL in USD when known (or 0.0 when not).
- confidence@signal: the bot's own conviction/emission confidence at the signal.
- spread_cost_ratio@signal: spread_cost / (entry_dist_to_sl) proxy, so the
  meter's cost effect is comparable across symbols.
- holding_penalty_usd: modelled opportunity cost of holding the signal (proxy
  when exact fill price is unknown; 0.0 for passed signals).
- overlap_cost_usd: modelled cost when the held signal finally fills and overlaps
  a later more-favourable bar (proxy; 0.0 for passed signals).
- tp_dist_px@signal: the bot's intended TP distance in price units at signal time.
- benchmark_pnl_usd: the PnL that the same signal would have produced had it
  been entered at the meter's release/bar time under the same SL/TP (proxy;
  0.0 when not computed).  Used to judge whether holding improved or worsened
  expected outcome.
- blocked_metric_value: the numeric meter output that caused a MOVED/FILTERED
  decision (e.g. TV_surge_ratio, atr_pct@M15).  0.0 when not applicable.

DECISION_REASONS (keep short, keep stable, add new ones at the end)
--------------------------------------------------------------------
 SURGE_OPPOSED        — tick-volume surge against the signal's direction.
 DEPLETED_HOLD        — depletion, holding for activity to return in signal dir.
 CONV_LOW             — bot conviction below release threshold (hold, optional).
 SPREAD_HIGH          — spread at signal above meter spread cap (hold or filter).
 HOLD_TIMEOUT         — hold window elapsed without release condition (release).
 RELEASE_NEUTRAL      — pressure returned to neutral in signal's favour.
 RELEASE_SURGE_FAV   — surge in signal's favour (preferred release trigger).
 CONV_OK_POST_HOLD    — conviction still acceptable at release (still release).
 DIRECTION_CONFIRMED  — price moved in signal direction while held.
 DIRECTION_REVERSED  — price reversed while held (stronger release).
 METER_OFF            — meter disabled; signal passes unconditionally.
 PASS_DEFAULT         — no release/filter condition met; signal proceeds.
 OVERLAP_WORSE        — benchmark post-hold PnL worse than pre-hold; logged only.
"""

from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------------------
# Calibration defaults for the first deployed version
# These are deliberately conservative so the Monday run is a measurement run,
# not a live alternative strategy.  They can be tightened only after the KPI
# CSV shows the meter's filtered/better/worse numbers against the benchmark.
# ---------------------------------------------------------------------------

# Tick-volume surge/depletion bands, expressed relative to the rolling mean
# of tick_volume over the last TV_ROLLING_BARS bars on the same timeframe the
# bot is evaluating on.  1.0 == exactly at the rolling mean.
TV_ROLLING_BARS = 20

TV_SURGE_MULT = 1.4          # bar tick_volume / rolling_mean >= this => SURGE
TV_DEPLETED_MULT = 0.6       # bar tick_volume / rolling_mean <= this => DEPLETED
TV_NEUTRAL_BAND = (TV_DEPLETED_MULT, TV_SURGE_MULT)

# Holding / release behaviour
HOLD_ENABLED = True          # first version: hold logic live so we can measure it
HOLD_MAX_SECONDS = 240       # hard ceiling — release a held signal after this
HOLD_RELEASE_AT_NEUTRAL = True
HOLD_RELEASE_AT_SURGE_FAV = True

# Control which bots the meter is allowed to change.  Other bots are only
# logged through, never blocked or moved.  Cab and ST pass-through only in
# v1 because the strongest pre-existing evidence is on ATR per bot (not yet
# on tick-volume pressure); that is the honest scope, not a limitation we fake.
METER_ALLOW_BLOCK_BOTS = frozenset(["GhostSniperBotV2"])
METER_ALLOW_MOVE_BOTS = frozenset(["GhostSniperBotV2"])

# Conviction / spread release thresholds (meters may hold a signal that the
# bot already wanted to emit; these are the meter-side gates on top of the
# bot's own conviction).
CONVICTION_RELEASE_MIN = 50.0     # meter will not release a signal below this
SPREAD_SURGE_PENALTY_PIP = 0.5    # extra spread tolerance (pip units) when a
                                   # held signal sits through a surge in its dir

# Outcome/benchmark helper: how many bars of "what-if" we use when estimating
# the benchmark PnL of a released signal.  Small, because we only want a
# directionally honest proxy, not a fitted backtest.
BENCHMARK_BARS = 1

# Cross-timeframe meter inputs: which snapshot timeframe the meter reads ATR
# and body percentile from when the signal's bot is on a different timeframe.
METER_READ_TF = "M15"             # percentile source for atr_pct/body_pct
METER_ATR_PCT_RELEASE_MIN = 30.0  # do not release into very-low ATR regime
                                   # unless pressure already favoured release
METER_BODY_PCT_RELEASE_MIN = 35.0 # body percentile floor for a release in
                                   # the signal's direction

# Logging
KNOWLEDGE_REGISTER_METER_CSV = "meter_signals_v1_kpi.csv"

# Column order — the stable schema.  Keep in sync with the doc-string above.
KPI_COLUMNS = [
    "meter_enable",
    "bot",
    "magic",
    "symbol",
    "direction",
    "regime_fired",
    "regime_meter",
    "ATR@signal",
    "conviction@signal",
    "spread@signal",
    "tick_volume@bar",
    "tv_surge_ratio",
    "atr_pct@M15",
    "body_pct@M15",
    "meter_decision",
    "decision_reason",
    "hold_started_ts",
    "hold_timeout_ts",
    "signal_age_s",
    "outcome_event",
    "outcome_minutes",
    "outcome_pnl_usd",
    "confidence@signal",
    "spread_cost_ratio@signal",
    "holding_penalty_usd",
    "overlap_cost_usd",
    "tp_dist_px@signal",
    "benchmark_pnl_usd",
    "blocked_metric_value",
]

DECISION_REASONS = [
    "SURGE_OPPOSED",
    "DEPLETED_HOLD",
    "CONV_LOW",
    "SPREAD_HIGH",
    "HOLD_TIMEOUT",
    "RELEASE_NEUTRAL",
    "RELEASE_SURGE_FAV",
    "CONV_OK_POST_HOLD",
    "DIRECTION_CONFIRMED",
    "DIRECTION_REVERSED",
    "METER_OFF",
    "PASS_DEFAULT",
    "OVERLAP_WORSE",
]

# Out-of-band bookkeeping fields appended by the KPI writer to each row for
# traceability.  These are NOT part of the KPI_COLUMNS schema (they are
# single-run metadata), but the CSV header must still carry them so an analyst
# can group rows by run.
RUN_METADATA_FIELDS = [
    "run_id",
    "process_start_utc",
    "symbol_allowlist_snapshot",
    "meter_calib_snapshot",
    "risk_guard_config_snapshot",
    "shadow_config_snapshot",
    "cab_immediate_exit_snapshot",
    "dispatch_slot_ms",
    "park_slot_ms",
    "allocator_rejections",
    "raw_logging_mode",
]


@dataclass
class MeterRecord:
    """One per-signal meter decision record.  Serialised to the KPI CSV."""

    run_id: str = ""
    meter_enable: str = ""
    bot: str = ""
    magic: int = 0
    symbol: str = ""
    direction: str = ""
    regime_fired: str = ""
    regime_meter: str = ""
    atr_at_signal: float = 0.0
    conviction_at_signal: float = 0.0
    spread_at_signal: float = 0.0
    tick_volume_at_bar: float = 0.0
    tv_surge_ratio: float = 0.0
    atr_pct_m15: float = -1.0
    body_pct_m15: float = -1.0
    meter_decision: str = ""
    decision_reason: str = ""
    hold_started_ts: float = 0.0
    hold_timeout_ts: float = 0.0
    signal_age_s: float = 0.0
    outcome_event: str = ""
    outcome_minutes: float = -1.0
    outcome_pnl_usd: float = 0.0
    confidence_at_signal: float = 0.0
    spread_cost_ratio_at_signal: float = 0.0
    holding_penalty_usd: float = 0.0
    overlap_cost_usd: float = 0.0
    tp_dist_px_at_signal: float = 0.0
    benchmark_pnl_usd: float = 0.0
    blocked_metric_value: float = 0.0
    # run metadata (not KPI schema; appended by writer)
    process_start_utc: str = ""
    symbol_allowlist_snapshot: str = ""
    meter_calib_snapshot: str = ""
    risk_guard_config_snapshot: str = ""
    shadow_config_snapshot: str = ""
    cab_immediate_exit_snapshot: str = ""
    dispatch_slot_ms: float = 0.0
    park_slot_ms: float = 0.0
    allocator_rejections: int = 0
    raw_logging_mode: str = ""


def meter_record_from_signal(
    signal,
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
) -> MeterRecord:
    """Low-level constructor used by the meter gate and the logging path.

    Kept separate from the decision so callers that only want to log a
    pre-decision snapshot (for example the bot's own emission point) can do
    so without importing the decision logic.
    """
    return MeterRecord(
        meter_enable=meter_enable,
        bot=getattr(signal, "bot_name", ""),
        magic=getattr(signal, "magic_number", 0),
        symbol=getattr(signal, "symbol", ""),
        direction=getattr(signal, "order_type", ""),
        regime_fired=regime_fired,
        regime_meter=regime_meter,
        atr_at_signal=float(atr_at_signal),
        conviction_at_signal=float(conviction_at_signal),
        spread_at_signal=float(spread_at_signal),
        tick_volume_at_bar=float(tick_volume_at_bar),
        tv_surge_ratio=float(tv_surge_ratio),
        atr_pct_m15=float(atr_pct_m15),
        body_pct_m15=float(body_pct_m15),
    )


def calibration_snapshot(*, allow_block_bots: str = "", allow_move_bots: str = "",
                         tv_surge_mult: float = 0.0, tv_depleted_mult: float = 0.0,
                         hold_max_seconds: int = 0, hold_enabled: bool = False,
                         conviction_release_min: float = 0.0,
                         spread_surge_penalty_pip: float = 0.0,
                         meter_read_tf: str = "", atr_pct_release_min: float = 0.0,
                         body_pct_release_min: float = 0.0) -> str:
    """Stable one-line description of the meter calibration active for a run.

    The runner snapshots this once at startup and writes it into every KPI row
    so a week-over-week comparison does not need to reopen config files.
    """
    parts = []
    parts.append(f"TV_SURGE_MULT={tv_surge_mult:g}")
    parts.append(f"TV_DEPLETED_MULT={tv_depleted_mult:g}")
    parts.append(f"HOLD_MAX_SECONDS={hold_max_seconds}")
    parts.append(f"HOLD_ENABLED={hold_enabled}")
    parts.append(f"METER_ALLOW_BLOCK_BOTS={allow_block_bots}")
    parts.append(f"METER_ALLOW_MOVE_BOTS={allow_move_bots}")
    parts.append(f"CONVICTION_RELEASE_MIN={conviction_release_min:g}")
    parts.append(f"SPREAD_SURGE_PENALTY_PIP={spread_surge_penalty_pip:g}")
    parts.append(f"METER_READ_TF={meter_read_tf}")
    parts.append(f"METER_ATR_PCT_RELEASE_MIN={atr_pct_release_min:g}")
    parts.append(f"METER_BODY_PCT_RELEASE_MIN={body_pct_release_min:g}")
    return ";".join(parts)
