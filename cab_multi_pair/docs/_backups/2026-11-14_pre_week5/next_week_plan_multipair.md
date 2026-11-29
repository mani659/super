# Next Week Plan — CAB Multi-Pair

**From:** 7 Nov 2026 (update; prior version 1 Nov 2026 preserved below)
**Phase:** Competition Week 4 — **FROZEN live form** (identical to Week 1 / Week 2 / Week 3 policy)

## Week 3 record (Nov 2–7) — one line

n=25, net **+$206.08**, pause held (GBP/XAU = 0 closes), USOIL ×0.5 held (3
closes +$229.30), top-1 ticket 72.4% of net → **NON-EVIDENCE week**; early-flatten
counterfactual closed as **V2 — not live** (`docs/research_early_flatten_counterfactual_2026-11-07.md`).
Full summary: `docs/week_Nov2_7_multipair_summary.md`.

## Live (unchanged)

| Item | Setting |
|------|---------|
| Paused (no new entries) | GBPUSDm, XAUUSDm |
| Half risk | USOILm × 0.5 |
| Keep full rules | EUR, BTC, ETH, USTEC, XAG, AUDNZD, USDJPY, EURGBP |
| Signal / BE / LOCK / vol-group | Unchanged |
| LTF flags | Log-only — no live filters |
| Grid / Smart Recovery from CAB | **Not** copied |

Competition Week 2 closed ≈ **+$435** across 29 closes (18W/11L); Week 3 closed
**+$206.08** / 25 closes (14W/11L) — both outlier-influenced (W2: AUDNZDm ≈ +$559;
W3: USOILm 2696076298 +$149.24 = 72.4% of net). Week 1 ≈ −$358 / 36 closes: three
weeks of the same frozen form, alternating signs — policy noise, not edge.
Post-gate running net since 13 Sep is **+$577.88** (n=327, ledger 2026-11-07).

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

## Kill / Week-5 candidate (end of week only)

If the week is red **and** BROKER_SL + H1_STRUCT_BREACH still dominate → paper a
manage-side path cut **as a named design freeze first** (do note: the 7 Nov
early-flatten counterfactual already scored V2 "not live" for the flat-at-−0.5R
variant — any new variant needs fresh evidence + freeze doc). Do **not** add more
pair pauses or promote LTF flags to live filters without a named decision. Do not
treat a single USOIL/AUD-style outlier as proof of edge.

## Non-goals this week (Week 4)

- Code changes / config trading changes / new pauses
- **No early-flatten live** (V2 verdict stands; research closed 7 Nov —
  `docs/research_early_flatten_counterfactual_2026-11-07.md`)
- No ADX entry gate (offline verdict: INCONCLUSIVE, not live)
- Copying CAB Smart Recovery v1.1 (or v1.2-design ideas) into this repo
- No fluid-ADX live; LTF stays log-only
- Optimize/scale on the W3 USOIL outlier (non-evidence)

## Optional future (design-freeze-gated only — NOT this week)

Any manage-side change (flatten timing, BE geometry, SL shape) proceeds only via
a named design-freeze document + owner approval + a fresh supporting study. This
pass documents freeze continuation only.
