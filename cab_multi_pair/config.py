"""
==================================================================
                  CAB MASTER - CONFIGURATION
==================================================================
Central source of truth for terminal paths, risk settings,
and symbol-specific parameters.
==================================================================
"""

import os
import MetaTrader5 as mt5
from datetime import datetime, timedelta, timezone

# --- SYSTEM & TERMINAL PATHS ---
TERMINAL_PATH = r"C:\Program Files\MetaTrader 5 EXNESS - Copy\terminal64.exe"
COMMON_PATH   = r"C:\Users\ABRAR\AppData\Roaming\MetaQuotes\Terminal\Common\Files"
HEARTBEAT_FILE = os.path.join(COMMON_PATH, "cab_heartbeat.txt")
LEDGER_FILE   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cab_performance_ledger.csv")

# --- GLOBAL ENGINE CONSTANTS ---
MAGIC_NUMBER     = 999555
COOLDOWN_MINUTES = 15
TF_ATR           = mt5.TIMEFRAME_H1
STAGNATION_HOURS = 24

# ── Stop-tail control (fix-stop-tail) ────────────────────────────────────────
# The BE gate only arms after a +peak of BE_GATE_R, so a trade that never moves in
# favour has no protection until the broker stop. Over the Sep-12 audit window 26 of
# 167 ledger rows were BROKER_SL exits realising a full -0.981R and they cost -$2,208,
# more than the segment's entire net loss. Once a trade is this many hours old and has
# still not armed its BE gate, the stop is pulled in to half the initial risk.
# 0 disables the rule.
HALF_RISK_AFTER_HOURS = 6.0

# ── Hard loss caps (fix-loss-cap) ────────────────────────────────────────────
# See trade_manager.enforce_loss_caps(). Fractions of starting equity, measured on
# FLOATING loss, checked once per cycle per symbol and across the whole book.
SYMBOL_LOSS_CAP_PCT    = 0.02
PORTFOLIO_LOSS_CAP_PCT = 0.05

# --- VOLATILITY GROUPS ---
# HIGH: crypto/metals/index/oil — wider swings, wider trailing gates
# LOW:  FX majors/crosses — tighter swings, tighter gates
VOL_GROUPS = {
    "HIGH": ["BTCUSDm", "ETHUSDm", "XAUUSDm", "XAGUSDm", "USTECm", "USOILm"],
    "LOW":  ["EURUSDm", "GBPUSDm", "USDJPYm", "EURGBPm", "AUDNZDm"],
}

def get_vol_group(symbol: str) -> str:
    """Returns 'HIGH' or 'LOW' for the given symbol."""
    for group, syms in VOL_GROUPS.items():
        if symbol in syms:
            return group
    return "HIGH"

# --- PAIR-SPECIFIC CONFIGURATIONS ---
# BE_GATE_R / LOCK_GATE_R split by volatility group
# H1_MIN_HOURS: minimum age before H1 structural breach check fires
#   HIGH = 6.0h (legacy default), LOW = 12.0h (slower FX cycles)
PAIRS = {
    # --- HIGH VOLATILITY ---
    "XAUUSDm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 500,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 1.0,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 6.0
    },
    "BTCUSDm": {
        "RISK_PERCENT": 0.5,
        "ATR_MULT_SL": 3.0,
        "MAX_SPREAD": 2000,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 1.5,
        "PARTIAL_R": 2.0,
        "H1_MIN_HOURS": 6.0
    },
    "ETHUSDm": {
        "RISK_PERCENT": 0.5,
        "ATR_MULT_SL": 3.0,
        "MAX_SPREAD": 1500,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 1.5,
        "PARTIAL_R": 2.0,
        "H1_MIN_HOURS": 6.0
    },
    "USTECm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 300,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 1.0,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 6.0
    },
    "USOILm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 100,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 1.0,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 6.0
    },
    # fix-symbol-risk: XAGUSDm is the worst symbol in every CAB variant that trades
    # it (cab_super CAB -$4.03/trade worst-of-11; V2 CAB -$6.10/trade, -$347.85 total
    # = 127% of CAB's net loss; this bot -0.169R average). Risk halved pending a
    # symbol-level review.
    "XAGUSDm": {
        "RISK_PERCENT": 0.5,
        "ATR_MULT_SL": 3.0,
        "MAX_SPREAD": 200,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 1.2,
        "PARTIAL_R": 2.0,
        "H1_MIN_HOURS": 6.0
    },
    # --- LOW VOLATILITY ---
    "EURUSDm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 50,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 0.8,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 12.0
    },
    "GBPUSDm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 80,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 0.8,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 12.0
    },
    "USDJPYm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 80,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 0.8,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 12.0
    },
    "EURGBPm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 80,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 0.8,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 12.0
    },
    "AUDNZDm": {
        "RISK_PERCENT": 1.0,
        "ATR_MULT_SL": 2.5,
        "MAX_SPREAD": 100,
        "BE_GATE_R": 0.5,
        "LOCK_GATE_R": 0.8,
        "PARTIAL_R": 1.5,
        "H1_MIN_HOURS": 12.0
    }
}

# ── Competition Week 1 policy (competition-week1, 17 Oct 2026) ───────────────
# Post-gate pair P&L (n≈237) sits at the bottom of the book in GBPUSDm (≈ −$239)
# and XAUUSDm (≈ −$223), with USOILm next (≈ −$149), while the process itself is
# still BE_Hit-driven (BE_Hit True pays, BE_Hit False / BROKER_SL bleeds). Week 1
# of the competition therefore removes the tax instead of rewriting the signal:
# new entries are paused on the two worst names, USOILm keeps its rules at half
# risk, and every other pair — entry signal, BE/LOCK formulas, vol-group
# thresholds, loss caps and MAGIC_NUMBER — is untouched.
#
# Paused symbols stay in SYMBOLS on purpose: manage_open_trades() still runs on
# their open tickets, loss caps still arm on them, and the ledger keeps closing
# them normally. Only the NEW-ENTRY path in execution.execute_entries() is gated.
PAUSED_SYMBOLS = ["GBPUSDm", "XAUUSDm"]

# ── Competition Week 6 policy (competition-week6, 21 Nov 2026) ───────────────
# Week 5 (15–21 Nov) closed n=21 / −$329.79: BE_False 12 trades −$609.33, and the
# loss was concentrated where the multiplier was still 1.0 — USTECm −$183.00 on
# 3 closes (3/3 BE_False) and EURGBPm the standing competition-era drag (15 closes,
# −$642.32 since 17 Oct, 13/15 BE_False). Owner decision: extend the half-risk
# multiplier to USTECm and EURGBPm. This is a NAMED universe/risk pass, not a pure
# freeze — the entry signal, SL/BE/LOCK formulas, spread gate, RISK_OFF filter,
# loss caps, MAGIC_NUMBER and order-request shape are unchanged.
#
# Multiplier applied on top of PAIRS[sym]["RISK_PERCENT"] at entry sizing time.
# 0.5 = half risk; absent symbol = 1.0 (unchanged).
RISK_MULTIPLIER = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}

# ── News entry block (entries only, never flatten) ───────────────────────────
# Blocks NEW entries inside UTC windows ± NEWS_BLOCK_PAD_MIN on both ends.
# Open positions are ALWAYS managed — this gates new orders only, never closes
# or flattens existing risk. Static list (no auto calendar fetch).
#
# Seed list for week of ~20 Dec 2026 — OPERATOR MUST VERIFY against the official
# calendar before the week. Replace the placeholder with real Tier-1 windows.
# Format: ("YYYY-MM-DD HH:MM", "YYYY-MM-DD HH:MM") — times are UTC.
# An empty list = never blocks (safe default); ENABLED=True keeps the switch live.
NEWS_BLOCK_ENABLED = True
NEWS_BLOCK_PAD_MIN = 45  # minutes each side of every window
NEWS_BLOCK_WINDOWS_UTC = [
    # Example placeholder only — replace with real Tier-1 windows:
    # ("2026-12-XX HH:MM", "2026-12-XX HH:MM"),
]


def active_news_window(now_utc=None):
    """Returns the (start_s, end_s) window whose padded span contains now (UTC),
    or None when no window is active / feature disabled."""
    if not NEWS_BLOCK_ENABLED:
        return None
    now = now_utc or datetime.now(timezone.utc)
    pad = timedelta(minutes=NEWS_BLOCK_PAD_MIN)
    for start_s, end_s in NEWS_BLOCK_WINDOWS_UTC:
        start = datetime.strptime(start_s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        end = datetime.strptime(end_s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        if (start - pad) <= now <= (end + pad):
            return (start_s, end_s)
    return None


def news_block_active(now_utc=None) -> bool:
    """True when now (UTC) falls inside any news window expanded by the pad."""
    return active_news_window(now_utc) is not None


def news_entry_blocked(symbol=None) -> bool:
    """Thin wrapper for call sites; `symbol` accepted for future per-symbol windows."""
    return news_block_active()


def is_paused(symbol: str) -> bool:
    """True when a symbol must not open NEW entries (management still runs)."""
    return symbol in PAUSED_SYMBOLS


def get_risk_percent(symbol: str) -> float:
    """Effective RISK_PERCENT for a new entry = pair base x policy multiplier."""
    base = PAIRS.get(symbol, {}).get("RISK_PERCENT", 1.0)
    return base * RISK_MULTIPLIER.get(symbol, 1.0)


# Derived list for legacy backward-compatibility
SYMBOLS = list(PAIRS.keys())