# w14-docs-closeout — report

**Task:** w14-docs-closeout. **Mode:** documentation + read-only analysis only. No bot
code, config, switch or process change; no restart; no trading call; the H-ST-2 forward
test was **not** run. **Times: UTC.** Frozen documents edited append-only only
(`PREREG_H-ST-2.md` untouched; `docs/WEEK12_TRADING_PLAN.md` §4 appended).

**Backups:** every file edited was copied to `research/w14_prep/backup2/` **before** editing.

---

## 1. Files changed

| File | Change |
|---|---|
| `docs/WEEK12_TRADING_PLAN.md` | §4 (frozen) — appended **AMENDMENT A2** block. No original text altered. |
| `docs/W12_CUT_RUNBOOK.md` | Appended "Amendment record": A1(d) resolved — R4 procedure **KEPT unchanged**. |
| `docs/WEEK14_TRADING_PLAN.md` | §4 daily checks add terminal64/login, heartbeat age <5 min, start_bot.bat console; new **§4b pre-Sunday-open checklist**; **RESTART_TIME** placeholder. Existing triggers kept. |
| `docs/MASTER_DEVELOPMENT_PLAN.md` | Version **v2.3 → v2.4**; new v2.4 history row; **W13-F8** row in W13 findings; **AMENDMENT A2** paragraph after A1. |
| `docs/roadmap.md` | Header refreshed (Oct 18, Week 14); §12 **R1 CLOSED (A2)** + **R4 A1(d) resolved (A2)**; H-ST-2 row wording → "outcome test (forward)"; §14 **W13-F8** block. |
| `docs/todo_tracker.md` | W13-F3 → **closed as by design**; new W14 **outage/restart discipline** task; **AMENDMENT A2** block; parked **external heartbeat watcher = W15 owner decision**; carried-items note. |
| `docs/session_handoff.md` | Date Oct 18; new **current state** + **outage record (W13-F8)** + **operating rule**; **AMENDMENT A2** block; new next-step 0 (relay runner + RESTART_TIME). |
| `docs/system_changelog.md` | New **October 18, 2026 — W14 docs close-out** entry (docs-only). |
| `docs/CLAUDE_ROLE.md` | Rewritten to **v1.3**: stale "Open Blocking Items" removed; honesty contract, no post-hoc method choice, pre-registration discipline, stopping-rule principle, "no validated edge to date". |
| `research/w14_prep/outage_exposure.md` | **NEW** (PART B computation). |
| `research/w14_prep/w14_docs_report.md` | **NEW** (this file). |
| `research/w14_pack/` | **NEW** folder: `st_probe_summaries.md`, `st_trades_merged.csv`, `PREREG_H-ST-2.md`, `st_minute_in_bar_v2.py`, `r3_amended_status.md`, `host_evidence.md`, `outage_exposure.md`, `WEEK14_TRADING_PLAN.md`, `extract_bot_logs.py`, `config_snapshot.json`, `MANIFEST.md`, `UPLOAD_LIST.md`, `w14_pack.zip`. |
| `research/w14_prep/backup2/` | **NEW** pre-edit copies (8 files). |

## 2. PART A — decisions recorded (idempotent)

**Already present (NOT duplicated):**
- **AMENDMENT A1** — present in W12 §4, W14 §6, MDP, roadmap, todo_tracker, session_handoff, system_changelog → left as-is.
- **H-ST-2 pre-registration** and **H-ST-3 registration** — already in `roadmap.md` §4 and PREREG AMENDMENT 1 → left as-is (H-ST-2 status wording tweaked to "outcome test").
- **W13-F1–F7** — already in MDP §4 → left as-is (added W13-F8 only).

**Added (were not present — grep-verified before adding):**
- **AMENDMENT A2 (owner, 2026-10-17):** (a) Ghost 201 stays FALSE; **R1 CLOSED as unreachable** (shadow collection discontinued); 202 and 201 off; 204 on; **W13-F3 closed as by design**. (b) **A1(d) resolved** — R4 cut procedure in `W12_CUT_RUNBOOK.md` **KEPT unchanged** (capital-preservation cut). (c) no other rule changed.
- Recorded in: W12 §4, W14 plan, MDP (v2.4), roadmap §12, todo_tracker, session_handoff, system_changelog, W12_CUT_RUNBOOK.

**Verified state (read-only; `config/config.json` mtime 2026-10-10 21:57:45 UTC):**
- `st_symbol_allowlist` = **null** (dormant; the key is absent from config).
- **USTECm disabled** (absent from `symbols`).
- Switches **unchanged**: `supertrend_enabled=true`, `cab_enabled=true`, `ghost_grid.201=false`, `202=false`, `204=true`.

## 3. PART B — outage record (W13-F8) and computed numbers

Source: `host_evidence.md`, `fix5_restarts.md`. Full computation: `outage_exposure.md`.

Facts recorded: every terminal stop is a **clean close** (EA removed → exit 0 → shutdown 0);
no Kernel-Power 41, no 1074/6005–6008, no sleep, no Windows Update near any gap, no
terminal64/python app errors, no Task Scheduler or Startup launcher (restart is manual);
several closes/reopens fall inside **Chrome Remote Desktop** sessions of the owner account,
others have no remote session (actor unknown).

**Numbers computed (all UTC):**

| Quantity | Value |
|---|---|
| G1 duration | **33.81 h** (2026-10-09 21:11:52 → 10-11 07:00:38) |
| G2 duration | **13.37 h** (2026-10-11 07:09:05 → 20:31:21) |
| G3 duration | **10.71 h** (10-16 22:27:16 → 10-17 09:10:02) — outside R3 window |
| brief runs inside G1→G2 tail | 0.14 h (2 boots, 07:00:38–07:09:05) |
| R3-window down-while-open, **crypto** | **47.20 h** (G1 33.82 + G2 13.38) |
| R3-window down-while-open, **FX/metals/indices** | **0.00 h** (both outages wholly inside the weekend closure; bound ≤0.8 h if the Friday close were as late as 22:00) |
| positions open at any time during G1 | **10** (all CAB `cab_managed`, all opened 2026-10-09) |
| positions open during G2 | **10** (same set) |
| positions open during G3 | **0** |
| closes during G1 | **0** |
| closes during G2 | **2 — both broker SL** (ETHUSDm 2542347842 @2532.73 = SL; BTCUSDm 2542347443 @83671.48 vs SL 83655.55, +15.93 slippage) |
| closes during G3 | **0** |
| weekend closes in R3 window | **12**, net **−$35.88** (reconciles r3_amended_status.md / W13-F1) |
| last CFD close before weekend / first after | 2026-10-09 20:00:20 / 2026-10-11 21:07:03 |

**R3-window totals (amended definition, through latest close 2026-10-16 20:04:44 UTC):**
CAB n=140, mean +$1.2724, i.i.d. 95% LB **−0.3184** → FAIL; ST n=105, mean −$1.2750,
i.i.d. LB **−2.3441** → FAIL.

**Measurement caveat:** R3 includes unmanaged stretches — the runner was down for
**47.20 h of crypto** market-open time across G1+G2; FX/metals/indices had **0 h**. The
computation does **not** change either verdict (both already FAIL by a wide margin;
stretch confined to crypto). Recorded as a caveat only.

**Runner current state (snapshot 2026-10-18 ~15:37 UTC):** both terminal and runner
**DOWN**; last runner write 2026-10-17 10:11:43 UTC; last `Heartbeat OK` 10:11:19 UTC
(equity 6369.78); v2 shadow stopped 10-17 17:56:20 UTC; terminal reopened 3× after the
runner stop without relaunch. `RESTART_TIME` left as a placeholder for the owner.

**Operating rule recorded:** closing the terminal window stops the bot (IPC loss); the
runner needs an explicit relaunch after every terminal start; disconnect remote desktop —
do not close the terminal or console.

## 4. PART C — plan and trackers

- **WEEK14 plan:** daily checks now include terminal64 visible + logged in to 474167713,
  runner heartbeat age < 5 min, start_bot.bat console open; **§4b pre-Sunday-open checklist**
  (terminal up, positions have SLs, failover EA attached, runner relaunched,
  BUILD_FINGERPRINT/SWITCH_STATE present); **`RESTART_TIME: <OWNER TO FILL, UTC>`**.
  All existing decision triggers kept.
- **MDP:** v2.4 row; W13-F8; A2.
- **roadmap:** W13-F8; H-ST-2 outcome test (Amendment 1) + H-ST-3 REGISTERED confirmed;
  R1 closed.
- **todo_tracker:** W13 close-out (W13-F3 closed by design), W14 tasks (outage
  discipline), parked: external heartbeat watcher = **W15 owner decision**.
- **session_handoff:** state, outage, operating rule, next steps.
- **system_changelog:** docs-only entry (no code change).
- **CLAUDE_ROLE.md v1.3:** stale Open Blocking Items removed; honesty contract; no
  post-hoc method choice (R3 fixed by Amendment A1); pre-registration discipline;
  stopping-rule principle; "the Super bots have no validated edge to date" (facts only).

## 5. PART D — next-week analysis pack (`research/w14_pack/`)

| File | Size (bytes) | SHA-256 | Purpose |
|---|---:|---|---|
| `st_probe_summaries.md` | 15883 | `8583cfa807840f0f1f72becb1d515945a787c8a8396ff39fece8031b5f659341` | Three probe SUMMARY files concatenated with headers. |
| `st_trades_merged.csv` | 204723 | `f5a99470281071390ddc6106f211c68c686b48b86cc2f9d9a32904f704bcf54a` | `st_trades.csv` ⋈ `st_entry_types.csv` on ticket (632/632 matched); keeps etype, repro, minutes_in_bar, trend_age, extension, fin_r. |
| `PREREG_H-ST-2.md` | 7208 | `6df0997b8a294b1ce6531a37234a41a92b957d546219fb3439dda72f8792b157` | Frozen pre-registration + Amendment 1. |
| `st_minute_in_bar_v2.py` | 15610 | `093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97` | Frozen H-ST-2 forward-test script (v2). |
| `r3_amended_status.md` | 3389 | `2e3ffba2319a8cea73e6250e79e691b2eac879ccd98e987fc045d4b44157bdc3` | Amended R3 status. |
| `host_evidence.md` | 13354 | `cef626af3c82158c35c75e252cdbc8d3ffaf4b09d820aa12f90ff9fac8cf0187` | W13-F8 host evidence. |
| `outage_exposure.md` | 6858 | `60475affe7e519439ab54121c7cd3685b1ea09de700f248b330cc3373c21cb62` | Outage exposure computation. |
| `WEEK14_TRADING_PLAN.md` | 7456 | `99efb4e82249307c0fd49dedf6f7fd4dbd8f50a14f65db511e844ff1603e8f4c` | Updated W14 plan. |
| `extract_bot_logs.py` | 36233 | `398d2232df478295b4b2b3121b01dd8c407d91c14c8d9c246bbc06a21ef7191e` | Deployed log extraction script (known W13-F7 drift). |
| `config_snapshot.json` | 13460 | `100ac0853782e98e8d087bce4f93692ce42008f56083094dbf6227862d857ce1` | Config snapshot, accounts **redacted** (no credential strings). |
| `MANIFEST.md` | 2665 | — | File list + hashes + purpose. |
| `UPLOAD_LIST.md` | 1529 | — | Two upload lists (project folder; end-of-W14). |
| `w14_pack.zip` | 103673 | `66ee8d838440d683fcc06d11551df27841164e8b9032072ff1c8b83699e9210a` | Zip of the folder. |

`UPLOAD_LIST.md` List A = the ten doc/script files above; List B = end-of-W14 uploads
(MT5 report Oct 19–23, kpi_ledger.csv, extract output zip, H-ST-2 test output,
cab_watcher IMMEDIATE_EXIT excerpt, runner log spans, outage notes).

## 6. Compliance

- No bot source, `config/config.json`, switch, or process was changed; the runner was not
  restarted; no order was sent; the H-ST-2 forward test was not run.
- Frozen docs touched append-only; `PREREG_H-ST-2.md` untouched.
- No account number / login / password / token was printed or copied; the pack's config
  snapshot has its `accounts` block redacted.
- **No parameter, gate or config proposal is made.**

## 7. Open questions / not completed (no recommendation)

- **`RESTART_TIME`** — owner to fill (UTC) when the runner is next relaunched.
- **Task Scheduler run history** — unavailable (Operational log empty; history disabled).
- **FX weekend boundary** — modelled Fri 21:00 → Sun 21:00 UTC; the report shows last CFD
  close 2026-10-09 20:00:20 and first CFD open 2026-10-11 21:07:03. If the true Friday close
  were as late as 22:00, FX down-while-open would rise to ≤0.8 h.
- **Runner log retention** begins 2026-10-09 16:47:12 UTC; down-hours for 2026-10-05 →
  2026-10-09 16:47 UTC are not measurable (totals are a lower bound).
- **Actor identity** for the terminal closes with no remote session = UNKNOWN.
- **External heartbeat watcher** parked to a **W15 owner decision**.
- Carried, unchanged: pre-W13 patch-set commit (tree/repo agree); R2 IMMEDIATE_EXIT replay
  (still not run); Track B hypothetical P&L; ST pct_over_2h (W13-F5); cab_entry
  config-section question (probe D11).
- `extract_bot_logs.py` copied into the pack is the working tree version (W13-F7 drift),
  not the Oct-11 snapshot version.
