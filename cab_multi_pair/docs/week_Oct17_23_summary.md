# Competition Week 1 scoreboard (multi_pair)

**Window:** 17–23 Oct 2026
**Policy:** GBPUSDm and XAUUSDm paused for new entries; USOILm at half risk.
**Result:** 36 closes, approximately **−$358**, 18 wins / 18 losses.

## Scoreboard

| Measure | Week 1 result |
|---|---:|
| n (closes) | 36 |
| Net P&L | ≈ −$358 |
| Wins / losses | 18 / 18 |
| BE_Hit | True: 16 · False: 20 |
| H1_STRUCT_BREACH | 11 exits |
| BROKER_TP | 10 exits |
| BROKER_SL | 8 exits |
| OPP_H4_SIGNAL | 7 exits |

## By-symbol P&L

| Symbol / group | Closes | Net P&L |
|---|---:|---:|
| EURGBPm | — | ≈ −$240 |
| EURUSDm | — | ≈ −$173 |
| USOILm | 6 | ≈ −$72 |
| GBPUSDm | 0 | $0 realized; pause held |
| XAUUSDm | 0 | $0 realized; pause held |
| Other active symbols combined | — | ≈ +$127 residual* |

\*The residual is calculated from the approximate total and reported symbol results; individual P&L figures for the other active symbols were not supplied.

## Readout

- **PAUSED_SYMBOLS held:** there were no GBPUSDm or XAUUSDm closes during the week, and no new tickets were added for either paused pair.
- **`RISK_MULTIPLIER = {"USOILm": 0.5}` limited oil damage:** six half-risk closes netted approximately −$72, containing exposure relative to historical oil tails.
- **The policy worked on universe and sizing:** the paused pairs stayed out and the oil drag remained contained. The underlying edge is still weak: the week was flat on win/loss count, BE_Hit was false on 20 of 36 closes, and EURGBPm/EURUSDm remained the largest reported drags.
- **No mid-week code change.** The Week 1 policy remained frozen through the measurement window.

## Separate CAB note

CAB standalone was approximately **−$1.9k** over the same week under its old same-direction Grid recovery. CAB is now moving to Smart Recovery v1 as a separate experiment and separate book. Its changes are not part of the multi_pair policy.

## Decision

Continue the same policy for Competition Week 2. Keep GBPUSDm and XAUUSDm paused, keep USOILm at half risk, and leave all other live rules unchanged. Review the scoreboard at week close; no mid-week changes.
