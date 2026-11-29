# CAB Smart Recovery v1.1 — measurement week Nov 8–14 2026 (week 2)

**Status:** documentation / observation only. **No code, config, pause or risk change
this pass.** Sources: `cab/cab_watcher_production.log` (events) + authoritative
statement `cab/ReportHistory-262924445.xlsx` (stamp **2026-11-14 16:12**).

## POLICY confirmation (still v1.1, unchanged)

Live `[POLICY]` from the 11 Nov 08:09 restart (most recent startup), constants identical
to the Nov 2–7 freeze:

```
[POLICY] Smart Recovery v1.1 | BASE_RISK_FRAC=0.25 | MULTI_LEG_TIME_STOP_ENABLED=False |
BASKET_PEAK_RETRACE_FRAC=0.4 | LONE_BASE half@VWAP 50% + trail (MFE 0.40, arm 1.0R) |
fuses: equity 2% + ADX>=35 + cap-fail flatten
```

Confirmed by entries this week: all three `[SMART BASE ENTRY]` lines carry
`BASE_RISK_FRAC=0.25` (risk $671–674 / equity ≈ $2,700). **ADX ≥ 35 full-basket kill
unchanged and exercised once** (EURUSDm −$188.10 on 12 Nov 15:00).

## Scoreboard (log, Nov 8 00:00 → Nov 14)

| event | n | note |
|---|---|---|
| [SMART BASE ENTRY] (Grid) | 3 | EURUSDm ×2 (10, 12 Nov, ADX 29.9/29.4), AUDNZDm (13 Nov, ADX 10.0, still open) |
| [EXHAUSTION ENTRY] (Inv) | 2 | ETHUSDm 10 Nov (ADX 61.5) + 12 Nov (ADX 66.5) |
| [SMART BASE PARTIAL] / GRID_VWAP_PARTIAL | 1 | EURUSDm 2213608297, half at VWAP, remainder → trail |
| [GRID_TRAIL_EXIT] KILLED | 1 | same ticket, remainder trail exit 36 s after the partial |
| GRID_KILL_ADX35 | 1 | EURUSDm 2223130905 −$188.10 (MAE −$299.20) |
| INV H1_STRUCT_INVALID | 1 | ETHUSDm 2222265149 +$37.77 |
| INV TRAILING_STOP | 1 | ETHUSDm 2208347698 +$604.10 |
| GRID_BE_RECOVERY | **0** | M15 CHOP all week; no AGAINST B → recovery still untested |
| GRID_TIME_STOP | **0** | fuse off by design (v1.1) |

Restart note: the 8 Nov 22:28 restart re-emitted `HARD_STOP` HARVESTED lines for
BTC 2192911165 (−$62.12) and ETH 2189140953 (−$3.92) — those tickets **closed 7 Nov**
(prior week, already booked); excluded here to avoid double counting.

## Reconcile — closed lifecycles (statement-authoritative)

| ticket | book | symbol | exit | stmt lifecycle $ |
|---|---|---|---|---|
| 2213608297 | Grid SR v1.1 | EURUSDm | GRID_VWAP_PARTIAL + GRID_TRAIL_EXIT | **+$120.34** |
| 2208347698 | Inversion | ETHUSDm | TRAILING_STOP | **+$604.10** |
| 2222265149 | Inversion | ETHUSDm | H1_STRUCT_INVALID | **+$37.77** |
| 2223130905 | Grid SR v1.1 | EURUSDm | GRID_KILL_ADX35 | **−$188.10** |

**Week total: 4 closes, net +$574.11** (statement rows in-window sum exactly).
Reconcile note: EURUSDm 2213608297 = partial log line $64.90 + remainder **$55.44**
(from the statement; the trail exit logged `GRID_TRAIL_EXIT KILLED` and `[SMART TRAIL]`
without a second HARVESTED line — same logging nuance as Nov 2–7: the final line is
remainder-only/absent, statement is the lifecycle authority).

**Open at week end (not in closed week net):** AUDNZDm BASE 13 Nov (BEARISH, lot 2.26,
risk $671.12, ADX 10.0) — `[SMART ADDON EVAL]` cycling CHOP states with `legs_open=1`;
no recovery B fired.

## Honest read

- **v1.1 lone-BASE machinery: OK again.** One eligible cycle, partial at VWAP then a
  trail exit on the remainder — 1/1 complete, same shape as the 9/9 of Nov 2–7.
- **The green week is mostly Inversion, not v1.1.** Book split: Grid/SR lifecycles
  **−$67.76** (+$120.34 partial+trail, −$188.10 ADX kill) vs Inversion **+$641.87**
  (+$604.10 + $37.77). This week does not add grid-side edge evidence; n=2 lifecycles.
- **Recovery still n/a.** No mixed book existed (no AGAINST B); CHOP held all week.
  Third consecutive week with `GRID_BE_RECOVERY = 0`.
- **Edge not claimed.** Two opposite-sign weeks (+$1,469.07 / +$574.11) on
  constructionally different activity (week 1: 9 grid lifecycles; week 2: 2 grid +
  2 Inv) — the outlier rule stands; neither week is an edge statement.

## Comparison to week 1 (Nov 2–7)

| | Nov 2–7 | Nov 8–14 |
|---|---|---|
| closes in window | 11 lifecycles | 4 lifecycles |
| net | **+$1,469.07** | **+$574.11** |
| Grid/SR contribution | +$1,535.11 (9 partial→trail) | **−$67.76** (1 partial→trail, 1 kill) |
| ADX kills | 2 (−$66.04) | 1 (−$188.10) |
| BE_RECOVERY / TIME_STOP | 0 / 0 | 0 / 0 |

Week 1 was a high-activity grid week; week 2 was quiet with one expensive kill and the
Inversion book carrying the result. Same freeze, different mix — read as policy noise.

## Dual book line (Nov 8–14)

| Book | n | Net | Note |
|---|---|---|---|
| CAB standalone (this) | 4 closes | **+$574.11** | v1.1 machinery OK; green mostly Inv ETH; recovery untested |
| multi_pair | 28 closes | **+$935.18** | freeze held (GBP/XAU 0); BE true +$1,490.76 / false −$555.58 |

Both books: **edge not claimed; outlier rule stands.** Books remain separate.

## Decision

- **Week Nov 16–22 = third pure v1.1 measurement week, unchanged.** No code, no
  redesign, no v1.2. Same success metrics: PARTIAL/TRAIL banking, kill tails small,
  `GRID_BE_RECOVERY` when an AGAINST B finally appears.
- v1.2 (trail recovery leg, BASE reduce from realized recovery $, ADX kill by book
  shape) remains **P2.11 design-only**, gated on a multi-leg sample + design freeze +
  approval. **ADX ≥ 35 live kill stays unchanged** — no mixed-book exception in code.
