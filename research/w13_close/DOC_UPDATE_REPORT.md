# W13 Close-Out — Doc Update Report (Oct 17 2026)

**Mode: DOCUMENTATION ONLY.** No `.py`/`.json`/config/switch/process changes;
no restart; no trading calls. Bot-logic files were read-only. All times UTC
(MT5 report and `kpi_ledger.csv` are true UTC; bot-log wall-clock is UTC+3).

Tool: `research/w13_close/partA_checks.py` → `research/w13_close/partA_checks.txt`.
Pre-registration artifact: `research/prereg/st_minute_in_bar.py` +
`research/prereg/PREREG_H-ST-2.md`.

---

## Part A — verification checks (read-only)

### A1. kpi_ledger.csv — Oct 12–16
- 7,103 rows in window (first 2026-10-12 00:00:41, last 2026-10-16 22:26:55).
- **MIN account_equity Oct 12–16 = $6,267.18 @ 2026-10-13 00:58:31.**
- R4 breaker ($6,000): **room $267.18 — NOT triggered.**
- Daily last-row equity: Oct 12 $6,289.69 · Oct 13 $6,395.89 · Oct 14 $6,405.85
  · Oct 15 $6,392.51 · Oct 16 $6,372.54.

### A2. Reconcile W13 closed P&L vs equity change
Closed P&L by bot (Oct 12–16, close-time basis, net = profit+comm+swap):

| Bot | n | net |
|-----|---|-----|
| CAB | 60 | +$126.68 |
| GHOST_204 | 2 | −$2.75 |
| ST | 55 | −$40.19 |
| **TOTAL** | **117** | **+$83.74** |

Boundaries (kpi_ledger): W12-close row 2026-10-09 21:11:19 equity $6,326.92 /
balance $6,325.91 / open +$1.01 → report row 2026-10-16 22:26:55 equity
$6,372.54 / balance $6,373.77 / open −$1.23.
- Δequity **+$45.62**, Δbalance **+$47.86**, Δopen −$2.24.

**Correction (errata):** the "+$38 gap" between +$83.74 and +$45.62 is **NOT
floating P&L alone.** It decomposes as the **Sun Oct 11 weekend crypto closes
(−$35.88, 12 CAB trades)** plus floating P&L (−$2.24). Balance identity holds
exactly: **+83.74 − 35.88 = +47.86 = kpi Δbalance.** (Draft wording "≈ floating
P&L" was incomplete.)

### A3. CAB count reconcile + R3 status (window W12–W14 = Oct 5–23)
- CAB counts: W12 (Oct 5–9) n=68 · W13 (Oct 12–16) n=60 · **W12+W13 n=140**.
  Reconcile: the W12-plan "68" = W12 only; Oct 5–16 = 140. **No discrepancy** —
  they are different windows. ST W12+W13 n=105.
- R3 (≥100 closed trades in W12–W14, 95% lower bound of mean net $/trade > 0):

| Bot | n | mean net/tr | i.i.d. LB (5th pct) | weekly-block LB | Pass? |
|-----|---|-------------|---------------------|-----------------|-------|
| CAB | 140 | +$1.272 | −$0.337 | +$0.643 | No (as i.i.d.); method-sensitive |
| ST | 105 | −$1.275 | −$2.307 | −$2.731 | No |
- **Open flag:** the CAB verdict flips on the bootstrap definition; only two
  weekly blocks exist (low power). The R3 text does not specify the method —
  resolve before the W14 verdict (W13-F2).

### A4. open_items_W13.md summary
- **Failure lines:** `ORDER FAILED` XAUUSDm retcode 10044 (session closed) ×3
  Oct 12 01:01–01:03 + give-up; XAGUSDm retcode 10011 Oct 12 01:05; USOILm
  retcode 10031 (no network) ×3 + 10017 (trade disabled) ×2 Oct 16 15:31–15:33.
  `Close FAILED` #2582925451 USOILm (10031→10017, attempt 1/5) Oct 16.
- **RUNNER_START since Oct 11:** 10:00:38 (documented pre-W13 patch restart),
  10:04:02 and 23:31:21 (both unexplained).
- **Gate counters Oct 12–16:** PASS 61 / BLOCK 431 / FAILOPEN 0 / EXCEPTION 0;
  FIRE_201_VIRTUAL 0; KR_SYNC_NOTICE 0; GHOST_FIRE_SUMMARY 96/111/105/96/84.
- **`ghost_shadow_fills.csv`:** 61 rows total, last row 2026-10-09 20:55:59 →
  **no W13 rows**; 202 shadow writer silent since Oct 9 (W13-F3).
- **R2 IE replay:** no output files → **still NOT run.**
- **Log retention:** all families ≥ 24 h; retention fix (P1) verified effective.

---

## Part B — documents changed (this task)

| File | Change | sha256 (first 12) | bytes |
|------|--------|-------------------|-------|
| docs/MASTER_DEVELOPMENT_PLAN.md | v2.2→**v2.3**; W13 KPI column; W13 paragraph; §4 W13-F1–F7; W13 task board; §7 history row | d608c63fd242 | 100,998 |
| docs/roadmap.md | Last-Updated; W13 weekly row; Gate 2/5 + W13 status; H-ST-2 registry row; §14 W13 | 8b68bd0f0b36 | 39,397 |
| docs/todo_tracker.md | v26→**v27**; W13 close-out; W14 active; switch-log line | 9a0bbedd7db1 | 49,348 |
| docs/session_handoff.md | rewritten for W13 close-out + W14 | 8ce62f7e8a57 | 3,853 |
| docs/WEEK12_TRADING_PLAN.md | R3 window update note (verbatim rule kept) | 048b7e7324d4 | 12,636 |
| docs/WEEK13_TRADING_PLAN.md | Last-Updated; §9 W13 close-out (scorecard + R3 + actuals) | 807612f01913 | 7,413 |
| docs/system_changelog.md | W13 entry: errata (W13-F1/F4) + drift (W13-F7) | 2464b9a566f0 | 18,148 |
| docs/WEEK14_TRADING_PLAN.md | **created** (W14 plan) | be3e29945338 | 4,632 |

Backups of every pre-edit doc are in `research/w13_close/backup/`.

### Deployed-tree drift check (B8)
Against `research/deployed_snapshot_2026-10-11.zip`: **11 of 12 compared sources
MATCH.** The only drift is **`extract_bot_logs.py`** (working sha256
`398d2232df478295b4b2b3121b01dd8c407d91c14c8d9c246bbc06a21ef7191e` vs snapshot
`04a5ab4f…`; mtime Oct 11 18:32 UTC, after the snapshot — the P7 change). No
bot-logic file drifted. No code change made (doc-only task).

Matched: unified_runner.py 067d5ed6…; core/supertrend_bot.py b0519e1d…;
ghost_super/ghost_sniper.py 53b97ad6…; cab_super/cab_watcher.py 24911cb2…;
core/knowledge_register.py d0bf865b…; cab_super/cab_entry.py feeb7a01…;
mt5_gateway.py 138cbb76…; cab_super/cab_ob_shadow.py c94b64df…;
core/shared_intelligence.py 94ec75e9…; ghost_super/ghost_cache.py 678be9de…;
ghost_super/sniper_watcher.py 27a1b44c….

---

## Part C — pre-registration (H-ST-2)

- **C1.** `research/prereg/st_minute_in_bar.py` written. `--selftest` **PASS**:
  reprocessing the MT5 HTML + ENTRY logs reproduces the probe-3 in-sample cells
  (early 5–15 n=65 mean +0.337; late 15–30 n=439 mean −0.135; frozen +0.335 /
  −0.136) with 0 `minute_in_bar` mismatches. The only R mismatches (5 rows) are
  the disabled `USTECm` symbol (probe-3 used engine-SL there); drift ≤2.1e-3 R.
- **C2.** Frozen: `sha256 =
  771709de5500e9a6e9a68a4ca9967e66ddff69a63c61e9b796c96e149112c332`
  (14,050 bytes) — recorded in `research/prereg/PREREG_H-ST-2.md`.
- **C3 (offline test).** Satisfied by `--selftest` (offline recompute from the
  HTML + logs). A full M1+M30 `st_engine.py` replay is **not required** for the
  pre-registered forward test and was not run. Forward test:
  `python research/prereg/st_minute_in_bar.py --cutoff 2026-10-19` (decided end
  of W14). M30 alignment verified OK (`:00/:30` UTC).

---

## Errata / discrepancy register (kept in docs)

1. **W13-F1:** "+$38 gap = floating P&L" → corrected to weekend crypto closes
   (−$35.88) + floating (−$2.24). (system_changelog, MDP W13-F1.)
2. **W13-F4:** "ST losses were DEAD-state exits" → retracted; bleed is broker
   stop-outs. (system_changelog, MDP W13-F4.)
3. **A3 CAB count:** "CAB count differs from the plan's 68" → reconciled
   (68 = W12, 140 = W12+W13; different windows, both correct).
4. **R3 bootstrap method** unspecified in the rule text ⟹ CAB verdict is
   method-sensitive. Flagged OPEN — must be fixed before the W14 verdict.

## Incomplete items (carried to W14)

- ST pct_over_2h extraction (W13-F5).
- 202 shadow-writer silence investigation (W13-F3) — code task.
- R2 IMMEDIATE_EXIT replay — still NOT run.
- Track B hypothetical P&L (run cab_ob_shadow_analysis.py).
- cab_entry config-section question (probe D11 UNRESOLVED).
- Commit the pre-W13 patch set so the tree and repo agree.
- R3 bootstrap method decision (before the W14 verdict).

## Checks

- No credentials written. No history deleted; superseded sentences carry errata.
- House styles kept (weekly plans mirror the prior-week structure).
- Read-only respected: no `.py`/config/switch/process change outside the
  research/ artifacts above.

---

## Update 2026-10-17 (W14 prep, FIX 3) — H-ST-2 script re-frozen (v2)

The Part C C2 hash `771709de5500e9a6e9a68a4ca9967e66ddff69a63c61e9b796c96e149112c332`
(v1) is **SUPERSEDED**. The script was re-frozen as
`research/prereg/st_minute_in_bar_v2.py`,
`sha256 = 093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97` (15,610 bytes),
`--selftest` PASS (in-sample cells unchanged). Changes: offline M30 alignment check
(no MetaTrader5 / no terminal process) and a minimum-sample rule (early n≥60 AND
≥6 ISO weeks). See `research/prereg/PREREG_H-ST-2.md` AMENDMENT 1. Errata item 4
(R3 bootstrap method) is now decided by owner AMENDMENT A1 (i.i.d., seed 20261023);
see `research/w14_prep/r3_amended_status.md`. This report is otherwise a historical
record of the W13 close-out and is left intact.
