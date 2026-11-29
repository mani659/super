# OWNER_CONTEXT — read this first

**Last updated:** 2026-11-07 (Sat), by the project owner (agent session).
**Purpose:** one file a new session reads to get complete context without re-deriving it.
**Append, don't rewrite.** Every decision gets a date, the evidence, and whether it is reversible.

Related documents that stay authoritative for their own scope:

| file | scope |
|---|---|
| `docs/V2_OWNER_DECISION_2026-11-01.md` | V2 detach from V1, ST off, Ghost 204 off, NP-1 rebuild (D1–D5) |
| `research/prereg/PREREG_NP1_SHADOW.md` | frozen NP-1 Phase-0 gate (binding, do not edit) |
| `docs/research_adx_path_edge_2026-11-05.md` | ADX / path / edge study, verdicts + "what would flip this" |
| `cab_multi_pair/docs/research_early_flatten_counterfactual_2026-11-07.md` | early-flatten counterfactual, verdict: do not deploy |
| `docs/week_Nov2_7_v11_measurement.md` | CAB Smart Recovery v1.1 measurement week |
| `research/v2_ownership/V2_CONTEXT.md` | V2 evidence base (3,951 closes) |

---

## 1. Mandate and hard constraints

**Role:** owner of this project. Standing goal: **a bot that trades profitably.**

Constraints the user set, still in force:

1. **Everything must launch from the existing `run_v2_shadow.bat`.** No new entrypoint, no change to
   the workflow the user actually runs. New capability = wired into that bat.
2. **Strategy changes are pre-authorised** — strategies, symbols and legs may be added or deleted.
3. **Do not disturb the other bots.** `cab/start_bot.bat` and `cab_multi_pair/start_bot.bat` and
   their `python/main.py` loopers are separate books on separate accounts. Leave them alone.
   Two `pythonw.exe np1\np1_daily.py` daemons are also pre-existing — do not kill them casually (§6).
4. **Never start a second V2 runner.** Two runners double-manage the same magics. The bat has a
   single-instance guard; a second launch aborts by design.
5. **The bat is the only thing that runs. (added 2026-11-07, binding.)** Nothing may run
   detached, on a schedule, at startup, or as a service. The owner starts the bot by launching
   `run_v2_shadow.bat` and stops it by closing that console; when it is closed, **the bot is
   stopped — fully**. This rules out watchdogs, scheduled tasks, `pythonw` daemons and
   auto-restart supervisors, including any that would look helpful. Reliability work has to
   happen *inside* the bat-started process, not beside it.

Operating rule I hold myself to: **no live risk change without evidence, and no claim of edge on a
sample that cannot support it.** Sample sizes and outlier share are quoted every time.

---

## 2. Verified live state (2026-11-07 13:00 local, UTC+3)

| item | value |
|---|---|
| V2 runner | running — **two pids, one bot**: 17232 (venv `python.exe`, a shim) → 21012 (base interpreter, real worker), console `cmd` 14252. Pids change on every restart; use the checks below, not the numbers. |
| MT5 terminal | `terminal64.exe` pid 8900, `MetaTrader 5 EXNESS - Copy (3)` (survives a runner restart, and should) |
| Account | **474228887**, `Exness-MT5Trial15` |
| Balance / equity | $3,467.77 / $3,464.02 |
| Book | CAB only. 9 symbols. BTCUSDm removed. SuperTrend off, Ghost 201/202/204 off |
| Per-trade risk, measured | FX ≈ 0.22% (~$7.5, cap-bound, not the 0.5% requested); XAG 3.5%; USOIL 1.2%; ETH pinned at its 0.10 `volume_min` |
| Aggregate open risk | **$185.91 = 5.37% of equity** across 6 legs (audit 2026-11-07) |
| Open positions | 6, all magic 999555, all with an SL (one is BTCUSDm — an open leg from before D6) |
| Errors since boot | 0 |

**Cold-start verification (run these, don't trust the table):**

```bash
tasklist | grep -iE "python\.exe|terminal64"          # runner + terminal alive
grep -E "V2 CONNECTED|Runner Heartbeat" logs/v2_unified_runner.log | tail -3
tail -2 logs/v2_session_log.csv                        # equity heartbeat advancing
python -c "import json;c=json.load(open('config/v2_config.json',encoding='utf-8'));print(c['global_settings']['cab_max_lot_demo_cap'],[s for s,v in c['symbols'].items() if 'cab_entry' in v])"
```

Remember: file is UTF-8 — always pass `encoding='utf-8'` to `open()`, plain open fails on cp1252.

---

## 3. Decision log

### 2026-11-07 — D6: BTCUSDm removed from the CAB book

`config/v2_config.json` → `symbols.BTCUSDm.cab_entry` replaced with `_cab_disabled_note`.
The runner builds a `CABBot` only where `cab_entry` exists, so BTC now gets no CAB leg at all.

Evidence (all from `v2_exit_ledger.csv`, n=225): BTC **−$79.12 over 21 trades** across every leg
(CAB −$59.61 on 5, 1 win; ST −$19.51 on 16), and it carried the largest single-trade risk in the
book. It lost in every role it was given.

Reversible: restore the `cab_entry` block from `config/v2_config.json.bak_20261107_prior`.
Open BTC positions are still managed — removal blocks new entries only.

### 2026-11-07 — D7: risk sizing un-pinned (cap 0.01 → 0.05, cab_risk_percent 1.0 → 0.5)

**This is the most important change of the week and the reasoning must not be lost.**

At `cab_max_lot_demo_cap = 0.01` the cap was the binding constraint on **every single trade**, so
`cab_risk_percent` and `SYMBOL_RISK_MULTIPLIERS` were inert. Measured consequence in the ledger:
per-trade risk ran **$0.28 → $127.55, a 456× spread** (median $2.56), with FX risking a fraction
of a percent of a ~$3.5k account. **Position size, not signal quality, was deciding the P&L** —
which also means no past per-symbol or per-direction read was ever risk-normalised. (This first
read "$0.98 → $127.55, 130×"; the full-sample `EntryRiskMoney` measurement, n=225, is above.)

Now: cap 0.05. Be precise about what that bought, because the 2026-11-07 audit measured it:

- **FX** sizes ~5× bigger than before, but the **cap still binds** at roughly **0.22% (~$7.5)** —
  not the 0.5% `cab_risk_percent` asks for. `v2/core/utils.py` applies `min(lot, cap)` and then
  `max(volume_min, lot)`, so 0.05 is the real ceiling on FX.
- **ETHUSDm** has `volume_min = 0.10`, *twice* the cap — the cap can never bind there.
- **XAG / USOIL / XAU** are min-lot bound (0.01) and **stop distance**, not the cap, sets the risk:
  a live XAG position at 0.01 lots carried **$121.55 = 3.5% of equity**.

So D7 is "FX about 5× bigger", not "everything at 0.5%". Read W17 against that —
`docs/W17_PREFLIGHT_AUDIT.md` §1–2 has the measurement.

Do **not** lower the cap below ~0.03 without re-reading the inline note in the config — anything
≤0.01 makes `cab_risk_percent` inert again and the P&L unmeasurable.

Reversible: cap back to 0.01, `cab_risk_percent` back to 1.0. Backup: `config/v2_config.json.bak_20261107_prior`.

### 2026-11-07 — D8: `run_v2_shadow.bat` pins the venv interpreter

Found: `call venv\Scripts\activate` was **not** winning the PATH race — the runner was executing
under system Python (`...\Programs\Python\Python311\python.exe`). Harmless only because that
interpreter happens to have the deps; otherwise it is exactly the "window closes instantly with no
readable error" failure class. The bat now resolves `%V2_PY%` = `%~dp0venv\Scripts\python.exe`
with a `python` fallback, and invokes `"%V2_PY%" v2_unified_runner.py`.

### 2026-11-07 — D9 (diagnosis, no code change): why V2 was dead

The runner did not stop for a strategy reason. At `2026-11-07 11:09:55` the log shows

```
[MT5Gateway] WARNING | account_info() → None | (-10001, 'IPC send failed')
```

**The MT5 terminal died underneath the runner.** The bat itself was never broken — it was verified
launching and connecting twice today.

Correction (checked 2026-11-07 while re-reviewing): the runner **does** have reconnect logic — the
60 s heartbeat calls `gateway.reconnect_if_needed()` and forces a reconnect when `is_healthy` flips
(`v2_unified_runner.py` Phase D). So "it has no reconnect" is wrong and was written from the log
rather than the code. What is true: the log ends on the IPC warning with **no** reconnect attempt
logged, which means the process stopped before the next heartbeat tick — consistent with the console
being closed, not with a reconnect that failed. Whatever ended it, the outcome that matters stands:
**nothing restarts a stopped runner, and by owner rule nothing may (§1.5).**

### 2026-11-07 — D10: NP-1 snapshot moved inside the runner; detached daemons removed

Owner asked me to review the process and make it **bat-dependent only**, because the intended
workflow is: launch the bat, trade the week, close the console at the end of the week, everything
stops. Audited accordingly. Findings:

- **No scheduled tasks** (nothing matching v2/np1/mt5) and **no Startup-folder entries** — checked.
- **The NP-1 shadow was the one and only autonomous process.** It ran as
  `pythonw np1/np1_daily.py` launched detached on 2026-11-01, was *not* started by
  `run_v2_shadow.bat` at all, and survived closing the console — it kept writing a NAV row every
  day while the bot was "stopped". That is not a bot, it is a second thing running.
- Two of them were alive (pid 9192 + one duplicate), pid-locked so only one wrote.

Change:

- `np1/np1_daily.py` gained `--if-due`: with `--once`, run only if today's UTC row is missing.
  Bare `--once` keeps its old force-run test semantics.
- `v2_unified_runner.py` calls it from the existing 300 s block (`_np1_daily_tick()`), in a daemon
  thread with a single-flight guard, `--once --if-due`, timeout 1500 s. Every outcome logs
  `NP1_HOOK`. A measurement hook can never take down the trading loop.
- Both `pythonw` daemons killed. `pythonw.exe` now has no processes.

**Why this does not weaken the study:** the daemon never had a 03:01 schedule. It checked
`already_ran_today()` and ran at the first check after midnight — 03:01 rows are just what "first
check after midnight" looked like on an always-on process. Moving the trigger into the runner keeps
"at most one row per UTC day, at the first opportunity", so a day missed because the console was
closed is simply caught at the next boot. **No strategy, universe, cost model or rebalance rule
changed** — only who calls the snapshot.

Consequence the owner must accept: if the console stays closed across a UTC day, that day has no
row, and the study needs >=20 valid *trading* days out of 20 possible. Closing Friday evening and
reopening before Monday's close is fine (weekend rows were never counted). Closing on a weekday and
not reopening until late the next day costs a day.

### 2026-11-07 — D11: console readability, and two live bat parse bugs killed

The window was unreadable. Two real defects, not cosmetic ones:

1. **One non-ASCII byte in a `.bat` comment desynchronises cmd.** Adding a single em-dash to a
   comment under `chcp 65001` made cmd lose its place in the file and **execute comment text as
   commands** — `'CONSOLE' is not recognized`, `'buffer' is not recognized`, a full `color` help
   dump. The bat never reached the runner, which is why a launch produced a console and no bot.
   **Rule: `run_v2_shadow.bat` stays pure ASCII.** The audit now asserts it (0 non-ASCII bytes).
2. **Pre-existing:** `echo [i] ... normally (errorlevel 0).` inside a parenthesised block. The
   unescaped `)` closed the block early and cmd printed `. was unexpected at this time.` — **every
   time the bot was stopped**, i.e. exactly when the owner closes the window. Verified fixed on
   both branches (errorlevel 0 and 1).

Appearance changes, all in the launcher and all reversible: `color 0F` (bright white; it was dim
`7` grey on black), `title`, a 118x32 window, Consolas 18 px via `HKCU\Console` for both the
friendly title and the path-derived key Windows actually reads, and a **console-only** formatter
clipping lines at 116 chars so 500-char boot lines stop wrapping into a wall. **The file log is
untouched** — clipping lives on the console formatter, never on the record, because handlers share
the record and a filter there would truncate the log file too.

Not verified: the rendered appearance. A native console window cannot be screenshotted from here.

### 2026-11-01 — D1–D5 (see `docs/V2_OWNER_DECISION_2026-11-01.md`)

V2 owns `config/v2_config.json` (detached from V1) · SuperTrend entries off · Ghost 204 off ·
CAB keeps running unchanged · NP-1 shadow accounting rebuilt and re-pre-registered.

**Standing refusal:** do not flip `risk_guard.mode` to `enforce`. It would veto the profitable XAG
trades and it is a policy change dressed as a safety fix. `log` mode is deliberate.

**Standing refusal:** do not unblock CAB hours 00–11 UTC. The gate is evidence-backed (F5, n=341
cross-system: London/Asian bars negative). The 15:00 / 19:00 / 23:00 windows are the profitable ones.

**Standing refusal:** do not cut CAB BUY to keep SELL. SELL +$291 vs BUY −$22.90 is n=18 vs n=14 —
far too thin to act on, and it would halve a 11-trade/week book.

---

## 4. Why CAB only, and how thin the edge really is

`v2_exit_ledger.csv`, n=225, all-time net **+$119.25**, win 40%, PF 1.29.

| engine | n | net | read |
|---|---|---|---|
| **CAB H4_INVERSION** | 32 | **+$268.39** | 22 TP / 8 SL / 2 BE, 69% TP hit, +$8.39 expectancy, max 2 consecutive losses |
| SuperTrend | 174 | **−$127.07** | 32.8% win. Decisive. Stays off. |
| Ghost CACHE | 19 | −$22.07 | Stays off. |

Weeks: W42 +56.55 · W43 −10.02 · W44 +44.72 · W45 +28.00.

**Be honest about CAB:** XAG made **+$168.60 of the +$268** on 3 trades — two wins are 62% of all
profit — while the same symbol is the worst performer across four other CAB variants. So the edge is
thinner than the total suggests and the outlier rule from the ADX study still applies. 32 trades is
not an established edge; it is a promising one.

Frequency: ~11 trades/week is **correct**, not a throttle bug — CAB fires only on 15:00/19:00/23:00
UTC H4 bars because of the session gate.

---

## 5. Open studies — status as of 2026-11-07

### S1. NP-1 Phase-0 shadow (pre-registered) — **RUNNING, day 7 of 28, gate 2026-11-29**

This is the study started last week and it has been running unattended every night since. It must be
reported in every weekly review; it is a live clock, not a background artifact.

| item | value |
|---|---|
| frozen | 2026-11-01 13:05 UTC, `research/prereg/PREREG_NP1_SHADOW.md` (+ `.sha256`) |
| window | 2026-11-02 → 2026-11-27 (4 ISO weeks), evaluated **once**, 2026-11-29 |
| what it is | portfolio shadow, not a bot: 10-instrument D1 20/60/120 sign blend, inverse-vol, 10% vol target, weekly Friday rebalance, spread + swap charged, equity pinned at $3,600 |
| trigger | **changed 2026-11-07 (D10)** — was a detached daemon, now a hook inside the runner loop |
| orders | none — shadow only |

Progress from `logs/np1_shadow.csv` (7 rows, all `valid=1`):

- NAV **$3,596.17 → $3,548.10** = **−$48.07, −1.34%** of sizing equity
- realized **−$27.74** (essentially all friction: day-1 spread $3.83 + the Nov 6 rebalance)
- unrealized **−$23.12** at the last mark
- 1 rebalance so far (Fri 2026-11-06, 6 legs)
- max drawdown from peak 2.32%

**Gate A (2026-11-29) stops the track iff either:** 4-week NAV change ≤ 0 **and** its bootstrap LB
≤ 0; **or** spread+swap paid exceeds gross direction P&L. **The series is currently tracking a
reject** (−1.34%, and realized equals friction). Gate A can reject, never confirm.

Watch items:
- Validity needs a valid row on ≥20 trading days. Since **D10** the row is written by the runner
  hook at its first 300 s tick of the day, so it needs the console open at some point that UTC day.
  A day with the console closed has no row and is lost — the hook catches up only within the same
  day. Check with `grep NP1_HOOK logs/v2_unified_runner.log | tail -3` (and the rotated `.1` file).
- Row 1 used the **V1 login 474167713** (before the terminal moved); `valid=1` because it is the same
  server. Recorded, harmless, not to be repeated.
- Two `np1_daily.py` daemons exist. A pid lock (`logs/np1_daemon.pid`) prevents double-writing — one
  row per day observed — so the duplicate is redundant, not corrupting. Do not "clean up" it blindly.
- Do **not** change universe, lookbacks, vol target, caps, rebalance weekday or the cost model to
  improve the result: that resets the clock to the next Monday and voids the comparison.

### S2. CAB Smart Recovery v1.1 — measurement week done, one path untested

`docs/week_Nov2_7_v11_measurement.md`. Validated: lone-BASE half@VWAP + trail fired 9/9 on
partial-capable lifecycles. **Untested: the recovery multi-leg path** — M15 stayed CHOP, so
`GRID_BE_RECOVERY = 0` and there is no live evidence for it. Two ADX35 kills behaved as designed
(BTC −$62.12, ETH −$3.92). No edge claimed.

### S3. Completed studies — verdicts stand, do not re-litigate without new data

- **ADX / path / edge (2026-11-05):** multi_pair ADX bins are non-monotone, a 25–40 trough — rule #1
  (fixed before reading) bars adding an ADX live filter. No lower-TF expansion. Outlier dependence
  HIGH: top-3 tickets = 108% of multi_pair net.
  **Still open — the explicit non-test:** there is **no bar-replay harness**, so no H1/M15 inversion
  parity claim exists anywhere. That question needs the harness built before it can be asked.
- **Early-flatten counterfactual (2026-11-07):** delta −$25.66 at −0.5R, sign flips across
  thresholds → **do not propose live early-flatten**. The reason is structural: the ledger's
  `BROKER_SL` rows already close at exactly −0.50R, so the flatten level *is* the existing stop.

---

## 6. Operational traps (learned the expensive way)

1. **`taskkill /F /PID <runner> /T` also kills `terminal64.exe`**, because the runner launches the
   terminal as a child. Stop the runner **without `/T`** to leave MT5 up and logged in.
2. **Never kill by name pattern** (`pkill -f`, `killall`). The agent's own command line can contain
   the same words.
3. `tasklist //FI "IMAGENAME eq python.exe"` **lies** on this machine — returns "No tasks" while
   processes exist. Use `tasklist | grep -iE ...` or `wmic process ... get ProcessId,CommandLine`.
4. Writing `.ps1` via heredoc then `powershell -File` returns empty output here. Avoid it.
5. `cmd //c run_v2_shadow.bat` fails with "not recognized" from git-bash — pass the **absolute**
   path, or `cd /d` inside the bat does the rest.
6. `logs/v2_unified_runner.log` retains ~23 h, and `v2_exit_ledger.csv` overwrites exit reasons with
   `TP/SL/BE_SCRATCH` from realised R. Both block forensic review of a future incident.
7. **If the runner is down when a position closes, that exit never reaches the ledger** (the runner
   is the writer). Gaps in the series are downtime, not flat markets.
8. `config/v2_config.json` holds the demo login/password in plaintext under `accounts.demo`. It is
   gitignored. Never copy it into a doc, a log, or a commit.
9. **`accounts.demo` is the wrong terminal AND the wrong account.** It says
   `C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe`, login **474167713** — a *separate install*
   from the runner's `... - Copy (3)\terminal64.exe` / **474228887**. The runner is immune because
   the bat passes `--mt5-path` explicitly. **Any analysis script that reads the path from the
   config will audit the wrong book** — that happened on 2026-11-07 and reported a $6,249 account
   with 5 positions, then launched the V1 terminal as a side effect. Take the path from
   `run_v2_shadow.bat --mt5-path` and assert `login == 474228887` before believing any number.

---

## 7. Open risks and next actions

| # | risk | severity | next action |
|---|---|---|---|
| 1 | **Nothing restarts a stopped runner — by design (D10).** MT5 dies or the console is closed → the book is unmanaged until the owner relaunches. | **accepted** | not a defect to fix with a watchdog. Mitigation is the owner's routine: confirm heartbeat on boot, reopen promptly if the terminal dies. The only in-scope hardening would be *inside* the process (better IPC recovery), never beside it. |
| 2 | A closed console across a full UTC day costs one NP-1 validity day; the hook catches up on next boot. | low | acceptable under D10; boot the console on any weekday you intend to count |
| 3 | New sizing (D7) has produced **no live entry yet** — session gate; first possible entry 12:00 UTC. Unverified in production. | medium | confirm the first CAB entry's volume and risk in `logs/v2_risk_guard.csv` |
| 4 | CAB edge rests on 32 trades; 62% of profit from 2 XAG trades. | medium | accumulate; re-run the outlier and ex-top-3 reads at ~60 closed CAB trades |
| 5 | **XAG can carry 3.5% alone** (0.01 lot, wide ATR stop) and USOIL 1.2%; with 6 legs open the book reached **5.37% aggregate**. | **high** | measured in `docs/W17_PREFLIGHT_AUDIT.md` §1. Decide before adding exposure; the cap cannot fix it, min lot is the floor |
| 6 | Ledger gap whenever the runner is down. | low | note in reviews; the watchdog mitigates |
| 7 | V2 watch list to consider later: EURGBP (−$2.27 on CAB) — too small to act on yet. | low | no action until n≈15 |

**Next scheduled review:** NP-1 Gate A on **2026-11-29** (rejection screen only). Weekly review
alongside it: CAB scheduled-close vs trailing-stop cohort — the only live mechanism still undefined.

---

## 8. Rollback cheatsheet

| change | rollback |
|---|---|
| BTC cut (D6) | restore `cab_entry` from `config/v2_config.json.bak_20261107_prior` |
| sizing (D7) | cap → 0.01, `cab_risk_percent` → 1.0 |
| bat interpreter (D8) | drop the `V2_PY` block, `python v2_unified_runner.py ...` (know that it may run system Python) |
| SuperTrend back on | `switches.supertrend_enabled: true` — no restart needed |
| Ghost 204 back on | `switches.ghost_grid."204": true` — no restart |
| V2 config detach | `V2_CONFIG_PATH=config/config.json` in the environment |
| NP-1 shadow off | `enabled_shadow: false` in `config/new_plan_np1.json` |
| NP-1 hook off entirely | delete the `_np1_daily_tick()` call in the 300 s block of `v2_unified_runner.py` |

Config switches are re-read without a restart. **Symbol/leg changes and `cab_max_lot_demo_cap` are
read at boot — they need a runner restart** (and a restart is safe: open positions are re-adopted
from the broker under the magic).

---

## 9. Start / stop procedure (the owner's actual workflow)

**Start (once, per week or after any stop):** double-click `run_v2_shadow.bat`. Nothing else.
Do not launch the NP-1 daemon, do not start anything by hand — there is nothing else to start.
Optional one-line check: the console prints `V2 CONNECTED | Account=474228887`.

**What is running afterwards:** one console (`cmd.exe` running the bat) → one runner (two pids — the
venv `python.exe` is a shim that re-execs the base interpreter as its child; verified with a probe,
this is normal on this host and **not** a double bot) → `terminal64.exe`. Nothing else.
`pythonw.exe` must be empty: that empty list is the proof that no helper is running beside the bot.

**Stop at the end of the trading week:**

1. **Flat the book first if you want a clean stop.** Close open positions in the terminal (or via the
   runner's own exits) *before* closing the console. Any position still open when the runner stops
   is **unmanaged** until Monday — its broker SL/TP still protects it, but nothing trails, halves or
   re-balances it, and the exit will not be written to `v2_exit_ledger.csv` (the runner is the only
   writer). Friday-close positions therefore cost measurement accuracy even when they cost no money.
2. **Close the console window** (or Ctrl+C in it). This ends the runner and the NP-1 hook with it.
   `terminal64.exe` may survive; that is fine and preferred — positions and login stay intact.
   Next launch re-attaches to it instead of starting a new terminal.
3. **Verify it is actually gone:** `pythonw.exe` empty, and either no `python.exe` or you accept the
   terminal still up. If in doubt, check that `logs/v2_session_log.csv` stops advancing.

**Restart mid-week** (after a config change): close the console, relaunch the bat. Open positions are
re-adopted from the broker under magic 999555 and management resumes. No re-entry is forced.

**Never** stop the runner with `taskkill /T` — `/T` kills the child `terminal64.exe` as well.
