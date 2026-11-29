# Next Week Plan — CAB Multi-Pair

**From:** 21 Nov 2026
**Phase:** **Competition Week 6 — LIVE half-risk expansion** (owner-named universe/risk
pass; **not** a pure freeze. W1–W5 ran the identical frozen policy.)

## Week 5 record (Nov 15–21) — one line

n=21, net **−$329.79**, WR 42.9%, BE True +$279.54 / BE False −$609.33, pause held
(GBP/XAU = 0 closes, 5th week), USOIL ×0.5 held (2 closes +$3.84), USTECm worst
(−$183.00, 3/3 BE_False), EURGBPm 0 closes but standing drag; exits H1_STRUCT 8 /
BROKER_SL 6 / TP 4 / OPP 3. Broad red week (best ticket +$140.80 = 42.7% of the loss;
ex-it −$470.59) → **NON-EVIDENCE in either direction**. Post-gate n=376 **+$1,183.27**.
Full summary: `docs/week_Nov15_21_multipair_summary.md`.

## Live build (Week 6)

| Item | Setting |
|------|---------|
| Paused (no new entries) | **GBPUSDm, XAUUSDm** (unchanged since W1) |
| Half risk ×0.5 | **USOILm, USTECm, EURGBPm** ← USTEC + EURGBP added this week |
| Full risk | EURUSDm, USDJPYm, AUDNZDm, BTCUSDm, ETHUSDm, XAGUSDm |
| Signal / SL / BE / LOCK / vol-group | Unchanged |
| Spread gate / RISK_OFF filter / loss caps / magic | Unchanged |
| LTF flags | Log-only — no live filters |
| Grid / Smart Recovery from CAB | **Not** copied |

Startup proof (one line, derived from config at boot):

```
[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5
```

`[PAUSE] <sym>` = suppressed entry on a paused pair; `[HALF_RISK] <sym>` = multiplier
applied at sizing. Open tickets on paused/half-risk symbols stay fully managed.

## Watch items (live, not paper this week)

- **USTECm:** 3/3 BE_False in W5 (−$183.00); competition era −$144.88 with 8 BE_False
  −$336.95. Half size should shrink both sides — watch whether BE_False dollars fall
  proportionally or the pair keeps taking full-stop shapes at half size.
- **EURGBPm:** worst competition-era competitor (15 closes −$642.32; 13 BE_False
  −$668.60; drags in W1/W3/W4). No close in W5, so W6 is its first half-size test.
- **BE_False cohort overall:** 12 closes −$609.33 in W5; all-time 194 closes −$6,063.80
  = 96.2% of gross losing dollars.

## Scoreboard to track

- Week net $
- BE_Hit True vs False $, and **USTECm / EURGBPm BE_False $ separately**
- BROKER_SL count, $ and R (W5: 6 rows, −$404.19, 4 at −1.00R)
- Zero new GBP/XAU tickets
- USOIL / USTEC / EURGBP size ≈ half of the full-risk peer math on every entry
- Post-gate running net since 13 Sep

## Success

- Pause held; no new GBPUSDm / XAUUSDm tickets
- All three half-risk pairs size at ≈ half and log `[HALF_RISK]`
- No single disaster week; USTEC/EURGBP BE_False dollars shrink with size
- No mid-week policy change

## Kill / Week-7 candidate (end of week only)

- **Pair-level:** if USTECm or EURGBPm still dominates BE_False after W6 (individually
  worse than −$150 BE_False, or still the top-2 BE_False drag in a red week) → the
  owner takes a **named full-pause decision at week close**. No mid-week pause, no
  automatic rule.
- **Book-level:** if the week is red **and** BROKER_SL + H1_STRUCT_BREACH still dominate
  → paper a manage-side path cut **as a named design freeze first** (the 7 Nov
  early-flatten counterfactual already scored the flat-at-−0.5R variant V2 "not live").
- Do **not** add more pauses/×0.5 steps or promote LTF flags without a named decision.

## Non-goals this week (Week 6)

- **No early-flatten live** (V2 verdict stands; research closed 7 Nov —
  `docs/research_early_flatten_counterfactual_2026-11-07.md`)
- No ADX entry gate (offline verdict INCONCLUSIVE)
- Copying CAB Smart Recovery v1.1 / v1.2 design into this repo
- No fluid-ADX live; LTF stays log-only
- No mid-week extra pauses or risk changes
- No scaling, re-sizing or optimising on any single outlier (win or loss)

## Prior weeks under the frozen policy

| week | closes | net |
|---|---|---|
| W1 (17–23 Oct) | 36 | −$358.34 |
| W2 (25 Oct–1 Nov) | 29 | +$434.95 |
| W3 (2–7 Nov) | 25 | +$206.08 |
| W4 (8–14 Nov) | 28 | +$935.18 |
| W5 (15–21 Nov) | 21 | −$329.79 |

Alternating-sign policy noise under an identical configuration — not an edge record.
W6 is the first week in five with a live universe/risk change; treat its result as a
one-week sample of the new configuration, not as evidence for or against either pair.
