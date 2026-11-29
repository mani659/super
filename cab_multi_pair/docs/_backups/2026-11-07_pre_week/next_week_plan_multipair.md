# Next Week Plan — CAB Multi-Pair

**From:** 1 Nov 2026
**Phase:** Competition Week 3 — **FROZEN live form** (identical to Week 1 / Week 2 policy)

## Live (unchanged)

| Item | Setting |
|------|---------|
| Paused (no new entries) | GBPUSDm, XAUUSDm |
| Half risk | USOILm × 0.5 |
| Keep full rules | EUR, BTC, ETH, USTEC, XAG, AUDNZD, USDJPY, EURGBP |
| Signal / BE / LOCK / vol-group | Unchanged |
| LTF flags | Log-only — no live filters |
| Grid / Smart Recovery from CAB | **Not** copied |

Competition Week 2 closed ≈ **+$435** across 29 closes (18W/11L), but the week is
outlier-influenced: one AUDNZDm BROKER_TP of ≈ +$559 on 28 Oct supplied most of the
green. Same policy as Week 1 (≈ −$358 / 36 closes); two weeks of the same frozen form,
opposite signs. Post-gate running net since 13 Sep is ≈ **+$372** (n=302). Edge remains
weak → Week 3 runs the same frozen policy, no changes.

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

## Kill / Week-4 candidate (end of week only)

If the week is red **and** BROKER_SL + H1_STRUCT_BREACH still dominate → paper a
manage-side path cut (e.g. earlier flatten when MAE ≤ −0.5R and BE not armed within
H1_MIN). Do **not** add more pair pauses or promote LTF flags to live filters without a
named decision. Do not treat a single AUD-style outlier as proof of edge.

## Non-goals this week

- Code changes
- Copying CAB Smart Recovery v1.1
- Re-enabling paused pairs
- LTF live gates
