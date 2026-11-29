"""V2 regime routing — configuration and a per-bot regime-approval helper.

Scope: v2.  This is the regime-aware routing layer that sits on top of the
pressure meter and the existing bot/router/guard stack.  It does not replace any
of those.  It answers one question: "given the regime the oracle currently sees
for this symbol, should bot X even be allowed to propose a signal for this
symbol right now?"

Design notes
-------------
- This layer is deliberately measurement-first.  The default routing table is the
  "nothing routed by regime yet" table, so enabling the module does not change live
  behaviour.  Any change to the table is an explicit, reviewable scope gate.
- The regime vocabulary is the same one the estate already uses in
  MarketStateSnapshot.regime: TRENDING_UP, TRENDING_DOWN, RANGING, EXHAUSTION,
  plus UNKNOWN and any future addition.  The helper normalises on read, so a future
  schema change cannot silently split one regime into two.
- This is NOT a new entry signal.  The point from the audit was that the estate's
  edge is real but fragmented by regime, so the first high-value move is routing,
  not a new universal bot.  This module is that routing layer.
- Ghost routing is deliberately conservative: the default table keeps Ghost paused
  unless/until we have evidence it has edge in some regime.  That matches the audit's
  recommendation to not restart Ghost wide open.

Vocabulary
----------
The regime values this module understands:
    TRENDING_UP
    TRENDING_DOWN
    RANGING
    EXHAUSTION
    UNKNOWN
Any other value is treated as UNKNOWN.

What we can do now
-------------------
- Route by regime for any bot, using a per-bot set of approved regimes.
- Keep a per-bot/per-regime "paused unless evidence" flag so we can keep a bot out
  of a regime even if the raw regime is nominally approved, until the weekly table
  shows enough evidence.
- Pass through the same regime context into the meter KPI schema, so the routing
  decision and the meter decision are both measurable on the same signal.

What we cannot do now
----------------------
- Backtest regime routing against live outcomes until the regime labels are joined to
  the ledger outcomes and the router's per-signal regime_at_signal is logged.
- Route Ghost by regime into live until we have evidence it has edge in some regime;
  the default keeps it paused.
"""

from __future__ import annotations

from typing import FrozenSet, Optional, Set

# ---------------------------------------------------------------------------
# Regime vocabulary.  Keep in sync with MarketStateSnapshot.regime wherever
# possible.  UNKNOWN is the safe default for anything we do not explicitly model.
# ---------------------------------------------------------------------------

REGIME_TRENDING_UP = "TRENDING_UP"
REGIME_TRENDING_DOWN = "TRENDING_DOWN"
REGIME_RANGING = "RANGING"
REGIME_EXHAUSTION = "EXHAUSTION"
REGIME_UNKNOWN = "UNKNOWN"

ALL_REGIMES = frozenset({
    REGIME_TRENDING_UP,
    REGIME_TRENDING_DOWN,
    REGIME_RANGING,
    REGIME_EXHAUSTION,
    REGIME_UNKNOWN,
})

# ---------------------------------------------------------------------------
# Default regime routing table.
#
# Structure: bot_name -> frozenset of approved regimes.
#
# Default: empty approved set for every bot.  With an empty approved set, the
# routing helper returns False for every bot/symbol/regime, which means "no routing
# gate is applied yet" in the sense that nothing is enabled — but the helper is
# still the place that would enforce routing if a table were filled in.
#
# This is the place to edit when you want to enable regime routing for a bot.
# Do not edit the schema of this structure; edit the contents.
# ---------------------------------------------------------------------------

# Default regime routing table — measurement-first.
# Format: bot_name -> frozenset of approved regimes.
DEFAULT_REGIME_ROUTING_TABLE: dict[str, FrozenSet[str]] = {
    "SuperTrendBotV2": frozenset(),
    "GhostSniperBotV2": frozenset(),
    "CABSuperBotV2": frozenset(),
}

# Active regime routing table.  Copy of DEFAULT_REGIME_ROUTING_TABLE at import
# time, so the runner can mutate this in place if it wants to enable routing for
# one bot/regime without touching the default template.  Default is still empty.
REGIME_ROUTING_TABLE: dict[str, FrozenSet[str]] = {
    bot: frozenset(regs) for bot, regs in DEFAULT_REGIME_ROUTING_TABLE.items()
}


def set_regime_routing_for_bot(bot: str, regimes: set[str]) -> None:
    """Enable regime routing for one bot via the active table.

    This is the runtime hook the runner (or a manual test) can call to turn on
    regime routing for a bot without editing the source template.  Pass an empty
    set to disable that bot's regime routing again.

    This is deliberately separate from the default template so the decision to
    enable routing is explicit and auditable.
    """
    new_regimes = frozenset(normalise_regime(r) for r in regimes)
    REGIME_ROUTING_TABLE[bot] = new_regimes
    return new_regimes

# ---------------------------------------------------------------------------
# Per-bot regime approval helper.
# ---------------------------------------------------------------------------


def normalise_regime(regime: Optional[str]) -> str:
    """Normalise a regime string to the vocabulary above.

    Returns REGIME_UNKNOWN for None, empty, or anything not in the vocabulary.
    """
    if not regime:
        return REGIME_UNKNOWN
    r = regime.strip().upper()
    if r in ALL_REGIMES:
        return r
    return REGIME_UNKNOWN


def is_regime_approved_for_bot(
    regime: Optional[str],
    bot: str,
    routing_table: Optional[dict[str, FrozenSet[str]]] = None,
    paused_regimes: Optional[dict[str, FrozenSet[str]]] = None,
) -> bool:

    """Return True if bot is approved to trade regime for this symbol right now.

    Parameters
    ----------
    regime : the regime the oracle currently sees for the symbol, or None.
    bot : the bot name that would emit the signal.
    routing_table : bot -> frozenset of approved regimes.  If None, uses the
        default (empty) table, which approves nothing.
    paused_regimes : bot -> frozenset of regimes that are explicitly paused even if
        nominally approved.  If None, no extra pause is applied.

    Returns True only when:
      - regime normalises to a known regime,
      - the bot has that regime in its approved set,
      - the regime is not in the bot's paused set.
    """
    regime = normalise_regime(regime)
    table = routing_table if routing_table is not None else DEFAULT_REGIME_ROUTING_TABLE
    paused = paused_regimes if paused_regimes is not None else {}
    approved = table.get(bot, frozenset())
    if regime not in approved:
        return False
    if paused and regime in paused.get(bot, frozenset()):
        return False
    return True


def bot_regime_approval_summary(
    routing_table: Optional[dict[str, FrozenSet[str]]] = None,
    paused_regimes: Optional[dict[str, FrozenSet[str]]] = None,
) -> dict[str, dict[str, bool]]:
    """Return a summary of which bot/regime pairs are currently approved.

    Returns {bot: {regime: approved_bool}} for every bot in the table and every
    known regime.  Useful for a dashboard or a weekly readiness report.
    """
    table = routing_table or DEFAULT_REGIME_ROUTING_TABLE
    paused = paused_regimes or {}
    summary: dict[str, dict[str, bool]] = {}
    for bot, approved in table.items():
        per_bot: dict[str, bool] = {}
        for regime in sorted(ALL_REGIMES):
            if regime not in approved:
                per_bot[regime] = False
            elif regime in paused.get(bot, frozenset()):
                per_bot[regime] = False
            else:
                per_bot[regime] = True
        summary[bot] = per_bot
    return summary


def paused_regimes_example() -> dict[str, FrozenSet[str]]:
    """Example paused-regimes structure.

    This is NOT wired by default.  It exists so you can see the intended shape when
    you want to pause a bot in a regime pending evidence.
    """
    return {
        "GhostSniperBotV2": frozenset({REGIME_TRENDING_UP, REGIME_TRENDING_DOWN}),
    }


# ---------------------------------------------------------------------------
# Regime evidence table helper.
#
# This is the standing table that the weekly readout can fill in from the joined
# ledger + meter KPI data.  It is a description of what we would track, not a live
# book.  Until it is filled in from real data, any routing that depends on it should
# be treated as a hypothesis.
# ---------------------------------------------------------------------------


class RegimeEvidenceRow:
    """One cell of per-bot/per-regime evidence.

    Keep this immutable-ish: build a new row per weekly update rather than editing
    in place, so the weekly history is reconstructable.
    """

    def __init__(
        self,
        *,
        bot: str = "",
        regime: str = "",
        n_trades: int = 0,
        n_wins: int = 0,
        sum_pnl_usd: float = 0.0,
        mean_pnl_usd: float = 0.0,
        win_rate_pct: float = 0.0,
        atr_winner_mean: float = 0.0,
        atr_loser_mean: float = 0.0,
        conviction_winner_mean: float = 0.0,
        conviction_loser_mean: float = 0.0,
        spread_winner_mean: float = 0.0,
        spread_loser_mean: float = 0.0,
        session_split: dict[str, int] = None,
        meter_decisions: dict[str, int] = None,
        evidence_level: str = "none",
        updated_utc: str = "",
    ):
        self.bot = bot
        self.regime = normalise_regime(regime)
        self.n_trades = n_trades
        self.n_wins = n_wins
        self.sum_pnl_usd = sum_pnl_usd
        self.mean_pnl_usd = mean_pnl_usd
        self.win_rate_pct = win_rate_pct
        self.atr_winner_mean = atr_winner_mean
        self.atr_loser_mean = atr_loser_mean
        self.conviction_winner_mean = conviction_winner_mean
        self.conviction_loser_mean = conviction_loser_mean
        self.spread_winner_mean = spread_winner_mean
        self.spread_loser_mean = spread_loser_mean
        self.session_split = dict(session_split or {})
        self.meter_decisions = dict(meter_decisions or {})
        self.evidence_level = evidence_level
        self.updated_utc = updated_utc

    def __repr__(self) -> str:
        return (
            f"RegimeEvidenceRow(bot={self.bot!r}, regime={self.regime!r}, "
            f"n={self.n_trades}, wr={self.win_rate_pct:.1f}%, "
            f"mean=${self.mean_pnl_usd:+.2f}, level={self.evidence_level!r})"
        )


def evidence_level_from_counts(n_trades: int, n_wins: int) -> str:
    """Coarse evidence level for a regime cell.

    This is intentionally conservative so we do not route on thin samples.
    - "none": not enough trades to say anything.
    - "thin": some trades, but too few to trust routing on.
    - "promising": enough trades to look at, but not yet enough to route live.
    - "tracked": enough trades that the cell is worth watching weekly.
    - "routable": enough trades and a clear enough edge that routing is a candidate.
    """
    if n_trades < 20:
        return "none"
    if n_trades < 50:
        return "thin"
    if n_wins >= n_trades * 0.45 and n_trades >= 50:
        return "promising"
    if n_trades >= 80:
        return "tracked"
    return "thin"


def build_regime_evidence_table(
    rows: list[dict],
    *,
    bot_col: str = "bot",
    regime_col: str = "regime",
    pnl_col: str = "pnl",
    atr_col: str = "atr",
    conviction_col: str = "conviction",
    spread_col: str = "spread",
    session_col: str = "session",
    meter_decision_col: str = "meter_decision",
) -> dict[tuple[str, str], RegimeEvidenceRow]:
    """Build a per-bot/per-regime evidence table from joined rows.

    rows : list of dicts, each with at least bot/col/regime/pnl/atr/conviction/spread.
    Returns {(bot, regime): RegimeEvidenceRow}.
    """
    from collections import defaultdict

    buckets: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows:
        bot = r.get(bot_col, "")
        regime = normalise_regime(r.get(regime_col))
        buckets[(bot, regime)].append(r)

    table: dict[tuple[str, str], RegimeEvidenceRow] = {}
    for (bot, regime), items in buckets.items():
        n = len(items)
        wins = [it for it in items if float(it.get(pnl_col, 0) or 0) > 0]
        n_wins = len(wins)
        sum_pnl = sum(float(it.get(pnl_col, 0) or 0) for it in items)
        mean_pnl = sum_pnl / n if n else 0.0
        wr = 100.0 * n_wins / n if n else 0.0

        atr_wins = [float(it.get(atr_col, 0) or 0) for it in wins if float(it.get(atr_col, 0) or 0) > 0]
        atr_losses = [float(it.get(atr_col, 0) or 0) for it in items if it not in wins and float(it.get(atr_col, 0) or 0) > 0]
        atr_winner_mean = sum(atr_wins) / len(atr_wins) if atr_wins else 0.0
        atr_loser_mean = sum(atr_losses) / len(atr_losses) if atr_losses else 0.0

        conv_wins = [float(it.get(conviction_col, 0) or 0) for it in wins if float(it.get(conviction_col, 0) or 0) > 0]
        conv_losses = [float(it.get(conviction_col, 0) or 0) for it in items if it not in wins and float(it.get(conviction_col, 0) or 0) > 0]
        conviction_winner_mean = sum(conv_wins) / len(conv_wins) if conv_wins else 0.0
        conviction_loser_mean = sum(conv_losses) / len(conv_losses) if conv_losses else 0.0

        spread_wins = [float(it.get(spread_col, 0) or 0) for it in wins if float(it.get(spread_col, 0) or 0) > 0]
        spread_losses = [float(it.get(spread_col, 0) or 0) for it in items if it not in wins and float(it.get(spread_col, 0) or 0) > 0]
        spread_winner_mean = sum(spread_wins) / len(spread_wins) if spread_wins else 0.0
        spread_loser_mean = sum(spread_losses) / len(spread_losses) if spread_losses else 0.0

        session_split: dict[str, int] = {}
        for it in items:
            s = it.get(session_col, "") or "UNKNOWN"
            session_split[s] = session_split.get(s, 0) + 1

        meter_decisions: dict[str, int] = {}
        for it in items:
            md = it.get(meter_decision_col, "") or "UNKNOWN"
            meter_decisions[md] = meter_decisions.get(md, 0) + 1

        level = evidence_level_from_counts(n, n_wins)
        table[(bot, regime)] = RegimeEvidenceRow(
            bot=bot,
            regime=regime,
            n_trades=n,
            n_wins=n_wins,
            sum_pnl_usd=sum_pnl,
            mean_pnl_usd=mean_pnl,
            win_rate_pct=wr,
            atr_winner_mean=atr_winner_mean,
            atr_loser_mean=atr_loser_mean,
            conviction_winner_mean=conviction_winner_mean,
            conviction_loser_mean=conviction_loser_mean,
            spread_winner_mean=spread_winner_mean,
            spread_loser_mean=spread_loser_mean,
            session_split=session_split,
            meter_decisions=meter_decisions,
            evidence_level=level,
        )
    return table
