# Competition Week 6 Summary — CAB Multi-Pair (Nov 22–28 2026)

**Classification:** documentation / observation only. **No code, config, pause-list or
risk-multiplier change this pass.** Week 6 ran the owner-named W6 policy that was
implemented on 21 Nov: GBPUSDm + XAUUSDm paused, USOILm + USTECm + EURGBPm at ×0.5,
everything else frozen.

**Window / authority:** `cab_multi_pair/cab_performance_ledger.csv`, CloseTime in
`[2026-11-22, 2026-11-29)`. The ledger export ends **2026-11-27 21:06:05**, so there
are no 28 Nov closes in it. Statement cross-check: `ReportHistory-260714012.xlsx`
(stamp **2026.11.28 12:43**) sums the same window to **−$257.40**; the 18 extra
statement position ids in the window are zero-P/L rows that are not ledger
lifecycles. The **$0.38** ledger/statement gap is commission/swap rounding and
changes no conclusion. Ledger numbers are authoritative for this book.

## Scoreboard

| metric | value |
|---|---|
| n (closes) | **38** |
| Net | **−$257.02** |
| Win rate | **52.6%** (20W / 18L) |
| BE_Hit True | 20 trades, net **+$398.77** |
| BE_Hit False | 18 trades, net **−$655.79** |
| Post-gate running net (since 13 Sep) | **+$926.25** (n=414) |

### Exit mix

| exit | n | net $ |
|---|---|---|
| BROKER_SL | 9 | **−483.05** |
| BROKER_TP | 14 | +223.78 |
| H1_STRUCT_BREACH | 8 | +106.74 |
| OPP_H4_SIGNAL | 7 | −104.49 |

BROKER_SL rows: **7 at −1.00R** (EURGBP −$48.59, ETH −$42.67, EURUSD −$87.30,
AUDNZD −$89.70, EURGBP −$48.46, ETH −$41.62, BTC −$38.34) and **2 at ≈−0.50R**
(AUDNZD −$43.91, USDJPY −$42.46). The largest single loss was AUDNZDm
`2856049674` **−$89.70** (`BROKER_SL`, −1.00R).

## By-symbol

| symbol | n | net $ | BE_False n / $ |
|---|---|---|---|
| USTECm | 3 | **+60.49** | **0 / —** |
| XAGUSDm | 4 | +39.05 | 1 / −21.55 |
| EURUSDm | 4 | +20.19 | 1 / −87.30 |
| USOILm | 3 | −8.83 | 1 / −12.90 |
| EURGBPm | 6 | −39.46 | 4 / −121.10 |
| BTCUSDm | 5 | −42.12 | 2 / −70.79 |
| ETHUSDm | 7 | −61.66 | 5 / −108.85 |
| USDJPYm | 4 | −91.07 | 2 / −99.69 |
| AUDNZDm | 2 | **−133.61** | 2 / −133.61 |

Six of nine symbols were negative. Best ticket EURUSDm `2846031396` +$99.00
(`BROKER_TP`) offsets 38.5% of the loss; without it the week is **−$356.02**.
Worst ticket AUDNZDm `2856049674` −$89.70 (`BROKER_SL`). This was a broad red
week, not one accident.

## Policy held

- **GBPUSDm / XAUUSDm: 0 closes — pause held a sixth consecutive week.**
- **USOILm ×0.5:** 3 closes, vols **0.02–0.04**, avg entry risk **$39.23**
  (W5 $38.55), net −$8.83.
- **USTECm ×0.5 (first half-size week):** 3 closes, vols **0.06–0.15**, avg entry
  risk **$38.70** vs **$76.69** pre-W6 (competition era) — mechanically about half.
  Net **+$60.49**, **0 BE_False**. Three closes is a sample of one week, not proof.
- **EURGBPm ×0.5 (first half-size week):** 6 closes, vols **0.15–0.44**, avg entry
  risk **$46.47** vs **$85.46** pre-W6 — mechanically about half. Net **−$39.46**,
  4 BE_False −$121.10. Half risk **contained the per-trade hole; it did not cure
  the pair.**
- No mid-week pause, no re-size, no new half-risk names.

## Honest read

- **Edge not claimed.** The week is BE_False-shaped like every week: 18 BE_False
  closes spent **−$655.79** while 20 BE_True closes earned **+$398.77**. Entry
  accuracy (52.6%) did not decide the sign; the BE/lock cohort did.
- **Half-risk mechanical success ≠ signal edge.** USTECm improved at half size and
  EURGBPm's per-trade risk halved, but three and six closes cannot separate the
  size effect from the signal. The book is still negative on the week.
- **Two soft-red weeks do not justify mid-sample churn.** W5 −$329.79 and W6
  −$257.02 are the same policy under two different weeks; alternating sign across
  W1–W6 remains policy noise, not a trend.
- The standing outlier rule applies to losses as well as wins; no re-tune from one
  week's best or worst ticket.

## Dual book line (same calendar)

| Book | Window | Note |
|---|---|---|
| multi_pair (this) | W6, 38 closes, **−$257.02** | BE_False 18 / −$655.79; USTEC +$60 at half size, EURGBP still negative |
| CAB standalone | same week under v1.1 | oil `USOILm` ADX kill **−$1,128 (−1.69R)** was the tail; `GRID_BE_RECOVERY` 0; **D1 (−0.75R chop gate) live from 29 Nov** |

Books and policies stay separate — **no cross-copy** either way. multi_pair does
**not** get D1, CAB Smart Recovery, CHOP_LOSS or any CAB manage rule.

## Decision — retain Competition W6 policy (through ~Dec 5 / next weekend close)

**No code change.** Owner/architect decision, recorded 29 Nov 2026:

1. **W6 half-risk has only ~one week of evidence.** USTECm improved at half size;
   EURGBPm was contained, not cured. One week is not a verdict.
2. **The GBP/XAU pause still holds** — 0 closes for a sixth week. Nothing argues
   for changing it.
3. **Two soft-red weeks do not justify mid-sample policy churn.** Competition
   discipline is one variable at a time; CAB is separately running D1, so
   multi_pair must not also churn its universe.
4. **Kill/pause is end-of-week only.** If a half-risk name still dominates
   BE_False after this retained week (e.g. worse than **−$150 BE_False**, or the
   top-2 BE_False drag in a red week), it becomes a candidate for a **named full
   pause next cycle** — **not another re-size this week**, and never a mid-week
   change.

**Unchanged:** `PAUSED_SYMBOLS = ["GBPUSDm", "XAUUSDm"]`;
`RISK_MULTIPLIER = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`; entry signal,
SL distance, BE/LOCK manage, spread gate, RISK_OFF filter, loss caps, magic and
order-request shape.

**References:** `docs/next_week_plan_multipair.md`, `docs/session_handoff.md`,
`docs/feature_history.md` (v18.14), and the CAB twin `cab/docs/d1_chop_loss_gate_design_freeze.md`.
