# Next Week Plan — CAB Multi-Pair

**From:** 24 Oct 2026
**Phase:** Competition Week 2 — **FROZEN live form** (same as Week 1 policy)

## Live (unchanged)

| Item | Setting |
|---|---|
| Paused (no new entries) | GBPUSDm, XAUUSDm |
| Half risk | USOILm × 0.5 |
| Keep full rules | EUR, BTC, ETH, USTEC, XAG, AUDNZD, USDJPY, EURGBP |
| Signal / BE / LOCK / vol-group | Unchanged |
| LTF flags | Log-only — no live filters |
| Grid / Smart Recovery from CAB | **Not** copied this week |

The competition Week 1 result was approximately −$358 across 36 closes. The pair pause held, and six half-risk USOILm closes lost approximately $72. The edge remains weak, so Week 2 continues the same frozen policy.

## Scoreboard to track

- Week net $
- BE_Hit True vs False P&L
- BROKER_SL count and $
- Zero new GBPUSDm / XAUUSDm tickets
- USOILm size remains approximately half risk when entries fire
- Post-gate running net since 13 Sep

## Success

- No new GBPUSDm / XAUUSDm tickets
- No single disaster week
- BROKER_SL loss is not worse like-for-like than the prior week
- Clean measurement under the frozen policy; no mid-week changes

## Kill / Week 3 candidate — end of week only

If the week is red **and** BROKER_SL plus H1_STRUCT_BREACH still dominate, paper a management-side path cut, such as earlier flattening when MAE is at or below −0.5R and BE has not armed within `H1_MIN_HOURS`.

Do not add more pair pauses or promote LTF fields to live filters without a named decision.

## Non-goals this week

- Code changes
- Copying CAB Smart Recovery
- Re-enabling paused pairs
- LTF live gates
