# Competition Week 5 Summary — CAB Multi-Pair (Nov 15–21 2026)

**Classification:** Week 5 result = documentation / observation only (the book ran the
frozen W1–W4 policy; no code, pause or risk change was made during the week).
The **W6 universe/risk change** at the bottom is the owner-named decision taken *after*
this result and is implemented in `config.py` + `main.py` this pass.
Ledger: `cab_multi_pair/cab_performance_ledger.csv` (CloseTime 2026-11-15 → < 2026-11-22,
376 rows total since 13 Sep). Statement cross-check: `ReportHistory-260714012.xlsx`
(stamp 2026-11-21 12:36) sums the same 21 closes to −$329.60; the $0.19 gap vs the ledger
is an unexplained export/rounding difference and changes no conclusion.

## Scoreboard

| metric | value |
|---|---|
| n (closes) | **21** |
| Net | **−$329.79** |
| Win rate | **42.9%** (9W / 12L) |
| BE_Hit True | 9 trades, net **+$279.54** |
| BE_Hit False | 12 trades, net **−$609.33** |
| Exits | H1_STRUCT_BREACH 8 · BROKER_SL 6 · BROKER_TP 4 · OPP_H4_SIGNAL 3 |
| BROKER_SL dollars | **−$404.19** (4 rows at −1.00R, 2 at ≈ −0.50R) |
| Post-gate running net (since 13 Sep) | **+$1,183.27** (n=376) |

## Pause + sizing checks

- **GBPUSDm / XAUUSDm: 0 closes — pause held a fifth consecutive week.** No new tickets.
- **USOILm ×0.5 held:** 2 closes, both `BROKER_TP`, vols **0.03**, net **+$3.84**.
  Average entry risk $38.55 vs full-risk peers $84.15 (USTECm) / $86.55 (EURUSDm) —
  sizing consistent with the throttle.
- EURGBPm had **no closes** this week; its case for W6 is cumulative (below).

## By-symbol

| symbol | n | net $ | BE_False n / $ |
|---|---|---|---|
| XAGUSDm | 5 | **+94.60** | 2 / −75.35 |
| ETHUSDm | 1 | +14.07 | 0 / — |
| USOILm | 2 | +3.84 | 0 / — |
| BTCUSDm | 1 | −9.58 | 1 / −9.58 |
| AUDNZDm | 2 | −17.99 | 1 / −44.48 |
| EURUSDm | 5 | −99.53 | 3 / −164.72 |
| USDJPYm | 2 | −132.20 | 2 / −132.20 |
| USTECm | 3 | **−183.00** | **3 / −183.00** |
| EURGBPm | 0 | — | — |

## What the week was

- **A broad red week, not one accident.** Best ticket XAGUSDm `2813995130` +$140.80
  (`H1_STRUCT_BREACH`) offsets 42.7% of the loss; without it the week is **−$470.59**.
  Worst ticket USDJPYm `2776041080` −$89.46 (`BROKER_SL`).
- **The loss is BE_False-shaped, as every week has been.** 12 BE_False closes lost
  −$609.33 while 9 BE_True closes earned +$279.54. The BE/late-management cohort again
  decided the sign; entry accuracy was 42.9%.
- **USTECm was the week's single drag:** 3 closes, 3 BE_False, −$183.00
  (`OPP_H4_SIGNAL` −$69.99, `BROKER_SL` −$86.11, `H1_STRUCT_BREACH` −$26.90).
- **No EDGE read in either direction.** A red week is as uninformative as a green one;
  the five-week competition record is alternating policy noise (below), and the
  standing outlier rule applies to losses as well as wins. **Edge NOT claimed.**

## Competition record — five weeks

| week | closes | net | policy |
|---|---|---|---|
| W1 (17–23 Oct) | 36 | −$358.34 | GBP/XAU paused, USOIL ×0.5 |
| W2 (25 Oct–1 Nov) | 29 | +$434.95 | identical |
| W3 (2–7 Nov) | 25 | +$206.08 | identical |
| W4 (8–14 Nov) | 28 | +$935.18 | identical |
| W5 (15–21 Nov) | 21 | **−$329.79** | identical |
| post-gate (since 13 Sep) | 376 | **+$1,183.27** | — |

## NON-EVIDENCE — what the long run actually is

Post-gate n=376 is positive (+$1,183.27), but it is built on a **BE-management spread**,
not entry accuracy: all-time **194 BE_False closes lose −$6,063.80**, which is **96.2%
of gross losing dollars**. The process earns when the BE/lock machinery catches a move
and bleeds when it does not. That is a mechanism, not a validated edge, and it is why
five weeks of the same policy alternate sign (−358 / +435 / +206 / +935 / −330).

## Dual book line (Nov 15–21)

| Book | n | Net | Note |
|---|---|---|---|
| multi_pair (this) | 21 closes | **−$329.79** | BE_False 12 / −$609.33; USTEC worst at −$183 |
| CAB standalone | 14 closes | **+$1,641.24** | v1.1 10/10 partial→trail; 0 ADX kills; recovery still 0 |

Both books: edge not claimed; books and policies stay separate — nothing copied either way.

## Decision — Competition Week 6 (Nov 22–28): named universe/risk pass

**This is not a pure freeze.** Owner decision, taken after W5, implemented this pass:

- `RISK_MULTIPLIER` becomes **`{"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`** —
  USTECm and EURGBPm join USOILm at half risk.
- `PAUSED_SYMBOLS` stays **`["GBPUSDm", "XAUUSDm"]`** — unchanged.
- Everything else untouched: entry signal, SL distance, BE/LOCK/vol-group thresholds,
  spread gate, RISK_OFF filter, loss caps, MAGIC_NUMBER, order-request shape.

**Why these two, and what it is not:**

| symbol | competition era (17 Oct →) | all-time (376 rows) |
|---|---|---|
| EURGBPm | 15 closes **−$642.32**; 13 BE_False −$668.60 | 34 closes −$572.92; 24 BE_False −$919.44 |
| USTECm | 15 closes −$144.88; 8 BE_False −$336.95 | 35 closes +$20.44; 16 BE_False −$582.46 |

- EURGBPm is the **worst competitor by net and by BE_False dollars**, in three of the
  five weeks (W1 −$240.36, W3 −$132.29, W4 −$254.79). Half risk contains a confirmed
  drag; it does not fix a negative-expectancy pair.
- USTECm is the **W5 worst** (3/3 BE_False) and its all-time positive net (+$20.44) is
  smaller than the BE_False hole it carries (−$582.46). Half risk halves both sides;
  the case is tail containment, not an improvement claim.
- **A half-risk multiplier cannot turn a negative pair positive.** If the drag
  persists at half size, the next named step is a full pause, not another re-size.

**Kill / Week-7 candidate (end of week only):** if **USTECm or EURGBPm still dominate
BE_False** after W6 (individually worse than −$150 BE_False, or still the top-2 BE_False
drag in a red week), the owner takes a **named full-pause decision at week close**.
No mid-week pause, no automatic rule, no algorithmic expansion.

**Constraints reaffirmed:** zero CAB Smart Recovery / grid / opposite-B; no
early-flatten live (V2 verdict stands); no ADX entry gate; no LTF live promotion;
no scaling on a single outlier.

**References:** `docs/next_week_plan_multipair.md`, `docs/session_handoff.md`,
`docs/feature_history.md` (v18.13), and the CAB twin week
`cab/docs/week_Nov15_21_v11_measurement.md`.
