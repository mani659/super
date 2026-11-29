# Next Week Plan — CAB Multi-Pair

**From:** 29 Nov 2026
**Phase:** **Competition W6 policy retained — measurement week (to ~Dec 5 / next
weekend close).** No code change. The same paused/half-risk build runs another
week so the half-risk sample gets a second observation before any universe or
size decision.

## Week 6 record (Nov 22–28) — one line

n=38, net **−$257.02**, WR 52.6%, BE True **+$398.77** / BE False **−$655.79**;
exits BROKER_SL 9 (**−$483.05**) / BROKER_TP 14 (+$223.78) / H1_STRUCT 8
(+$106.74) / OPP_H4 7 (−$104.49); pause held (GBP/XAU = 0 closes, **6th week**);
USTEC ×0.5 **+$60.49** (0 BE_False), EURGBP ×0.5 −$39.46 (4 BE_False −$121.10),
USOIL ×0.5 −$8.83. Ledger export ends **27 Nov**; statement cross-check
**−$257.40**. Broad red week: 6 of 9 symbols negative, worst AUDNZDm −$133.61 →
**NON-EVIDENCE**. Post-gate n=414 **+$926.25**.
Full summary: `docs/week_Nov22_28_multipair_summary.md`.

## Live build (retained, unchanged)

| Item | Setting |
|------|---------|
| Paused (no new entries) | **GBPUSDm, XAUUSDm** (unchanged since W1) |
| Half risk ×0.5 | **USOILm, USTECm, EURGBPm** (unchanged since W6) |
| Full risk | EURUSDm, USDJPYm, AUDNZDm, BTCUSDm, ETHUSDm, XAGUSDm |
| Signal / SL / BE / LOCK / vol-group | Unchanged |
| Spread gate / RISK_OFF filter / loss caps / magic | Unchanged |
| LTF flags | Log-only — no live filters |
| CAB Smart Recovery / grid / D1 | **Not** copied |

Startup proof (must be unchanged on restart):

```
[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5
```

`[PAUSE] <sym>` = suppressed entry on a paused pair; `[HALF_RISK] <sym>` =
multiplier applied at sizing. Open tickets on paused/half-risk symbols stay fully
managed.

## Why retain (owner/architect, 29 Nov)

1. **One week of half-risk evidence only.** USTECm improved at half size
   (+$60.49, 0 BE_False) and EURGBPm was contained (−$39.46, 4 BE_False) — one
   week each is not a verdict.
2. **The GBP/XAU pause still holds** — 0 closes for a sixth week.
3. **Two soft-red weeks do not justify mid-sample churn.** W5 −$329.79 and W6
   −$257.02 are the same policy under different weeks. Competition discipline is
   one variable at a time; CAB is separately running D1, so multi_pair does not
   also churn its universe.
4. **Kill/pause is end-of-week only.** If a half-risk name still dominates
   BE_False after this retained week, the next step is a **named full pause**,
   not another re-size.

## Watch items

- **USTECm:** first half-size week +$60.49 with **0 BE_False** (3 closes). Watch
  whether the zero-BE_False shape repeats or the pair reverts to full-stop shapes
  at half size.
- **EURGBPm:** 6 closes, 4 BE_False **−$121.10** at half size; competition era
  21 closes **−$681.78**. Still the standing drag. If it remains the top-2
  BE_False drag or worse than −$150 this week → full-pause candidate at week close.
- **BE_False cohort:** 18 closes **−$655.79** in W6. All-time (n=414): 212
  BE_False closes net **−$6,719.59**; the 194 losing closes among them
  (**−$6,958.31**) are **100%** of all gross losing dollars — no BE_True close
  has ever finished negative (min +$0.22).
- **BROKER_SL:** 9 rows **−$483.05**, 7 at −1.00R, 2 at ≈−0.50R.

## Scoreboard to track

- Week n / net $
- BE_Hit True vs False $, and **USTECm / EURGBPm BE_False $ separately**
- Exit mix: BROKER_SL / BROKER_TP / H1_STRUCT_BREACH / OPP_H4_SIGNAL counts and $
- By-symbol net (all names with closes)
- Zero new GBP/XAU tickets
- Half-risk sizes: volume + avg `EntryRiskMoney` vs full-risk peers (W6: USOIL
  $39.23, USTEC $38.70, EURGBP $46.47)
- Post-gate running net since 13 Sep

## End-of-week kill candidates only

- **Pair-level:** if a half-risk name still dominates BE_False after this retained
  week (individually worse than **−$150 BE_False**, or still the top-2 BE_False
  drag in a red week) → the owner takes a **named full-pause decision at week
  close**. Not another re-size this week; no mid-week pause; no automatic rule.
- **Book-level:** if the week is red **and** BROKER_SL + H1_STRUCT_BREACH still
  dominate → paper a manage-side path cut as a **named design freeze first** (the
  7 Nov early-flatten counterfactual already scored the flat-at-−0.5R variant V2
  "not live").
- Do **not** add new pauses, new half-risk names or LTF live gates mid-week.

## Non-goals this week

- Copying CAB **D1 / CHOP_LOSS** or CAB Smart Recovery v1.1/v1.2 into this repo
- New pauses or half-risk names mid-week
- LTF live gates / fluid-ADX live
- Early-flatten live (V2 verdict stands —
  `docs/research_early_flatten_counterfactual_2026-11-07.md`)
- Global `RISK_PERCENT` change
- Re-tuning, re-sizing or optimising on any single outlier (win or loss)

## Prior weeks

| week | closes | net | policy |
|---|---|---|---|
| W1 (17–23 Oct) | 36 | −$358.34 | GBP/XAU paused, USOIL ×0.5 |
| W2 (25 Oct–1 Nov) | 29 | +$434.95 | identical |
| W3 (2–7 Nov) | 25 | +$206.08 | identical |
| W4 (8–14 Nov) | 28 | +$935.18 | identical |
| W5 (15–21 Nov) | 21 | −$329.79 | identical |
| W6 (22–28 Nov) | 38 | −$257.02 | + USTEC/EURGBP ×0.5 (retained) |

Alternating-sign policy noise under a near-identical configuration — not an edge
record. W6 was the first live universe/risk change in five weeks; the retained
week is its second observation, not a verdict.
