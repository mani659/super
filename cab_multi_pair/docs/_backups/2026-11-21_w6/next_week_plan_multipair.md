# Next Week Plan — CAB Multi-Pair

**From:** 14 Nov 2026 (update; prior versions 7 Nov / 1 Nov preserved below)
**Phase:** Competition Week 5 — **FROZEN live form** (identical to Week 1 / Week 2 / Week 3 / Week 4 policy)

## Week 4 record (Nov 8–14) — one line

n=28, net **+$935.18**, WR 46.4%, BE True +$1,490.76 / BE False −$555.58, pause
held (GBP/XAU = 0 closes, 4th week), USOIL ×0.5 held (4 closes +$8.30), EURGBPm
drag −$254.79, top-1 ETH +$298.15 ≈ 32% → **milder but still NON-EVIDENCE**;
early-flatten remains **V2 not live**. Post-gate n=355 **+$1,513.06**.
Full summary: `docs/week_Nov8_14_multipair_summary.md`.

## Live (unchanged)

| Item | Setting |
|------|---------|
| Paused (no new entries) | GBPUSDm, XAUUSDm |
| Half risk | USOILm × 0.5 |
| Keep full rules | EUR, BTC, ETH, USTEC, XAG, AUDNZD, USDJPY, EURGBP |
| Signal / BE / LOCK / vol-group | Unchanged |
| LTF flags | Log-only — no live filters |
| Grid / Smart Recovery from CAB | **Not** copied |

Competition record under the identical frozen policy: W1 ≈ −$358 (36 closes),
W2 +$435 (29), W3 +$206.08 (25), W4 **+$935.18** (28) — alternating-sign policy
noise, not edge (WR 46.4% in W4: BE management carried the green). No live deploy
may be inferred from the W4 green alone.

## Watch item (paper-only, NOT auto-live)

EURGBPm 5 closes **−$254.79** in W4 (worst symbol; repeat drag). If the drag
continues in W5, a *named* EURGBP pause or ×0.5 candidate may be taken to the
operator as a design note — **not implemented this week, not algorithmic**, and
only via a named decision (same pattern as the operator-named GBP/XAU pause).

## Scoreboard to track

- Week net $
- BE_Hit True vs False $
- BROKER_SL count and $
- Zero new GBP/XAU tickets
- USOIL size still ~half when entries fire
- Post-gate running net since 13 Sep

## Success

- Pause held; no new GBPUSDm / XAUUSDm tickets
- No single disaster week
- BROKER_SL loss is not materially worse like-for-like

## Kill / Week-6 candidate (end of week only)

If the week is red **and** BROKER_SL + H1_STRUCT_BREACH still dominate → paper a
manage-side path cut **as a named design freeze first** (note: the 7 Nov
early-flatten counterfactual already scored V2 "not live" for the flat-at-−0.5R
variant — any new variant needs fresh evidence + freeze doc). Do **not** add more
pair pauses or promote LTF flags to live filters without a named decision. Do not
treat a single ETH/USOIL-style outlier as proof of edge.

## Non-goals this week (Week 5)

- Code changes / config trading changes / new pauses
- **No early-flatten live** (V2 verdict stands; research closed 7 Nov —
  `docs/research_early_flatten_counterfactual_2026-11-07.md`)
- No ADX entry gate (offline verdict: INCONCLUSIVE, not live)
- Copying CAB Smart Recovery v1.1 (or v1.2-design ideas) into this repo
- No fluid-ADX live; LTF stays log-only
- No EURGBP pause/×0.5 without an operator-named decision (paper-only watch item)
- Optimize/scale on the W4 ETH outlier (non-evidence)

## Optional future (design-freeze-gated only — NOT this week)

Any manage-side change (flatten timing, BE geometry, SL shape) or symbol
pause/×0.5 proceeds only via a named design-freeze document + owner approval + a
fresh supporting study. This pass documents freeze continuation only.
