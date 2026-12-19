# CAB Multi-Pair — week close Dec 14–19 2026 (docs only)

**Status:** documentation / observation only. **Zero edits to any `.py`, config trading constant, or test this pass.**
Scope: `cab_multi_pair/docs/` only. No `cab/` paths.

**Account:** 260714012 | **Source:** `cab_performance_ledger.csv` (CloseTime window)
**Window:** CloseTime ∈ `[2026-12-14, 2026-12-20)`

---

## 1. Policy line expected on restart

```
[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5 | NEWS_BLOCK=on
```

`NEWS_BLOCK` entry-only is live (shipped this cycle): `NEWS_BLOCK_ENABLED=True`, pad 45 min,
operator-maintained `NEWS_BLOCK_WINDOWS_UTC` (empty seed list = never blocks until filled).
Open positions are never flattened — new entries only.

---

## 2. Scoreboard (ledger-authoritative, CloseTime window)

| metric | value |
|---|---|
| closes (Dec 14–19) | **n = 38** |
| net USD | **+$423.04** |
| W / L | **22 W / 16 L** |
| BE True | **20 · +$932.52** |
| BE False | **18 · −$509.48** |
| H1_STRUCT_BREACH | **12** |
| BROKER_TP | **11** |
| BROKER_SL | **9 · −$401.82** |
| OPP_H4_SIGNAL | **6** |
| Pause held | GBPUSDm **0** closes · XAUUSDm **0** closes |
| NEWS_BLOCK | live; fires only if a window + signal coincide |

Half-risk cohort this week:

| symbol | n | approx net | avg risk |
|---|---|---|---|
| USOILm | 7 | +$81.68 | ~$40 |
| USTECm | 5 | +$8.69 | half |
| EURGBPm | 3 | −$18.22 | half |

By symbol (approx):

| symbol | approx net |
|---|---|
| USDJPY | +$233 |
| EURUSD | +$88 |
| USOIL | +$82 |
| ETH | +$76 |
| USTEC | +$9 |
| XAG | −$5 |
| AUDNZD | −$14 |
| EURGBP | −$18 |
| BTC | −$28 |

Daily (close day): 14 +$49 · 15 +$95 · 16 −$94 · 17 +$362 · 18 +$11

Post-gate since 13 Sep (ledger, approximate): n≈**509** · ~**+$1,066**
(quote as approximate if exact row count drifts; do not invent precision).

---

## 3. Pause + half-risk held

- GBPUSDm / XAUUSDm: **0 closes** — pause held all week.
- USOILm / USTECm / EURGBPm: ×0.5 half-risk retained.
- No new full pauses at this close; kill/pause decisions are **end-of-week only**.

---

## 4. Honest framing

- BE_True pays; BE_False + BROKER_SL is the bleed — structure unchanged.
- Green week = management + one strong day (17 Dec, +$362), **not** a new entry edge.
- Pause policy still correct; half-risk names did not dominate $ losses this week.
- **Edge not claimed.** Outlier / non-evidence discipline stands.
- NEWS_BLOCK windows may still be empty until the operator fills them — not yet combat-tested.
- Dual-book one-liner: CAB standalone same window n=12 / **+$1,907.97** / 12W0L (separate book; the dollar race is not the score).

---

## 5. Decision

**Retain W6** trading policy (no new full pauses at this close). News entry block stays live;
operator maintains `NEWS_BLOCK_WINDOWS_UTC`. Kill/pause changes **only at week close**, not
mid-week.

Non-goals: CAB Smart Recovery copy, D1, airbag retune, LTF live gates, expectancy claims.
