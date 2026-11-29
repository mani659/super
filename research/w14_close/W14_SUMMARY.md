# W14 CLOSE — 2026-10-19 00:00 → 2026-10-23 23:59:59 UTC

Read-only analysis. No restart, no config/switch/parameter change, no order sent, no
`mt5.initialize()` without an explicit path. Nothing is proposed or fixed here.

**Timezone basis:** MT5 report = **true UTC**; bot logs and MT5 journals = **wall clock
UTC+3** (UTC = wall − 3 h); `kpi_ledger.csv` = already UTC. Every table below is UTC.

**Refresh note:** first computed and delivered 2026-10-24; **re-verified and refreshed
2026-11-01** (W14 window data is unchanged by the refresh; the only numbers that move with
newer ledger/log data are in §3, §5f and the process snapshot). At refresh time
**`terminal64` was NOT running** → no fresh MT5 re-pull; the uploaded HTML copy (exported
2026-10-24 ~10:14 UTC, last close 2026-10-23 20:57:53) covers W14 completely. Two
`pythonw` processes (started 2026-10-18 21:21 UTC wall = 2026-10-18 18:21:24 UTC —
[np1 shadow daemon, INFERRED]) were running; nothing else.

---

## VERDICT TABLE

| item | result | numbers |
|---|---|---|
| **R3 — CAB** | **FAILED** | n=221, mean **+0.0191** $/tr, i.i.d. 95% LB **−1.0550** (n≥100 met, LB≤0) |
| **R3 — ST** | **FAILED** | n=159, mean **−1.0215** $/tr, i.i.d. 95% LB **−1.8303** |
| **R4 — $6,000 hard stop** | **NOT BREACHED** | min equity since Oct 12 **6083.89** at **2026-10-29 18:35:04 UTC** → **+$83.89** above the stop; min **inside W14** = 6106.91 (2026-10-23 14:29:49 UTC) |
| **H-ST-2 forward test** | **INSUFFICIENT SAMPLE** | early n=3, weeks=1 (threshold early n≥60 AND ≥6 weeks); sha256 verified; re-run 2026-11-01, identical output |
| **Runner uptime (W14)** | **120.00 / 120 h** | 24.00 h every day, zero down, zero IPC failure inside the window |

**Equity was never below $6,000 since 2026-10-12** (ledger minimum to date 6083.89 on
2026-10-29 — after the W14 window). Equity close Friday 2026-10-23 = **$6,183.97**.

---

## 0. PREFLIGHT

**Window:** Oct 17 00:00 → Oct 24 23:59 UTC. Full raw output: `raw/step0_runner_uptime.json`
(+ `raw/step0_terminal_journal.json`). Nothing was lost to rotation inside the window.

**0a. Runner boots** (all rotations; current rotation numbering refresh 2026-11-01):

| # | wall (UTC+3) | UTC | file (today's numbering) |
|---|---|---|---|
| 1 | 2026-10-17 12:10:02 | 2026-10-17 09:10:02 | `unified_runner.log.5` |
| 2 | 2026-10-19 00:22:26 | **2026-10-18 21:22:26** | `unified_runner.log.5` |

(Post-window, informational only: boot #3 at wall 2026-10-25 22:08:47 = **2026-10-25
19:08:47 UTC**, `unified_runner.log.2` — outside the task's Oct 17–24 journal range.)

`BUILD_FINGERPRINT` is identical at both W14 boots (12 file hashes, same 10 symbols) →
no code or config change between boots. `SWITCH_STATE` at every boot:
`st=True cab=True 201=False 202=False 204=True allowlist=None`.

**Heartbeat OK, first/last per UTC day** (cadence 1 min; UTC converts from the wall stamps):

| day (UTC) | first | last |
|---|---|---|
| 10-17 | 09:11:18 | 10:11:19 |
| 10-18 | 21:24:13 | 23:59:16 |
| 10-19 | 00:00:17 | 23:59:00 |
| 10-20 | 00:00:00 | 23:59:44 |
| 10-21 | 00:00:44 | 23:59:44 |
| 10-22 | 00:00:44 | 23:59:20 |
| 10-23 | 00:00:21 | 23:59:03 |
| 10-24 | 00:00:03 | 07:14:15 |

**Alive hours, Oct 19 00:00 → Oct 23 23:59:59** (kpi-ledger minute-row continuity + heartbeat
cross-check, gap > 15 min = down; [INFERRED] basis: ledger cadence ~1 row/min while alive):

| day | alive h | down h | coverage |
|---|---|---|---|
| 10-19 | 24.00 | 0.00 | 100% |
| 10-20 | 24.00 | 0.00 | 100% |
| 10-21 | 24.00 | 0.00 | 100% |
| 10-22 | 24.00 | 0.00 | 100% |
| 10-23 | 24.00 | 0.00 | 100% |
| **W14** | **120.00** | **0.00** | **100.0%** |

**MT5 terminal journal (start/stop, UTC):** stop 10-16 22:27:16 · start 10-17 09:10:09 ·
stop 10-17 10:11:43 · start 10-17 15:56:09 · stop 10-17 17:10:48 · start 10-17 17:49:42 ·
stop 10-17 21:27:10 · **start 10-18 21:21:40** · **stop 10-24 07:14:30** · start 10-24 11:58:12
and 11:58:27. (At refresh 2026-11-01 the terminal is **down**; last journal entries end
2026-10-31 / 2026-11-01 09:46, so a close happened after 10-31 20:07 without a new runner boot
within the task window — informational.)

**IPC send failed:** single-owner lines at 2026-10-16 22:27:16, 2026-10-17 10:11:43,
2026-10-24 07:14:30 UTC (each = the instant a terminal shut down), plus one burst of 10
consecutive on 2026-10-10 00:11 UTC. **Zero inside W14.**

**0b. RESTART_TIME = `2026-10-18 21:22:26` (UTC).**
Evidence only: banner `UNIFIED RUNNER` starting at wall 2026-10-19 00:22:26 in
`unified_runner.log.5`, `SWITCH_STATE`/`BUILD_FINGERPRINT` 13 s later, and the matching MT5
journal terminal start at 2026-10-18 21:21:40 UTC. This ended the Oct 17 10:11:43 → Oct 18
21:22:26 outage (35.22 h, the W14-prep "G3b"). **There was no restart inside Oct 19–23.**

**0c. Log span** (wall clock as printed by the logs; as of the 2026-11-01 refresh the runner,
super trend, watcher and kpi families run through Oct 31; W14 itself is fully retained):

| family | span through | W14 loss |
|---|---|---|
| `unified_runner.log*` | first 2026-10-09 14:27 UTC → 2026-10-31 20:07 wall | none |
| `cab_watcher.log*` | first 2026-10-09 03:29 UTC → 2026-10-31 20:07 wall | none |
| `supertrend_*.log` (11 symbols) | 2026-08-16 → 2026-10-31 20:07 wall | none |
| `cab_ob_shadow.log` | 2026-09-26 → 2026-10-30 23:00 wall | none |
| `kpi_ledger.csv` | 2026-08-15 → 2026-10-31 20:06 wall | none |
| `trade_excursions.csv` | 2026-08-16 → 2026-10-30 wall | none |
| `ghost_shadow_fills.csv` | 2026-10-04 → **2026-10-09 20:55** | stale by design (201 off) |
| `unified_session_log.csv` (root, newer copy) | 2026-10-11 → 2026-10-31 20:07 | none |
| `sniper_brain.log` (root, newer copy) | 2026-10-11 → **2026-10-28 11:26** | stale (was 10-16 at first delivery; W14 fully inside, no loss) |

`extract_bot_logs.py --days 8` re-run 2026-11-01 with system venv →
`research/w14_close/raw/log_extract/summary.md`. **STALE/INCOMPLETE block raised:**
`brain: last data 96.2 h old (>24 h)` (last 2026-10-28 11:26),
`ghost_audit: last data 35.8 h old (>24 h)`, `ghost_conviction: no data`
(`sniper_conviction_log.csv` not found). Everything else cleared: session 490.1 h,
cab 540.5 h, supertrend 1841.9 h, runner 533.7 h. `log_extract.zip` (4.4 KB) produced.

**0d. Switch state in W14:** `201=False, 202=False, 204=True` at every boot;
**0 `SWITCH_CHANGE` lines** in any rotation → constant through the week. [Confirmed again
2026-11-01 from `SWITCH_STATE` at all six boots Oct 11–25: identical.]

---

## 1. W14 TRADE LEDGER

**Window:** closes 2026-10-19 00:00:00 → 2026-10-23 23:59:59 UTC. **Timezone:** report = true
UTC. **Rotation loss:** none — every W14 close is inside retained data.
Report copy used: `ReportHistory-474167713.html`, mtime 2026-10-24 10:14 (exported after the
window closes; last close in file = 2026-10-23 20:57:53). At the 2026-11-01 refresh the
terminal was **down**, so no re-pull was made (a re-pull needs an MT5 import); the existing
export already covers W14 completely.

| bot | n | WR% | net $ | avg $/tr | ex-top-3 $ | BUY n/net | SELL n/net |
|---|---|---|---|---|---|---|---|
| CAB | 77 | 18.2 | **−167.19** | −2.17 | −201.77 | 44 / −118.39 | 33 / −48.80 |
| ST | 54 | 44.4 | **−28.54** | −0.53 | −66.95 | 43 / −49.74 | 11 / +21.20 |
| **ALL** | **131** | **29.0** | **−195.73** | **−1.49** | −243.49 | 87 / −168.13 | 44 / −27.60 |

**Weekend Oct 17–18** (separate): CAB n=4, WR 25.0%, net **−6.72**, avg −1.68, ex-top-3 −7.39
(BUY 3/−13.63, SELL 1/+6.91). ST 0, Ghost-204 0.

**Ghost-204 (`SNIPER_GC`) closes in W14: 0.** **OTHER comments in W14: none** — every close
in the window is ST or CAB. (Report-wide non-CAB/ST comments are limited to close-reason
strings, e.g. `CAB Reversal Close`; none are standalone position comments in W14.)

**CAB by exit type** (type from `cab_watcher.log` `Closed #<ticket> | <TYPE>|…`, cross-checked
against the out-deal comment; `raw/step1b_cab_exit_tags.json`):

| exit type | n | WR% | net $ | avg $/tr |
|---|---|---|---|---|
| OSI | 44 | 22.7 | −112.94 | −2.57 |
| IMMEDIATE_EXIT | 23 | 0.0 | −60.73 | −2.64 |
| REVERSAL (H4 inversion close) | 8 | 25.0 | −8.43 | −1.05 |
| broker SL (server-side) | 2 | 100.0 | +14.91 | +7.46 |
| REAPER / HARVESTER | **0 / 0** | — | — | — |

**ST by exit reason** (from the MT5 out-deal comment, `STv2|<reason>` / `[sl …]`):

| reason | n | WR% | net $ | avg $/tr |
|---|---|---|---|---|
| broker_SL | 33 | 33.3 | −50.37 | −1.53 |
| DEAD (`ER_CHURN_*` 17, `ST_LINE_FLIPP` 3, `SI_…` 1) | 21 | 61.9 | +21.83 | +1.04 |
| **DECAYING_TIMEOUT** | **0** | — | — | — |

**ST by symbol:** XAUUSDm 3/−40.72 · XAGUSDm 6/+18.65 · ETHUSDm 13/+1.27 · GBPUSDm 3/+1.06 ·
USDJPYm 2/−0.39 · EURUSDm 2/−0.50 · EURGBPm 2/−0.75 · AUDNZDm 5/−1.14 · USOILm 13/−2.42 ·
BTCUSDm 5/−3.60.

**Closes while the runner was NOT alive (broker-side / unmanaged):**
Runner alive intervals (UTC): 10-09 04:19:39→21:11:52 · 10-11 07:00:38→07:09:05 ·
10-11 20:31:21→**10-16 22:27:16** · 10-17 09:10:02→10:11:43 · **10-18 21:22:26→10-24 07:14:30**.

- **Inside W14: 0** — the runner was alive for all 120 h, so every W14 close is bot-executed
  (per-trade rows in `raw/step1_ledger.md`, `alive=True` on all 131).
- Inside the Oct 17–18 weekend: **2**, both broker SL — BTCUSDm #2586092731 −7.39
  (10-17 21:38:58), EURGBPm #2586092752 −3.68 (10-18 21:05:53). (The remaining two weekend
  closes fall inside the 10-17 21:22→ boot-up window and were executed by the bot.)
- 5 further closes on 10-09 (00:00–03:03) fall **before log retention** (starts 04:19:39) and
  cannot be classified as runner-up or runner-down; two carry `STv2|DEAD` comments, which
  implies the bot closed them.

**Reconciliation (closed P&L vs equity change; `raw/step1_reconcile.md`, `step1_equity.json`):**

| quantity | value |
|---|---|
| closed P&L, all bots (report) | **−195.73** (n=131) |
| equity change (ledger, first W14 row 6364.28 → last 6183.76) | **−180.52** |
| open-P&L difference (closed − equity change) | **−15.21** |
| equity close Friday Oct 23 (last ledger row) | **6183.97** |

(rotation loss: none; the balance-delta rounding closes the residual — the first delivery's
balance-change cross-check was exact to the cent.)

---

## 2. R3 VERDICT (AMENDMENT A1, method fixed)

**Window:** closes 2026-10-05 00:00:00 → 2026-10-23 23:59:59 UTC, weekends included.
**Method:** i.i.d. trade-level bootstrap, 10,000 resamples, seed 20261023, one-sided 95%
lower bound of mean net $/trade. **Pass rule: n≥100 AND LB>0.** Weekly-block = sensitivity
only. **A1(c): no symbol cut, no automatic switch-off — record FAILED/PASSED only.**
Ghost 202 is closed by rule and excluded. **Rotation loss:** none (no log dependency).

Re-run 2026-11-01 and cross-checked against the standing
`research/w14_prep/r3_amended_status.md`: **delta 0.0000 on every metric** (same report copy,
same last close 2026-10-23 20:57:53, same seed/method).

| bot | n | ISO weeks | mean $/tr | i.i.d. 95% LB | weekly-block LB (sens.) | verdict |
|---|---|---|---|---|---|---|
| **CAB** | 221 | 3 | +0.0191 | **−1.0550** | −1.2091 | **FAILED** |
| **ST** | 159 | 3 | −1.0215 | **−1.8303** | −1.4682 | **FAILED** |

**W14 excluded (W12+W13 only, 2026-10-05 → 2026-10-18 23:59:59)** — marginal effect:

| bot | n | mean $/tr | i.i.d. 95% LB | weekly-block LB | verdict |
|---|---|---|---|---|---|
| CAB | 144 | +1.1903 | −0.3488 | **+0.6431** | FAILED |
| ST | 105 | −1.2750 | −2.3441 | −1.8738 | FAILED |

W14 contributed CAB n=77 at **−2.1713** $/tr (−167.19 total) → mean moved **−1.1713**;
ST n=54 at −0.5285 $/tr (−28.54 total) → mean moved **+0.2535**. CAB's weekly-block bound
crosses from positive (+0.6431 before W14) to negative (−1.2091 with W14); sensitivity column
only, changes no verdict.

---

## 3. R4 / EQUITY

**Window:** 2026-10-12 00:00 → latest ledger row 2026-10-31 20:06 wall = 2026-10-31 17:06 UTC
(refreshed; the first delivery only reached 2026-10-24 07:14 UTC). **Timezone:** ledger
already UTC. **Gaps:** the ledger only ticks while the runner is up; gaps listed below.

**Minimum equity (min-equity basis, not end-of-day): $6,083.89 at 2026-10-29 18:35:04 UTC**
— post-window but within "since Oct 12" → **+$83.89 above the $6,000 stop (1.40%)**.
Minimum *inside W14* = **$6,106.91 at 2026-10-23 14:29:49 UTC** (+$106.91). Equity was
**never below $6,000**. Inside W14 the daily minima fell monotonically 6,284.01 (19th) →
6,187.15 (20th) → 6,130.35 (21st) → 6,126.27 (22nd) → 6,106.91 (23rd), then recovered to
6,183.97 at Friday's close; post-window low 6,083.89 (Oct 29) is the current record.

**Ledger gaps (runner-down windows) in the range, UTC:**

| from | to | hours |
|---|---|---|
| 2026-10-16 22:26:55 | 2026-10-17 09:11:18 | 10.74 |
| 2026-10-17 10:11:19 | 2026-10-18 21:24:13 | 35.22 |
| 2026-10-24 07:14:15 | 2026-10-25 19:10:01 | 35.93 |

(gap #3 is the new one visible thanks to the refreshed ledger; before Oct 12 not shown.
**Zero gaps inside W14** — 1439–1440 rows every day.)

---

## 4. H-ST-2 FORWARD TEST

`sha256(st_minute_in_bar_v2.py) = 093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97`
→ **matches the frozen hash; step executed.** Script, threshold and cutoff untouched.
Command: `python research/prereg/st_minute_in_bar_v2.py --cutoff 2026-10-19` — re-run
2026-11-01 with system Python 3.11.9 (numpy 2.4.4; the venv 1.24.3 interpreter prints
"M30 alignment: UNVERIFIED -- cache unreadable (numpy._core)" for the same `raw.pkl`, same
final verdict — try the system interpreter if you want the OK line). Verbatim in
`raw/step4_hst2_verbatim.txt`:

```
======================================================================
H-ST-2 forward test -- all ST BUY opened on/after 2026-10-19 (UTC)
======================================================================
M30 alignment (offline): OK -- offline cache research\w13_st_probe2\raw.pkl | 3571 M30 bars | second-offsets mod 1800 = [0]
ST BUY closed trades on/after cutoff: n=43
  cell 0-5 : n=0    mean R +nan
  cell 5-15: n=3    mean R -0.2244
  cell 15-30: n=40   mean R -0.1557

INSUFFICIENT SAMPLE: early n=3, weeks=1; no verdict
(threshold: early n>=60 AND sample weeks>=6)
```

n per cell: 0–5 → **0**, 5–15 → **3**, 15–30 → **40** (total 43 = the 43 ST BUY closes in
W14). Weeks so far: **1**. Exit 0, as designed.

---

## 5. STANDING MEASUREMENT ITEMS

**5a. Liquidity gate / ghost / safety** (`cab_watcher.log` rotations, UTC days; full table in
`raw/step5a_tokens.md`; re-run 2026-11-01 — W14 rows identical to first delivery):

| day | PASS | BLOCK | FAILOPEN | EXCEPTION | FIRE_SUMMARY | CACHE_FIRE | FIRE_201_VIRTUAL | KR_SYNC | FILL_NO_SL |
|---|---|---|---|---|---|---|---|---|---|
| 10-19 | 15 | 84 | 0 | 0 | 99 | 0 | 0 | 0 | 0 |
| 10-20 | 10 | 96 | 0 | 0 | 106 | 0 | 0 | 0 | 0 |
| 10-21 | 17 | 98 | 0 | 0 | 115 | 0 | 0 | 0 | 0 |
| 10-22 | 12 | 64 | 0 | 0 | 76 | 0 | 0 | 0 | 0 |
| 10-23 | 11 | 95 | 0 | 0 | 106 | 0 | 0 | 0 | 0 |
| **W14** | **65** | **437** | **0** | **0** | **502** | **0** | **0** | **0** | **0** |

- **204 fires:** the token `GHOST_CACHE_FIRE` appears **0 times** in every rotation for W14
  (last anywhere: 2026-10-16 06:45 wall). 204 activity shows only as gate=PASS +
  `GHOST_TP_DECISION` pairs (65 PASS in W14); `FILL_SECURE magic=204` in `sniper_hunter.log`
  for W14: **0** (last ever 2026-10-16 03:45:48 UTC); `SNIPER_GC` closes in W14: **0**
  (last ever 2026-10-16 03:46:22 UTC, all-time 8). Gate passed 65 times, nothing filled.
- `FIRE_201_VIRTUAL`: **0** everywhere. `KR_SYNC_NOTICE`: **0**. `FILL_NO_SL`: **0**.
- Circuit breaker: armed lines only (`CB ... entries OPEN`, drawdown ≤ −0.28% vs the 10.0%
  limit) → **never tripped**. Dead-thread lines: **0**.

**5b. SuperTrend hold profile** (W14, 54 closes): **pct_over_2h = 14.8% (8/54)**, below the
20% trigger. Hold hours min 0.02 / median 1.15 / max 4.61. By reason: broker_SL n=33, median
0.67 h, 12% over 2 h; DEAD n=21, median 1.59 h, 19% over 2 h.
**DECAYING_TIMEOUT: 0 in W14 and 0 in the whole R3 window** (last anywhere in the report:
2026-10-02 17:36:23; all-time n=352) — the hold-time distribution for that exit is
undefined this week. 2–6 h cohort: **n=8, WR 87.5%, avg +5.45 $/tr, sum +43.61**; net
$/trade CI 95% **[+1.50, +10.68]** for that cohort. Full-W14 ST net $/trade: mean **−0.5285**,
95% CI **[−1.9232, +0.9232]**, one-sided 95% LB −1.7061 (i.i.d., 10,000, seed 20261023).

**5c. Ghost 202 shadow writer** (`ghost_shadow_fills.csv`): 61 data rows, 4 → 7 → 14 → 14 →
11 → 11 per day for 10-04…10-09, **0 rows in W14**. **Last row 2026-10-09 20:55:59 UTC** →
**still silent since Oct 9 (W13-F3 confirmed for a fifth week)**, consistent with switch 201
off (writer is gated on 201). `gate_202=True` on 49 of 61 rows. (`raw/step5c_shadow.md`.)
At the 2026-11-01 refresh the file still has no rows past Oct 9 — mtime unchanged.

**5d. Track B (CAB order-block shadow):** W14 **raw virtual fills 37, unique zones 37**
(unique keys = symbol + direction + ob_candle_time; all-time 244 raw / 200 unique).
`cab_ob_shadow_analysis.py` was re-run for the standing readout (`raw/step5d_track_b.txt`;
it calls `mt5.initialize(path=...)` with the explicit terminal path — read-only
`copy_rates_range`/`symbol_info`; prices are simulated forward to the TP/SL decision):

```
STEP 2 -- SIMULATION COMPLETE
  Fills: 244 | decided: 195 | expired: 26 | pending: 23 | no_data: 0
STEP 3 -- OVERALL
  ALL          n=195 WR= 29.7% avg_R= -0.268 avg_USD@0.01lot=$2.28
ACTIVATION READOUT (magic 999666 stays shadow until ALL hold):
  fills>=30: True (244)
  avg_R>0: False (-0.268 over 195 decided)
```

Hypothetical P&L: **avg_R −0.268 over 195 decided fills; activation NOT met → still
PENDING** (shadow continues, no live).

**5e. IMMEDIATE_EXIT (CAB), W14: n=23** (matches the 23 IE closes in the report).
Avg R at exit **−0.2104** (min −0.26, max −0.20); time held **avg 48.9 min** (8–114);
`sl_dist_pts` avg 1512.2, median 578.0 (218–11548). WR 0.0%, net −60.73.
**Phase 4 IE replay / R2 verdict: NOT RUN.** No artifact exists anywhere in `research/`
(0 matches for phase4 / IE-replay / immediate-exit / r2-verdict names —
`raw/step5e_immediate_exit.json` "artifacts": []), and `docs/WEEK14_TRADING_PLAN.md §8`,
`docs/todo_tracker.md` and `research/w13_st_probe/open_items_W13.md §D` all still record
"NOT RUN". It was not run here.

**5f. Error tail** (`unified_runner.log*`, refresh 2026-11-01; whole-Oct coverage):
**0 CRITICAL lines ever.** ERROR days: 10-11 (4) · 10-16 (5) · 10-18 (3, outside W14) ·
**10-20 (1, the only W14 line:** `Close FAILED #<ticket> | code=10013 | Invalid request |
attempt 1/5`**) ·** 10-26 (1) · 10-28 (2) · 10-30 (1) = 17 total. Top distinct messages
(whole log): `ORDER FAILED | XAUUSDm | retcode=10044` ×6 · `Close FAILED … 10013` ×4 ·
`Close FAILED … 10031 absence of network connection` ×3 · `Close FAILED … 10017 Trade
disabled` ×2 · `ORDER FAILED | XAGUSDm | retcode=10011` ×1 · `SL modify FAILED (CONT_TIGHTEN)
10011 bad stops` ×1. Nothing else abnormal in W14: PASS/BLOCK ratio stable, no breaker event,
no dead thread, no FILL_NO_SL, no KR_SYNC_NOTICE. (The post-W14 10-26…10-30 errors are
informational; no fix is proposed.)

---

## NOT DONE / LIMITS

- **No MT5 re-pull of the report.** At refresh (2026-11-01) `terminal64` was **not running**
  → the uploaded copy (mtime 2026-10-24 10:14, last close 2026-10-23 20:57:53) was used and
  covers W14 completely. Anything closed after 10-24 10:14 is outside this report. At first
  delivery the terminal was up; a re-pull was skipped because an export needs an MT5 import
  and the copy was already complete.
- **Report = closed positions only.** Positions still open at export are not enumerable here;
  their P&L lives only in the ledger's `open_pnl` (reconciliation column).
- **Log retention starts 2026-10-09 04:19:39 UTC.** Runner-up/down for 10-05 → 10-09 cannot be
  reconstructed; the "closed while runner not alive" list is a lower bound over that part.
  Five 10-09 closes are labelled `before_log_retention`.
- **`sniper_brain.log` stale since 2026-10-28 11:26** (was 10-16 at first delivery) and
  `sniper_conviction_log.csv` does not exist → ghost-brain/grid-event counts beyond late Oct
  are not measurable (**STALE flag**); W14 itself is fully inside the retained data.
- **`GHOST_CACHE_FIRE` is never logged by the current build.** The 204 fire count is inferred
  from gate PASS + `GHOST_TP_DECISION` pairs and absence of `FILL_SECURE`; no per-fire outcome
  record for 204 exists in W14.
- **CAB exit type is log-derived** (ticket match `cab_watcher.log` ↔ report close); 67 of 77
  matched a `Closed #` line, the other 10 are 8 `CAB Reversal Close` + 2 broker SL reads from
  the out-deal comments. `REAPER`/`HARVESTER`: 0 events in W14.
- **ST exit reason comes from the out-deal comment** (`STv2|…` / `[sl …]`); 0 unmatched in the
  two windows, and every `broker_SL` close has close_px == SL exactly.
- **R3 bootstrap determinism:** the reported LB is the standing `r3_amended.py` draw. A
  different-but-valid RNG call order shifts the LB by ≲0.01 without changing a verdict; the
  pre-registered seed alone does not pin the draw order.
- **`cab_ob_shadow_analysis.py` is a forward M1 price simulation**, not a deal join — the
  hypothetical P&L is simulated, not realised.
- **The extraction/analysis scripts in `raw/_superseded_draft/` are quarantined** (first-pass
  artifacts with a mis-mapped profit column); their `README.md` explains. Nothing in this
  report uses them.
- **Kpi-ledger aliveness is [INFERRED] from row cadence** (~1/min) and cross-checked against
  `Heartbeat OK` timestamps; they agree everywhere in Oct 17–24.
- **Process snapshot at refresh:** no `terminal64`; two `pythonw` PIDs 13412/13644 started
  2026-10-18 18:21:24 UTC (np1 shadow daemon, INFERRED); the unified-runner last wrote
  2026-10-31 20:07 wall.
- **Phase 4 IE replay / R2 verdict was NOT RUN** (no artifact existed to report against).
- **No fix, parameter, gate, config or restart is proposed anywhere in this document.**
