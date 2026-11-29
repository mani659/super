# Competition Week 3 Summary — CAB Multi-Pair (Nov 2–7 2026)

**Classification:** documentation / observation only. **No code, config, pause-list or
risk-multiplier change this pass.** Ledger source: `cab_performance_ledger.csv`
(export stamp 2026-11-07 06:59; closes 2026-11-02 → 2026-11-07 03:00, opens back to
2026-11-01 10:54).

## Scoreboard

| metric | value |
|---|---|
| n (closes) | **25** |
| Net | **+$206.08** |
| Win rate | 56.0% (14W / 11L / 0 flat) |
| BE_Hit True | 13 trades, net **+$597.52** |
| BE_Hit False | 12 trades, net **−$391.44** |
| Exit mix | BROKER_TP 8 · H1_STRUCT_BREACH 7 · BROKER_SL 6 (**−$312.70**) · OPP_H4_SIGNAL 4 |
| Post-gate ledger running net (since 13 Sep) | **+$577.88** (n=327) |

## Pause + sizing checks (policy ledger-verifiable)

- **GBPUSDm / XAUUSDm: 0 closes — pause held a third consecutive week.**
- **USOILm ×0.5 held:** 3 closes, vols 0.01–0.03, sum net **+$229.30** (the week's
  largest contributor); avg entry risk ≈ $54.6/trade — mid-pack vs HIGH-vol peers
  (USTEC $76.6, XAG $53.7, BTC $38.0), consistent with the throttle. No full-scale
  USOIL leg appeared.

## By-symbol (brief)

| symbol | n | net $ |
|---|---|---|
| USOILm | 3 | **+229.30** |
| ETHUSDm | 1 | +78.35 |
| XAGUSDm | 4 | +29.30 |
| EURUSDm | 3 | +17.16 |
| USTECm | 1 | +3.83 |
| BTCUSDm | 6 | +1.85 |
| AUDNZDm | 4 | −2.03 |
| USDJPYm | 1 | −19.39 |
| EURGBPm | 2 | **−132.29** |

## Outlier note (non-evidence week)

Single largest ticket: USOILm **2696076298** (+$149.24, +3.49R, BE-armed) = **72.4%
of the week's net**. Strip it and the remaining 24 closes are roughly −$56 net —
the week is **NON-EVIDENCE** by the standing outlier rule. BE True (+$597.52)
again carries the book while BE False stays the bleed (−$391.44), same pattern as
W1–W2. Edge remains **not claimed**; opposite-sign weeks W1 (−$358) / W2 (+$435) /
W3 (+$206) under the identical frozen policy measure policy noise, not edge.

## Early-flatten counterfactual pointer

`docs/research_early_flatten_counterfactual_2026-11-07.md` (pre-registered
"hope dies → flatten at −0.5R" study): eligible n=20, delta **−$25.66** at −0.5R,
thresholds −0.4R/−0.6R flip sign, 1-of-9 week sign flips (it would have killed the
week-39 rescue) → **V2 verdict: do NOT propose live early-flatten. No live deploy.**
Related: `research/early_flatten_cf.py` (read-only regenerator).

## Decision — Week 4 (Nov 8–14)

**Same freeze, nothing changes:** GBPUSDm + XAUUSDm stay paused, USOILm stays ×0.5,
all other rules unchanged; no code, no new pauses unless the operator later names
one. Success metrics identical (week net, BE split, BROKER_SL $, zero GBP/XAU,
USOIL sizing, post-gate net). Manage-side ideas (incl. any early-flatten variant)
are design-freeze-only with owner approval — never mid-week.

**References:** `docs/next_week_plan_multipair.md`, `docs/session_handoff.md`,
`docs/research_early_flatten_counterfactual_2026-11-07.md`, and the CAB-side twin
week: `Super/docs/week_Nov2_7_v11_measurement.md` (CAB +$1,469.07; books separate).
