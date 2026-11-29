# CAB Smart Recovery v1.1 - measurement week Nov 2-7 2026

Window: 2026-11-02 10:08 (operator restart, v1.1 `POLICY` first emitted at 2026-11-02 00:09/10:08; run continuous from 10:08 per runner log) -> 2026-11-07 evening. Read-only reconcile: log `cab_watcher_production.log` + `ReportHistory-262924445.xlsx` (authoritative for $; statement stamp 2026.11.07 11:07, total net $2,827.36, statement Positions n=249).

## POLICY confirmation (v1.1 constants actually running)

```
[POLICY] Smart Recovery v1.1 | BASE_RISK_FRAC=0.25 | MULTI_LEG_TIME_STOP_ENABLED=False | BASKET_PEAK_RETRACE_FRAC=0.4 | LONE_BASE half@VWAP 50% + trail (MFE 0.40, arm 1.0R) | fuses: equity 2% + ADX>=35 + cap-fail flatten
```

Corroborated by `[SMART BASE ENTRY]` lines (n=11): all carry `BASE_RISK_FRAC=0.25` (risk ~$65-670 / equity ~$2,650).

## Scoreboard (log, Nov 2 00:00 -> Nov 7 23:59)

| event | n | note |
|---|---|---|
| [SMART BASE ENTRY] | 11 | 3 symbols per session cap; all 0.25 base risk |
| [SMART BASE PARTIAL] / HARVESTED GRID_VWAP_PARTIAL | 9 | half@VWAP fired every partial-capable lifecycle |
| [GRID_TRAIL_EXIT] KILLED | 9 | every partialized cycle reached a trail exit |
| GRID_BE_RECOVERY | 0 | M15 stayed CHOP - no AGAINST B fired (recovery untested) |
| GRID_TIME_STOP | 0 | fuse off by design (v1.1) |
| GRID_KILL_ADX35 | 2 | BTC -$62.12 + ETH -$3.92 (see reconcile) |

## Reconcile: partial + remainder lifecycles (statement-authoritative)

Method: `partial_usd` = runner's own `GRID_VWAP_PARTIAL` HARVESTED $ (its split-time accounting); `stmt_lifecycle` = statement Positions profit for the position ticket (MT5 books partial + remainder out-deals under one position id); `remainder_usd = stmt_lifecycle - partial_usd`. `net` = statement lifecycle (never double-counted).

| ticket | symbol | partial_usd | remainder_usd | lifecycle_net (stmt) | trail_fired | ADX_kill |
|---|---|---|---|---|---|---|
| 2161351393 | USOILm | $79.74 | $254.50 | $334.24 | Y | N |
| 2167487919 | EURUSDm | $84.56 | $94.64 | $179.20 | Y | N |
| 2172540913 | EURUSDm | $75.90 | $53.76 | $129.66 | Y | N |
| 2175136027 | BTCUSDm | $73.23 | $76.24 | $149.47 | Y | N |
| 2175136110 | ETHUSDm | $78.67 | $88.04 | $166.71 | Y | N |
| 2186418457 | BTCUSDm | $73.77 | $56.91 | $130.68 | Y | N |
| 2186418532 | ETHUSDm | $76.75 | $57.22 | $133.97 | Y | N |
| 2186418685 | AUDNZDm | $70.97 | $77.84 | $148.81 | Y | N |
| 2189140953 | ETHUSDm | N/A | N/A (kill) | $-3.92 | N | Y |
| 2190320132 | AUDNZDm | $79.37 | $83.00 | $162.37 | Y | N |
| 2192911165 | BTCUSDm | N/A | N/A (kill) | $-62.12 | N | Y |

**Week totals:** partialized lifecycles found **9**; partial+trail complete **9**; partial-only (no trail line) **0**; sum partial_usd $692.96; sum remainder_usd $842.15; green lifecycles total **$1,535.11**; ADX-kill net **$-66.04**; week closed-P&L total **$1,469.07**.

Cross-check vs statement: window lifecycles sum $1,469.07 on 11 tickets (statement-level whole-account net $2,827.36 includes earlier weeks; the export spans first close 2026-08-10 03:43:05 -> 2026-11-07 00:00:06 with 249 positions, so the total-net change between export stamps is export-window drift, NOT missing bot profit. Quote week P&L per-ticket only, never as a statement-delta.)

Logging nuance (for future reconciles): the runner's final HARVESTED line for a partial+trail cycle reports the REMAINDER-only $ (e.g. USOIL 2161351393 final line $254.50 vs statement lifecycle $334.24) and the partial line the partial-only $. Any last-per-ID dedupe therefore undercounts partial-heavy cycles; the statement Positions profit is the authoritative lifecycle figure.

## Honest read

- **Lone-BASE half@VWAP + trail machinery: validated in this sample.** Every partial (9/9 that closed the half) was followed by a trail exit; `[SMART TRAIL]` emitted once per closed M15 bar with the live floor (`stop = max(BE+costs, peak - 0.40*peak)` observed, e.g. USOIL peak $429.20 -> stop $257.52) and the floor value matched the eventual trigger price direction.
- **Recovery multi-leg: untested this week.** M15 stayed CHOP; no AGAINST B opened, so GRID_BE_RECOVERY = 0 and the multi-leg path has no live evidence yet.
- **Edge not claimed.** Nine green scrapes (~$70-85 each) plus one account-scale lifecycle do not establish edge; the outlier rule from `docs/research_adx_path_edge_2026-11-05.md` stands (top-1 ticket share >> 50% remains 'non-evidence' until a clean multi-week record).
- **Two ADX35 kills behaved as designed** (BTC -$62.12, ETH -$3.92) - small tails vs the legacy kill style (no blowout legs because BASE risk is 0.25 and single-legged).

## Dual-book note

multi_pair (account 260714012) remains on the frozen Week-3 policy: GBPUSDm/XAUUSDm paused, USOILm x0.5, no code change this pass. CAB v1.1 runs as-is; no lower-TF expansion, no fluid-ADX live.
