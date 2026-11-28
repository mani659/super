# config.py
MAGIC_INVERSION = 9995551
MAGIC_CONTINUATION = 9995552
MAGIC_GRID = 9995553

SYMBOLS = ['XAUUSDm', 'BTCUSDm', 'ETHUSDm', 'USTECm', 'USOILm', 'EURUSDm', 'GBPUSDm', 'USDJPYm', 'EURGBPm', 'AUDNZDm', 'XAGUSDm']
TERMINAL_PATH = r"C:\Program Files\MetaTrader 5 EXNESS - Copy (2)\terminal64.exe"

ATR_PERIOD = 14
ATR_MULT_SL = 2.5
REWARD_MULTIPLIER = 2.0
RISK_PERCENT = 0.01

RETIRED_SYMBOLS = ["GBPUSDm", "USDJPYm", "EURGBPm"]

# Symbols open to normal trading (kept from original SYMBOLS)
ACTIVE_SYMBOLS = ['EURUSDm', 'AUDNZDm', 'USOILm', 'BTCUSDm', 'ETHUSDm', 'XAGUSDm']

ENABLE_CONTINUATION = False  # Post-gate 13 Sep 2026: Cont entries disabled; manage_* still runs

# ── Grid recovery addon + breakeven exit (grid-recovery-addon) ───────────────
# Operator product decision: if the grid keeps a multi-leg book, the ADDON must
# be a RECOVERY leg (sized to cover the BASE open loss + costs), not a second
# roughly-equal "hope" leg, and the basket must exit at breakeven + costs
# instead of waiting for a full 0.5 * H4_ATR scrape beyond VWAP.
# Rationale and formula: docs/grid_recovery_addon_notes.md
GRID_MAX_LEGS = 2                 # BASE + ONE recovery addon. No deeper ladder.
GRID_ADDON_MAX_UNITS = 2.0        # addon ceiling as a multiple of the 1% risk unit (anti-martingale)
GRID_RECOVERY_DIST_ATR = 0.25     # floor on the assumed recovery distance, in H4 ATR
GRID_COST_BUFFER_USD_FLOOR = 5.0  # min cost buffer added to the BASE open loss when sizing the addon
GRID_COST_BUFFER_PCT = 0.05       # cost buffer as a fraction of the BASE open loss
GRID_COST_EXIT_USD_FLOOR = 5.0    # min basket profit that closes a multi-leg book (BE + costs)
GRID_COST_EXIT_PER_LEG_USD = 2.0  # additional buffer per leg on that BE exit

# ── CAB Smart Recovery v1 (demo hypothesis) ──────────────────────────────────
# Enable only in the standalone CAB environment. False preserves the preceding
# same-direction grid recovery path below via the feature branch in strat_grid.
SMART_RECOVERY_V1 = True
BASE_RISK_FRAC = 0.45
MAX_BASKET_RISK_PCT = 0.03
MAX_LEGS = 3
LTF_TF = "M15"
AGAINST_RUN_N = 4
BASKET_EQUITY_STOP_PCT = 0.02
MULTI_LEG_MAX_HOURS = 24

# ── REAPER bailout tuning (fix-reaper-scale) ─────────────────────────────────
# The REAPER closes a losing trade (-0.5R) when the last closed H1 bar shows a
# reversal body. That body was being compared against the M15 ATR — a unit
# mismatch (an H1 body is typically ~2x an M15 ATR) — which made the gate nearly
# unreachable: over W4-W8 this bot logged 2 REAPER_FLIP kills against 54
# HARD_STOP exits (Sep-12 audit), i.e. the bailout effectively never ran.
# The comparison is now against the H1 ATR, at this fraction of it.
REAPER_BODY_ATR_FRACTION = 0.5

# ── Hard loss caps (fix-loss-cap) ────────────────────────────────────────────
# See shared_utils.enforce_loss_caps(). Measured on FLOATING loss, checked once
# per cycle, per symbol and across the whole book.
SYMBOL_LOSS_CAP_PCT    = 0.02
PORTFOLIO_LOSS_CAP_PCT = 0.05
