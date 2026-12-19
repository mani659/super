# CAB Smart Recovery v1.1 + D1 — measurement week Nov 30 – Dec 5 2026

**Status:** documentation / observation only. **No code, config, test, pause or risk change this pass.**
Live Smart Recovery v1.1 unchanged except the already-frozen D1 chop-loss gate
(`CHOP_LOSS=0.75R`), which is the only code change this cycle. Next week = same
engine, unchanged.

**Sources:** statement `cab/ReportHistory-262924445.xlsx` (CAB account 262924445) +
production log `cab/cab_watcher_production.log` (`cab_watcher_production`).
Window closes ~2026-11-30 → 2026-12-05.

---

## 1. POLICY confirmation (unchanged, D1 live)

Startup proof emitted in window (must appear on restart):

```
[POLICY] Smart Recovery v1.1 | BASE_RISK_FRAC=0.25 | MULTI_LEG_TIME_STOP_ENABLED=False | BASKET_PEAK_RETRACE_FRAC=0.4 | LONE_BASE half@VWAP 50% + trail (MFE 0.40, arm 1.0R) | fuses: equity 2% + ADX>=35 + cap-fail flatten | CHOP_LOSS=0.75R
```

D1 scope: lone `GRID_BASE` only (`recovery_legs_opened == 0`, exactly one leg);
floating P/L ≤ −0.75 × stored entry `risk_amount` → market-close with tag
`GRID_CHOP_LOSS_075R`. Recovery books never reach the gate. Missing
`risk_amount` → skip (never inferred). Precedence: ADX ≥ 35 kill first, then D1,
then VWAP partial / trail.

---

## 2. Scoreboard (statement-authoritative)

| metric | value |
|---|---|
| closed lifecycles (Nov 30–Dec 5) | **~18** |
| net USD | **≈ +$1,504** |
| Grid / SR v1.1 | scrape (partial→trail) dominant income path |
| `GRID_KILL_ADX35` | **0 in window** (if log confirms) |
| `GRID_BE_RECOVERY` | **1** (AUDNZD first MIXED, ~flat) |
| `GRID_CHOP_LOSS_075R` (D1) | 3 (EUR, USOIL, ETH) |

- EUR D1 close on 29 Nov included where present in export: **≈ −$640**.
- Commission / swap $0.00 on every row (no-swap account); statement Profit is the
  lifecycle net.

---

## 3. D1 table (lone-BASE chop gate)

| ticket | symbol | R | USD | note |
|---|---|---|---|---|
| `#2315165398` | EURUSDm | — | ≈ −$640 | 10018 delay on EUR; D1 fired on lone BASE |
| `#2332720174` | USOILm | **−0.76R** | **−$521.64** | D1 fired, lone BASE, slow chop |
| `#2337778705` | ETHUSDm | **−0.76R** | **−$523.47** | D1 fired, lone BASE, slow chop |

- All three were lone-BASE books (`recovery_legs_opened == 0`); no recovery book
  reached the gate.
- EUR close carried the 10018 delay; R not stated separately in the export.
- D1 mechanism pass: no lone-BASE close materially worse than ~−0.75R in window;
  scrape cohort untouched (D1 never fires on a recovery book, and the −0.75R stop
  would have closed 0/33 winners in the Nov 1–28 partial→trail sample).

---

## 4. Scrape (USP) — partial + trail still dominant income path

- `GRID_VWAP_PARTIAL` / `GRID_TRAIL_EXIT` remain the dominant income path this
  week; scrape count and net positive.
- D1 did not cut winners (mechanism scoped to lone-BASE chop tail only).

---

## 5. First recovery basket — observe only (n = 1)

- **AUDNZD** ≈ −$731 + ≈ +$737 → ~flat BE+costs (`GRID_BE_RECOVERY`).
- First live `GRID_BE_RECOVERY` sample under v1.1. **Observe only — do not
  generalise from n=1.**

---

## 6. Inv outlier (non-evidence for Grid edge)

- **BTC H1_STRUCT** ≈ +$575 — single Inversion lifecycle, not evidence for a
  Grid edge. Outlier rule stands; edge not claimed.

---

## 7. ADX ≥ 35 kills

- **0 in window** if the log confirms. (Oil tail absent this week.)

---

## 8. Honest read

Green week; D1 mechanism pass (no lone-BASE close materially worse than
~−0.75R; 3 D1 fires at −0.76R); recovery sample +1 (AUDNZD ~flat); edge not
claimed; USP = scrape (partial + trail dominant). Inv outlier BTC +$575 is
non-evidence. Recovery branch still essentially untested (n=1 MIXED).

---

## 9. Decision

**Next week = v1.1 + D1 unchanged.** No recovery-management code changes; no USP
change; no MC-driven live deploy. Recovery continues as observation / case-log
discipline.
