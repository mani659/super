# Competition Week 2 scoreboard (multi_pair)

**Window:** 25 Oct – 1 Nov 2026
**Policy:** frozen Week 1 policy — GBPUSDm and XAUUSDm paused for new entries; USOILm at half risk (×0.5). No other live rule changes; LTF log-only; no CAB Smart Recovery copy.
**Result:** 29 closes, approximately **+$435**, 18 wins / 11 losses.
**Corroboration:** figures below were cross-checked read-only against `cab_performance_ledger.csv` (closes 25 Oct – 1 Nov): net **+$434.95**; small deltas to the owner-reported round figures are rounding only.

## Scoreboard

| Measure | Week 2 result |
|---|---:|
| n (closes) | 29 |
| Net P&L | ≈ +$435 (+$434.95 per ledger) |
| Wins / losses | 18 / 11 |
| BE_Hit | True: 15 · +$708 · False: 14 · −$273 |
| BROKER_TP | 11 exits · ≈ +$601 |
| H1_STRUCT_BREACH | 8 exits · ≈ +$6 |
| BROKER_SL | 5 exits · ≈ −$179 |
| STAGNATION_DECAY | 3 exits · ≈ +$10 |
| OPP_H4_SIGNAL | 2 exits · ≈ −$4 |
| GBPUSDm / XAUUSDm closes | 0 — pause held |
| Post-gate running net (since 13 Sep) | ≈ +$372 (n=302, +$371.80 per ledger) |

## By-symbol P&L

| Symbol | Closes | Net P&L | Note |
|---|---:|---:|---|
| AUDNZDm | — | ≈ +$521 | Dominant winner: one BROKER_TP ≈ +$559 on 28 Oct (0.48 lots) |
| EURUSDm | — | ≈ +$54 | Mild carry |
| XAGUSDm | — | ≈ +$10 | Mild carry |
| USTECm | — | ≈ +$9 | Mild carry |
| USDJPYm | — | ≈ −$3 | Roughly flat |
| EURGBPm | — | ≈ −$15 | Mild drag |
| ETHUSDm | — | ≈ −$37 | Mild drag |
| USOILm | 3 | ≈ −$32 | Half-risk held; volumes 0.02–0.03 |
| BTCUSDm | — | ≈ −$73 | Mild drag |
| GBPUSDm | 0 | $0 realized | Pause held |
| XAUUSDm | 0 | $0 realized | Pause held |

Symbol counts beyond the owner-supplied groups were not summarized per-symbol; ledger reconciliation above covers the totals.

## Readout

- **PAUSED_SYMBOLS held:** zero GBPUSDm/XAUUSDm closes again — two weeks running.
- **Half-risk held:** USOILm took three small closes (volumes 0.02–0.03) for ≈ −$32; the ×0.5 multiplier contained the drag to noise level.
- **BE split persists:** BE_Hit=True net +$708 vs BE_Hit=False net −$273 — management split continues to dominate outcomes, same as Weeks 0–1.
- **BROKER_SL contained:** 5 exits for ≈ −$179, materially better than Week 1 (8 exits).

## Honest note — outlier-influenced week

The green week is driven in large part by **one AUDNZDm BROKER_TP of ≈ +$559 on 28 Oct**. Strip that ticket and the week is roughly −$125. As with the standalone book's history (W33 → W34 reversion), a single large outlier is **not a new edge baseline**; the underlying expectancy of the frozen policy remains weak.

## Dual-book note

The CAB standalone book (separate repository, separate experiment) closed the same window **bot-managed red under Smart Recovery v1** (exits: GRID_TIME_STOP ×3, GRID_KILL_ADX35 ×1, GRID_VWAP_TARGET ×1, H1_STRUCT_INVALID ×1). CAB is moving to Smart Recovery v1.1 on its own tracker. **No CAB rules are copied into multi_pair** — the books stay separate by design.

## Decision

**No code change.** Owner decision: the same frozen policy continues into Competition Week 3 — GBPUSDm/XAUUSDm stay paused, USOILm stays ×0.5, all other rules unchanged. See `docs/next_week_plan_multipair.md`.
