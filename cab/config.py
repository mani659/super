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
MAX_BASKET_RISK_PCT = 0.03
MAX_LEGS = 3
LTF_TF = "M15"
AGAINST_RUN_N = 4
BASKET_EQUITY_STOP_PCT = 0.02
MULTI_LEG_MAX_HOURS = 24

# ── Smart Recovery v1.1 (design freeze docs/smart_recovery_v1_1_design_freeze.md) ──
# BASE risk as a fraction of the 3% basket budget: probe entry, leave headroom so a
# recovery leg can actually cover the hole (freeze §B2; Week 2: ~45% budget starved B).
BASE_RISK_FRAC = 0.25
# Multi-leg time stop is OFF for v1.1: KSA/Exness has no material swap, so the 24h fuse
# was a risk choice, not a cost necessity; Week 2 it killed mid-repair hedges
# (EUR -1881/+1542, AUD B MFE +860 -> -528) (freeze §B5).
# Rollback: set True -> GRID_TIME_STOP resumes on MULTI_LEG_MAX_HOURS age.
MULTI_LEG_TIME_STOP_ENABLED = False
# Basket peak-retrace: flatten all legs if basket floating P/L retraces this fraction
# from the basket's peak floating profit (peak must have been strictly positive)
# (freeze §B4 secondary exit, tag GRID_BASKET_PEAK_RETRACE).
BASKET_PEAK_RETRACE_FRAC = 0.40
# Lone-BASE exit (freeze §B3): close this fraction of volume at the VWAP touch,
# then trail the remainder; arm the same trail on full size if the VWAP is never
# touched but floating MFE reaches 1.0 x the leg's notional risk money.
LONE_BASE_VWAP_PARTIAL_FRAC = 0.50
LONE_BASE_TRAIL_MFE_FRAC = 0.40
LONE_BASE_TRAIL_ARM_R = 1.0

# ── D1 — lone-BASE chop loss gate (design freeze docs/d1_chop_loss_gate_design_freeze.md) ──
# Flatten a lone GRID_BASE (no recovery leg ever opened) when its floating P/L
# reaches -0.75 x the stored entry risk_amount. Caps the chop tail the ADX >= 35
# kill cannot see (oil 22-28 Nov: peak MFE ~0.21R, kill at -1.69R). The risk unit
# is metrics.trade_context[ticket]["risk_amount"] (the same unit used for R); if
# it is missing the gate skips — risk is never inferred from price/ATR.
# Recovery books keep their existing fuses; this gate never runs on them.
CHOP_LOSS_GATE_ENABLED = True
CHOP_LOSS_GATE_R = 0.75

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
