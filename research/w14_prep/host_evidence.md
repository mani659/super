# W14-host-evidence — Runner outage host/MT5 evidence

**Task:** w14-host-evidence (READ-ONLY). No bot/config/switch/process changes, no restarts,
no trading calls were made. All evidence gathered by reading logs, the MT5 trade report,
Windows Event Log, and Task Scheduler; a single read-only query to Windows for the process
list and the report file. No fix is proposed here.

**Machine clock:** local = **UTC+3** (Arab Standard Time). This equals the bot log
wall-clock and the MT5 terminal journal local time.
**MT5 trade report** (`ReportHistory-474167713.html`) timestamps are **TRUE UTC**
(verified: ticket 2577577066 closed `00:00:02` in the report vs `03:00:01` local in the
journal on 2026-10-16). Every timestamp below is labelled local or UTC.

**Gaps under investigation (UTC):**

| Gap | outage start (UTC) | restart (UTC) | duration |
|---|---|---|---|
| G1 | 2026-10-09 21:11:52 | 2026-10-11 07:00:38 | 33.8 h |
| G2 | 2026-10-11 07:09:05 | 2026-10-11 20:31:21 | 13.4 h |
| G3 | 2026-10-16 22:27:16 | 2026-10-17 09:10:02 | 10.7 h |

---

## 1. Windows Event Log (System + Application)

Dumps: `host_evidence_raw/events_System.txt` (404 events), `events_Application.txt` (848
events), `power_update_providers.txt`. Window queried: 2026-10-09 18:00 → 2026-10-17 12:00
(local UTC+3).

**System log — bearing on outage cause:**
- **No** Kernel-Power 41 (unexpected shutdown). **No** 1074 / 6005 / 6006 / 6008
  (shutdown/start/logon/logoff). **No** sleep / hibernate / Power-Troubleshooter events.
- The only recurring System event is **6013 (daily uptime)**; the reported uptime increases
  monotonically across every gap. **⇒ the OS was never rebooted or slept during G1–G3.**
- Windows Update activity in the window = Windows Defender signature updates and Microsoft
  Store updates only; **none** within ±30 min of any gap boundary.
- NTP clock syncs fire daily ~17:30 local (14:30 UTC).
- **Zero System events within ±30 min** of G1-start, G1-restart, G2-start, G2-restart,
  G3-start. G3-restart window contains only a routine 6013 uptime line.

**Application log — bearing on outage cause:**
- Only two Windows Error Reporting entries in the whole window: a `RADAR_PRE_LEAK_64` for
  chrome (Oct 13) and one for OpenCode (2026-10-17 12:14:39). **No** `Application Error` /
  `Application Hang` / `WER` entry for `terminal64`, `python`, or anything MT5-related. No
  Application event mentions terminal64 / python / mt5 at all.
- The **only** meaningful Application events at the gap boundaries are **`chromoting`**
  (Chrome Remote Desktop) connect/disconnect events by user
  `salmanismail659@gmail.com` (see §2a). All other boundary events are routine
  Security-SPP / SecurityCenter / edgeupdate service chatter.

**⇒ OS-level causes (crash, reboot, sleep, Windows Update, power) are ruled out for G1–G3.**

### 2a. Chrome Remote Desktop sessions (correlate with terminal actions)

Full list: `host_evidence_raw/chromoting_sessions.txt` (58 events). Remote sessions by the
same user in the window:

- Oct 8 14:16:03→14:32:35 · Oct 10 09:55:08→12:01:24, 12:01:59→13:06:40, 13:28:12→13:53:18
- Oct 11 09:56:42→10:09:19, 13:02:48→13:03:15, 13:03:23→13:24:53, 17:58:01→18:00:19
- Oct 12 15:05:17→15:09:41, 17:10:17→17:11:34 · Oct 13 13:08:37→13:09:38
- Oct 14 14:05:58→14:07:39 · Oct 15 10:11:29→10:12:56, 14:34:30→14:36:27
- Oct 17 10:25:06→13:12:35

Boundary correlations:
- **G1-restart (terminal started Oct 11 09:59:14 local)** — remote session
  `09:56:42`→`10:09:19` was active. `[INFERRED]` operator remoted in and opened the terminal.
- **G2-start (terminal closed Oct 11 10:09:15 local)** — remote session disconnected at
  `10:09:19`, ~4 s later. `[INFERRED]` operator closed the terminal then disconnected.
- **G3-restart (terminal started Oct 17 12:10:09 local)** — remote session active
  `10:25:06`→`13:12:35`. `[INFERRED]` operator remoted in and reopened the terminal.
- **G1-start (terminal closed Oct 10 00:11:51)**, **G2-restart (Oct 11 23:31:26)** and
  **G3-start (Oct 17 01:27:16)** had **no** Chrome Remote Desktop session active
  (`[INFERRED]` physical/local action; otherwise **UNKNOWN** which actor closed/opened it).

---

## 2. Task Scheduler

- 176 tasks enumerated. **None** references `start_bot.bat`, `terminal64`, `python`,
  `MetaTrader`, `mt5`, `MT5Bot`, or `run_v2` in its action or arguments. No task launches
  the bot or the terminal.
- The `Microsoft-Windows-TaskScheduler/Operational` log holds no events (task history is
  disabled), so per-run results are not available.
- Windows Startup folders (per-user and common) are empty — no Startup shortcut launches
  the bot or terminal.

**⇒ No scheduler-driven or startup-driven restart exists; restart is manual.**

---

## 3. MT5 terminal journals (open/close/exit)

Extract: `host_evidence_raw/terminal_open_close.txt`. Source: active data folder
`…\MetaQuotes\Terminal\53785E099C927DB68A545C249CDBCE06\logs` (UTF-16, local = UTC+3).

Full terminal open/close timeline in the window:

| local | UTC | event |
|---|---|---|
| 2026-10-10 00:11:49→51 | 2026-10-09 21:11:49→51 | expert **removed** → `exit with code 0` → `stopped with 0` → **shutdown with 0** = **G1 start** |
| 2026-10-10 20:21:21 | 2026-10-10 17:21:21 | terminal **started** (bot not relaunched for full run) |
| 2026-10-10 20:27:46→49 | 17:27:46→49 | expert removed → exit 0 → shutdown = short close |
| 2026-10-11 09:59:14 | 2026-10-11 06:59:14 | terminal **started**; bot banner 10:00:38 = **G1 restart** |
| 2026-10-11 10:09:13→15 | 07:09:13→15 | expert removed → exit 0 → shutdown = **G2 start** |
| 2026-10-11 23:31:26 | 20:31:26 | terminal **started**; bot banner 23:31:21 = **G2 restart** |
| 2026-10-17 01:27:13→16 | 2026-10-16 22:27:13→16 | expert removed → exit 0 → shutdown = **G3 start** |
| 2026-10-17 12:10:09 | 2026-10-17 09:10:09 | terminal **started**; bot banner 12:10:02 = **G3 restart** |
| 2026-10-17 13:11:41→43 | 10:11:41→43 | expert removed → exit 0 → shutdown = **4th close (G3b)**; bot never returned |
| 2026-10-17 18:56:09 | 15:56:09 | terminal started (restarted by operator; bot not relaunched) |
| 2026-10-17 20:10:47→48 | 17:10:47→48 | expert removed → exit 0 → shutdown |
| 2026-10-17 20:49:42 | 17:49:42 | terminal started |
| 2026-10-18 00:27:08→10 | 2026-10-17 21:27:08→10 | expert removed → exit 0 → shutdown = **current close** |

Key observations:
- **Every terminal stop is a CLEAN exit** — journal shows the EA being *removed*, then
  `exit with code 0`, `stopped with 0`, `shutdown with 0`. This is the signature of a
  **normal manual close**, not a crash, kill, or reboot.
- The runner banner time (bot start) trails the terminal start by seconds-to-minutes
  (terminal must be up first so the Python IPC bridge can attach).
- The `20261016.log` contains many transient `connection to … lost` / reconnect lines, but
  the terminal itself stayed up; these are network blips, and they did **not** line up with
  any outage boundary.

`[INFERRED]` **Root cause of G1–G3 (and the 4th close):** the MT5 terminal was closed
cleanly by a human (several closes coincide with Chrome Remote Desktop sessions; the others
had no remote session). The Python `unified_runner` loses its IPC bridge to the closed
terminal, logs `IPC send failed`, and stops; it only runs again when a human reopens the
terminal and relaunches the runner. **No OS fault, scheduler, or MT5 crash is involved.**

---

## 4. Current state (snapshot: 2026-10-18 ~15:37 UTC)

Snapshot: `host_evidence_raw/current_state.txt`.

- **Processes:** **NONE** running — no `terminal64`, no `python`/`pythonw`. Both the MT5
  terminal **and** the runner are **DOWN**.
- **Logged in to 474167713?** Terminal is not running, so not logged in. It last ran until
  **2026-10-18 00:27:10 local (2026-10-17 21:27:10 UTC)** and closed cleanly.
- **`logs\unified_runner.log`** last write **2026-10-17 10:11:43 UTC** (13:11:43 local).
  Tail (last 30 lines) shows normal cycle output ending with
  `MT5Gateway … symbol_info_tick(XAUUSDm) → None | (-10001, 'IPC send failed') (consecutive failures: 1)`.
  **The live runner has been stopped since 2026-10-17 10:11:43 UTC (G3b), even though the
  terminal was reopened three more times afterward.**
- **`IPC send failed` count:** unified_runner.log = **2**, .log.1 = **2**, .log.2 = **0**.
  The two in unified_runner.log are at **2026-10-17 01:27:16** (G3 start) and
  **2026-10-17 13:11:43** (G3b) — i.e., IPC failures occur only at the terminal-close instants.
  In the **last 3 calendar hours to now** the count is **0** (log has been idle for ~29 h);
  in the **last 3 h of actual activity** (wall ≥ 2026-10-17 07:11) it is **1**.
- **`Heartbeat OK` still written?** **No.** Last heartbeat:
  `2026-10-17 13:11:19,322 [UnifiedRunner] WARNING | Heartbeat OK | 5 threads alive | Equity=6369.78 P&L=-3.99`
  (i.e., 2026-10-17 10:11:19 UTC). None since.
- **Shadow v2 runner** (`logs\v2_unified_runner.log`) also stopped: last line
  `2026-10-17 20:56:20` local = **2026-10-17 17:56:20 UTC**. It is not running either.

---

## 5. Positions closed during G2 (2026-10-11 07:09:05 → 20:31:21 UTC)

Extract: `host_evidence_raw/g2_closes.txt` (parsed from `ReportHistory-474167713.html`,
UTF-16LE; report timestamps = UTC). The terminal was **offline** for the entire G2 window
(closed 07:09:15, reopened 20:31:26 UTC), so the bot/EA could not have issued any close.

**Closed positions in the window: 2.**

| close time (UTC) | symbol | ticket | type | open time (UTC) | open px | S/L | close px | close vs S/L | net | deal comment | component |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-11 15:40:29 | ETHUSDm | 2542347842 | sell | 2026-10-09 16:00:18 | 2485.29 | 2532.73 | **2532.73** | **== S/L (exact)** | -4.74 | `[sl 2532.73000]` | **BROKER (server-side stop-loss)** |
| 2026-10-11 15:56:56 | BTCUSDm | 2542347443 | sell | 2026-10-09 16:00:17 | 82762.52 | 83655.55 | **83671.48** | SL hit, **+15.93 slippage** | -9.08 | `[sl 83655.55000]` | **BROKER (server-side stop-loss)** |

Both positions are `cab_managed` and were opened 2026-10-09 16:00 (UTC) with stop-losses
intact. Both close deals carry a broker stop comment (`[sl …]`), and both close times fall
inside the terminal-offline window. ETHUSDm closed exactly at S/L; BTCUSDm closed slightly
past its S/L (normal stop slippage). **The closing component is the broker's server-side
stop, not the bot** (the bot and terminal were both down). No market/EA close occurred in
the window.

Bonus cross-check: the same two fills also confirm the report's UTC basis (e.g.,
ticket 2577577066 closed `20:04:44` in the report == `23:04:44` local in the journal).

---

## Outage explanation (facts)

1. G1, G2, G3 (and a 4th close on 2026-10-17) each coincide with the **MT5 terminal being
   closed cleanly (`exit code 0`)** in its own journal.
2. The OS did not reboot, sleep, or crash (no Kernel-Power 41 / 1074 / 6005-6008; uptime
   continuous), no Windows Update near any boundary, and no `terminal64` / `python` error
   in the Application log.
3. No Task Scheduler task and no Startup item launches the terminal or the bot.
4. The runner stops exactly at terminal-close instants (`IPC send failed` at 2026-10-17
   01:27:16 and 13:11:43) and does not auto-recover; a human must reopen the terminal and
   relaunch the runner.
5. Several closes/reopens correlate with **Chrome Remote Desktop sessions** by
   `salmanismail659@gmail.com`; the others had no remote session.
6. The two G2 closes were **broker server-side stop-losses** (terminal offline, no EA).

`[INFERRED]` Outages are operator-induced terminal closures plus manual (non-automated)
restart; there is no autonomous supervisor keeping the terminal/runner alive, and no
crash/OS cause.

---

## What was NOT done (and why)

- **No fix, no config/switch/parameter change, no restart, no trading call** — the task is
  read-only by instruction; none was made.
- **Task Scheduler run history / last-run results are unavailable** — the
  `TaskScheduler/Operational` log has no events (history disabled), and no task references
  the bot/terminal anyway.
- **Actor identity for the closes with no active CRD session is UNKNOWN** — the logs show
  *that* the terminal was closed, not *who* did it.
- **G3 close list not produced** — `ReportHistory-474167713.html` ends at
  2026-10-16 20:04:44 UTC, i.e. **before** the G3 window (2026-10-16 22:27 UTC onward); the
  report cannot cover G3. Sub-task #5 asked only for G2.
- **Live "last 3 hours" IPC metric is degenerate** — the runner has been idle for ~29 h, so
  the literal last-3-calendar-hours count is 0; the last-3-hours-of-activity count (1) is
  provided instead.
- MT5 journals are stored in the **active** data folder only; older rotated hash folders
  (copies / other terminals) were not exhaustively parsed beyond locating the active one.

## Deliverables

- `research/w14_prep/host_evidence.md` (this file)
- `research/w14_prep/host_evidence.zip` = this file + `host_evidence_raw/`
  (`events_System.txt`, `events_Application.txt`, `power_update_providers.txt`,
  `chromoting_sessions.txt`, `terminal_open_close.txt`, `g2_closes.txt`, `current_state.txt`)

**STOP — no fix proposed.**
