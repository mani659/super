# Competition Week 4 Summary — CAB Multi-Pair (Nov 8–14 2026)

**Classification:** documentation / observation only. **No code, config, pause-list or
risk-multiplier change this pass.** Ledger: `cab_performance_ledger.csv`
(CloseTime 2026-11-08 → < 2026-11-15; ledger export 2026-11-14).

## Scoreboard

| metric | value |
|---|---|
| n (closes) | **28** |
| Net | **+$935.18** |
| Win rate | 46.4% (13W / 15L) |
| BE_Hit True | 13 trades, net **+$1,490.76** |
| BE_Hit False | 15 trades, net **−$555.58** |
| Exits | H1_STRUCT_BREACH 8 · BROKER_SL 7 · STAGNATION_DECAY 5 · BROKER_TP 5 · OPP_H4_SIGNAL 3 |
| Post-gate running net (since 13 Sep) | **+$1,513.06** (n=355) |

## Pause + sizing checks

- **GBPUSDm / XAUUSDm: 0 closes — pause held a fourth consecutive week.**
- **USOILm ×0.5 held:** 4 closes, vols 0.02–0.04, net **+$8.30** (contained, no drag).

## By-symbol

| symbol | n | net $ |
|---|---|---|
| EURUSDm | 3 | +408.16 |
| ETHUSDm | 4 | +273.32 |
| AUDNZDm | 1 | +115.64 |
| USDJPYm | 4 | +113.34 |
| BTCUSDm | 4 | +111.84 |
| USTECm | 2 | +98.87 |
| XAGUSDm | 1 | +60.50 |
| USOILm | 4 | +8.30 |
| EURGBPm | 5 | **−254.79** |

## Outlier note — still NON-EVIDENCE, milder

Top ticket: ETHUSDm **2722149097 +$298.15 ≈ 31.9%** of the week net. Under the
strict outlier rule (top-1 >> 50% = non-evidence; W2 72%, W3 72% of the net) this
week is **milder but still non-evidence**: the green is spread over 8 positive
symbols, and the BE-True cohort (+$1,490.76) again carries the book while BE-False
stays the bleed (−$555.58). WR is **below 50%** (46.4%) — the positive week comes
from BE/late management, not entry accuracy. Edge remains **not claimed**.

## Competition freeze record (four weeks, identical policy)

| week | closes | net |
|---|---|---|
| W1 (17–23 Oct) | 36 | −$358 |
| W2 (25 Oct–1 Nov) | 29 | +$435 |
| W3 (2–7 Nov) | 25 | +$206 |
| W4 (8–14 Nov) | 28 | **+$935** |
| post-gate total (since 13 Sep) | 355 | **+$1,513** |

Alternating-sign policy noise, not an edge record. No live deploy decision may be
inferred from this week's green alone.

## Early-flatten status

Remains **V2 — not live** (`docs/research_early_flatten_counterfactual_2026-11-07.md`,
delta −$25.66 at −0.5R, threshold-sign unstable). No new study this pass.

## Watch item — EURGBPm drag

EURGBPm 5 closes **−$254.79** this week (worst symbol); confirmed prior drag too.
Week 5 option logged as **paper-only design note**: if the drag continues, a *named*
EURGBP pause or ×0.5 candidate may be considered — NOT auto-live, NOT this week,
and only via a named decision (the W1/W2 pause pattern was operator-named, not
algorithmic).

## Dual book line (Nov 8–14)

| Book | n | Net | Note |
|---|---|---|---|
| multi_pair (this) | 28 closes | **+$935.18** | freeze held; milder non-evidence; BE-True carried |
| CAB standalone | 4 closes | **+$574.11** | v1.1 machinery OK; green mostly Inv ETH |

Both books: edge not claimed; books separate.

## Decision — Week 5 (Nov 15–21)

**Same freeze, nothing changes:** GBPUSDm + XAUUSDm paused, USOILm ×0.5, all other
rules unchanged; no code, no new pauses unless the operator later names one.
Success metrics identical (week net, BE split, BROKER_SL $, zero GBP/XAU, USOIL
sizing, post-gate net). EURGBPm stays on the watch list only.

**References:** `docs/next_week_plan_multipair.md`, `docs/session_handoff.md`,
`docs/feature_history.md`, and the CAB twin week
`Super/docs/week_Nov8_14_v11_measurement.md`.
