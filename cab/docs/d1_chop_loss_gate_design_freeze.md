# D1 — Lone-BASE chop loss gate (−0.75R)

**Status:** Design freeze 2026-11-28 → implement for week Nov 30–Dec 5
**Parent:** Smart Recovery v1.1 (unchanged scrape / recovery B / ADX≥35 / 2% fuse)
**Pre-D1 rollback ref:** `e72a922` (pre-D1 v1.1 measurement baseline, 28 Nov 2026)

## Evidence
- 33 GRID partial→trail winners (Nov 1–28 sample): MAE at −0.75R would have stopped **0/33**
- 4 ADX kills; oil USOILm −$1,128 (−1.69R) was the dominant tail
- Oil peak MFE ~0.21R → early MFE-BE would not have armed
- Recovery B still 0 live samples; oil never printed AGAINST (CHOP + SKIP_CHOP)

## Rule (frozen)
- **Applies only** when book is lone-BASE (`recovery_legs_opened == 0` / single GRID_BASE leg)
- **Trigger:** floating basket/position P/L ≤ **−0.75 × entry risk_amount**
  (same risk unit used for R in metrics / register_trade_context)
- **Action:** market-close full BASE; exit tag **`GRID_CHOP_LOSS_075R`**
- **Does not apply** once a recovery leg is open (mixed/same-dir recovery uses existing fuses only)
- **Precedence (frozen):** existing ADX ≥ 35 full kill runs first; if both are true the
  `GRID_KILL_ADX35` tag wins and D1 does not run that cycle. Otherwise D1, then the
  existing VWAP partial / trail logic for the green path.
- **Risk source:** `metrics.trade_context[base.ticket]["risk_amount"]` (the stored entry
  risk used for R), cached into smart state on first successful read. If it is missing,
  D1 **skips** that cycle with a throttled log — risk is never inferred from price/ATR.
- **Unchanged:** VWAP partial 50%, trail formula, BASE_RISK_FRAC=0.25, recovery AGAINST
  consecutive-4, equity 2% fuse, retired symbols, continuation disabled

## Non-goals (this patch)
- Early MFE BE/trail arm (D2)
- Non-consecutive M15 AGAINST (D3)
- Mixed-book ADX exception (D4)
- multi_pair / Super

## Success / kill (week Nov 30–Dec 5)
- Success: no lone-BASE close materially worse than ~−0.75R; scrape cohort still green
- Kill patch: clear evidence D1 stops paths that would have scraped (revisit threshold)
  or implementation defects
