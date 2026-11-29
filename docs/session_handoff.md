---
# Session Handoff — Super Bot V1
**Date:** Oct 18 2026
**Phase:** Week 14 — R3 verdict window (measure only); W13 close-out complete

## Status in one line

W13 (Oct 12–16) measured cleanly on full log retention: close $6,372.54,
closed P&L **+$83.74**. No code/config/switch changes were made in W13 or in
this close-out (documentation only). R3 verdicts land at end of W14.

## Current runner / terminal state (2026-10-18 ~15:37 UTC snapshot)

**Both the MT5 terminal and the runner are DOWN** (no `terminal64`, no
`python`/`pythonw` process). The live runner last wrote
`logs/unified_runner.log` at **2026-10-17 10:11:43 UTC** (last `Heartbeat OK`
2026-10-17 10:11:19 UTC, equity 6369.78); the terminal was reopened three times
after that but the runner was **not** relaunched. The v2 shadow runner also
stopped (2026-10-17 17:56:20 UTC). Account 474167713; the runner must be
relaunched via **start_bot.bat** and the terminal reopened and logged in before
W14 measurement can resume. Record `RESTART_TIME` (UTC) in the WEEK14 plan.

## Outage record (W13-F8, host/terminal)

Three multi-hour runner outages and one trailing close — **all clean manual MT5
terminal closes** (EA removed → `exit code 0` → `shutdown 0`), not crashes/
reboots (no Kernel-Power 41, no 1074/6005–6008, no sleep, no Windows Update near
any gap, no terminal64/python app errors, no Task Scheduler or Startup launcher).
G1 2026-10-09 21:11:52 → 10-11 07:00:38 (33.8 h), G2 10-11 07:09:05 → 20:31:21
(13.4 h), G3 10-16 22:27:16 → 10-17 09:10:02 (10.7 h), G3b 10-17 10:11:43 →
restart. Several closes/reopens fall inside **Chrome Remote Desktop** sessions of
the owner account; others have no remote session (actor unknown). R3-window
unmanaged market-open exposure: crypto 47.2 h, FX/metals/indices 0 h (both
outages wholly inside the weekend closure); R3 verdicts unchanged. Full evidence:
research/w14_prep/host_evidence.md, fix5_restarts.md, outage_exposure.md.

**Operating rule (owner knows):** closing the terminal window stops the bot (IPC
loss); the runner needs an explicit relaunch after every terminal start;
**disconnect remote desktop — do not close the terminal or console.**

## Decisions D1–D6 (unchanged)

- D1: Ghost 202 shadow-only since Oct 3 (switch false). D2: Ghost 201 off
  Oct 11; 204 on. D3: EURGBPm stays enabled (first positive week W13: n=3
  +$1.98) — FLAG ONLY. D4: ST decaying_tolerance_bars = 3 (no change).
  D5: ST sell-side dead branch deferred. D6: no live date implied; value now
  is measurement + logging.
- Rule (unchanged): every switch/config flip logged in todo_tracker the same day.

## W13 actuals (for the record)

Close $6,372.54; closed P&L +$83.74; low $6,267.18 (Oct 13); DD −36.3%.
Bots — CAB: 60 closes, 45.0% WR, +$126.68 (BUY 41.4%/SELL 48.4%; ex-top-3
−$3.62 — carried by 3 trades). ST: 55 closes, 34.5% WR, −$40.19 (BTCUSDm 5th
negative week −$22.97; XAUUSDm negative W11–W13 −$24.06; USOILm +$27.33).
204: 2 fires −$2.75. 202: 0 (off). CB 0. Liquidity gate Oct 12–16: PASS 61 /
BLOCK 431 / FAILOPEN 0 / EXCEPTION 0; FIRE_201_VIRTUAL 0.

Measurement reconciliation (W13-F1 errata): the +$83.74 closed P&L reconciles
to the full equity change +$45.62 (W12 close $6,326.92 → report $6,372.54) as
the **Sun Oct 11 weekend crypto closes (−$35.88)** plus floating P&L (Δ open
−$2.24) — NOT floating P&L alone. Balance identity: 83.74 − 35.88 = +47.86 =
kpi Δbalance.

## W13 close-out findings (full text: MDP §4 W13-F1–F7)

- W13-F1 reconciliation errata (above). W13-F2: R3 through W13 — CAB n=140
  mean +$1.272 (LB −$0.337 i.i.d. / +$0.643 weekly-block); ST n=105 mean
  −$1.275 (LB −$2.307); neither passes, formal verdict ends W14. W13-F3: 202
  shadow writer silent since Oct 9 (ghost_shadow_fills.csv no W13 rows despite
  gate PASSes). W13-F4: ST "DEAD-state" errata — bleed is broker stop-outs.
  W13-F5: ST pct_over_2h unmeasured (carry to W14). W13-F6: CAB concentration.
  W13-F7: deployed-tree drift = only extract_bot_logs.py vs the Oct 11 snapshot.

## Pre-registered hypothesis

H-ST-2 (ST BUY minute-in-bar 5–15 vs 15–30) frozen Oct 17:
research/prereg/PREREG_H-ST-2.md. Script re-frozen as v2 (PREREG AMENDMENT 1):
research/prereg/st_minute_in_bar_v2.py; sha256
093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97 (v1
771709de5500e9a6e9a68a4ca9967e66ddff69a63c61e9b796c96e149112c332 SUPERSEDED).
Forward test starts Oct 19; decided when the sample threshold is met (early n≥60
AND ≥6 ISO weeks; expected about 8 weeks; the end of W14 produces INSUFFICIENT
SAMPLE by design). New H-ST-3 (partial-bar volume gate) registered 2026-10-17
(exploratory, offline; not run).

## Restart checklist outcome (W13 boot)

Pre-W13 patch restart Oct 11 10:00:38 UTC. NOTE: 3 RUNNER_START events since
Oct 11 (10:00:38, 10:04:02, 23:31:21); only the first is the documented patch
restart — the other two are unexplained (open_items_W13 §B). Retention fix
effective (all families ≥ 24 h by Oct 17).

## Open PENDING items

- ST pct_over_2h extraction (W13-F5) — carry to W14.
- 202 shadow-writer silence (W13-F3) — code investigation.
- Phase 4 IE replay → R2 verdict (still NOT run).
- Track B hypothetical P&L (run cab_ob_shadow_analysis.py).
- cab_entry config-section question (probe D11 UNRESOLVED).
- Commit the pre-W13 patch set (test_w12_changes.py + deploy changes) so the
  tree and repo agree.

## Immediate next steps

0. **Relay the runner:** reopen the MT5 terminal (visible window, logged in to
   474167713), confirm the failover EA is attached, then relaunch via
   `start_bot.bat`; record `RESTART_TIME` (UTC) in docs/WEEK14_TRADING_PLAN.md.
   (Both terminal and runner are currently down — see the state section above.)
1. Run W14 per docs/WEEK14_TRADING_PLAN.md (daily checks; no code changes).
2. At end of W14: R3 formal verdict (method FIXED by AMENDMENT A1 — i.i.d., seed
   20261023) + H-ST-2 forward test (v2 script; likely INSUFFICIENT SAMPLE). Per
   AMENDMENT A1 there is NO cut / switch-off on a fail; record FAILED/PASSED only.
3. Close the carried PENDING items; refresh project copies from the deployed
   tree (W12-F5 rule).

## Standing directives (unchanged)

No code changes mid-week without explicit request. One variable at a time.
V1/V2 separation. Every switches/config flip logged in todo_tracker same day.
Project copies refreshed from the deployed tree at each weekly handoff.
---

## AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens)

R3 verdict method = i.i.d. trade-level bootstrap, 10,000 resamples, one-sided 95%
lower bound of mean net $/trade, **seed 20261023** (weekly-block = sensitivity only).
R3 window = all trades **CLOSED** 2026-10-05 00:00–2026-10-23 23:59:59 UTC, weekends
included. R3 fallback **REPLACED**: on a fail, **no symbol cut, no automatic
switch-off** — ST keeps running on all currently enabled pairs; result recorded
FAILED/PASSED per bot only. R4 ($6,000) unchanged; W12_CUT_RUNBOOK R4 procedure not
amended (open owner question). Amended R3 through the latest close: CAB n=140 mean
+$1.2724 (i.i.d. LB −0.3184; weekly-block +0.6431) FAIL; ST n=105 mean −$1.2750
(i.i.d. LB −2.3441) FAIL — research/w14_prep/r3_amended_status.md. H-ST-2 script
re-frozen as v2 (sha256 093658fc…); v1 771709de… superseded.

## AMENDMENT A2 (owner, 2026-10-17)

- **R1 CLOSED as unreachable** — shadow collection discontinued; **Ghost 201
  stays FALSE**; 202 and 201 off; 204 on. **W13-F3 closed as by design** (the
  shadow writer is reachable only when switch `ghost_grid.201` is on).
- **AMENDMENT A1(d) resolved:** the R4 cut procedure in **docs/W12_CUT_RUNBOOK.md
  is KEPT unchanged** (capital-preservation cut); the open owner question is closed.
- **Verified (read-only; config mtime 2026-10-10 21:57:45 UTC):**
  `st_symbol_allowlist = null` (dormant; key absent from config), **USTECm
  disabled** (absent from `symbols`), switches **unchanged**
  (`supertrend_enabled=true`, `cab_enabled=true`, `201=false`, `202=false`,
  `204=true`).
- No other pre-committed rule changed.
