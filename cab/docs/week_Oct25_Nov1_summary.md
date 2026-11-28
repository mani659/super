# CAB Week Summary — Oct 25 → Nov 1 2026 (Week 2, Smart Recovery v1)

**Decision:** → **v1.1 design freeze** (see `docs/smart_recovery_v1_1_design_freeze.md`). Docs-only pass; no code change.

**Timezone basis:** MT5 xlsx = **true UTC**; `cab_watcher_production.log` = wall clock UTC+3 (UTC = wall − 3 h). Analysis source: `ReportHistory-262924445.xlsx` + log (`cab/research/week2_trades.json`, script `cab/research/cab_week2_trade_analysis.py`, read-only). Nothing lost to rotation: log spans 2026-07-26 → 2026-11-01, xlsx covers all Week-2 closes.

## Scoreboard

| Item | Value |
|---|---|
| MT5 week net (all closes 25 Oct–1 Nov) | **+$3,178.53** (n=8, WR 37.5%) |
| Bot-managed closes | **n = 7, net −$1,381.18** |
| …narrower "bot week" (operator packet cut: 26 Oct onward) | n = 5, net **−$473.41** |
| Manual/broker close on a bot position | **AUDNZDm #2130291452 buy 4.46, +$4,559.71** (28 Oct 11:51:28 UTC, close 1.25407) — never touched by the bot (no KILLED/HARVESTED line) |

## Per-trade ledger (xlsx true UTC, joined to log exit tags)

| close (UTC) | ticket | sym | side | lot | net $ | exit | book (log Sub) |
|---|---|---|---|---|---|---|---|
| 10-25 09:05:38 | 2109003799 | BTCUSDm | buy | 0.44 | **−636.45** | `GRID_KILL_ADX35` | GRID_BASE [INFERRED] |
| 10-26 06:01:27 | 2117700635 | ETHUSDm | sell | 10.61 | −0.53 | `H1_STRUCT_INVALID` | INV_EXH_SELL |
| 10-27 07:31:06 | 2109003945 | AUDNZDm | sell | 2.59 | **−271.32** | `GRID_TIME_STOP` | GRID_BASE [INFERRED] |
| 10-27 07:31:07 | 2119756989 | AUDNZDm | buy | 5.27 | **−528.06** | `GRID_TIME_STOP` | GRID_RECOVERY_B (MFE +$860 → peak never locked) |
| 10-27 18:46:04 | 2117136555 | EURUSDm | buy | 2.19 | **−1,881.21** | `GRID_TIME_STOP` | GRID_BASE |
| 10-27 18:46:04 | 2124064548 | EURUSDm | sell | 3.28 | **+1,541.60** | `GRID_TIME_STOP` | GRID_RECOVERY_B (did the right direction; timer killed before BE) |
| 10-28 11:51:28 | 2130291452 | AUDNZDm | buy | 4.46 | **+4,559.71** | **manual** (no bot line) | — |
| 10-30 01:39:18 | 2146939331 | USOILm | buy | 0.37 | +394.79 | `GRID_VWAP_TARGET` | GRID_BASE scrape |

Basket sums: EUR multi-leg **−$339.61** (both `GRID_TIME_STOP`); AUD multi-leg **−$799.38** (BASE `TIME_STOP` + B MFE +860 → −528).

## Per exit type (CAB standalone log classification)

| exit | n | net $ | avg | verdict |
|---|---|---|---|---|
| `GRID_TIME_STOP` | 3 | −867.67 | −289.22 | timer killed winners/repairs mid-flight → v1.1 disables/extends it |
| `GRID_VWAP_TARGET` | 1 | +394.79 | +394.79 | VWAP scrape still works |
| `GRID_BE_RECOVERY` | **0** | — | — | 0 all week (multi-leg never reached BE) |
| `GRID_KILL_ADX35` | 1 | −636.45 | −636.45 | BTC close |
| `H1_STRUCT_INVALID` | 1 | −0.53 | −0.53 | Inv heartbeat close |
| manual | 1 | +4,559.71 | +4,559.71 | the orphan (v1.1 half@VWAP+trail targets exactly this path) |

## Reconciliation
- Bot-managed + manual (all 8) = −1,381.18 + 4,559.71 = **+$3,178.53** = MT5 net to the cent.

## Follow-ups
- Implement v1.1 freeze, then one clean measurement week — no mid-week redesign.
- Dual scoreboard vs `multi_pair` at week close; books stay separate.

(Operator-packet figures "bot ≈ −$474 / MT5 ≈ +$3,179" reconcile exactly with the rows above under the 26-Oct cut; the full-window bot net is −$1,381.18 including the 25 Oct closes of the Oct-23 books.)
