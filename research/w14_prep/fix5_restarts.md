# FIX 5 — Unexplained runner restarts / log gaps

**Scope:** read-only log investigation. No restart, no process control. **Times:**
bot/log wall clock = **UTC+3**; UTC given in brackets.

Logs examined: `logs/unified_runner.log.2` (oldest), `.log.1`, `unified_runner.log`
(current). Rotation is by size (~5.24 MB) and continuous, so the sequence is
`.log.2 → .log.1 → .log`.

## 1. Startup banners ("UNIFIED RUNNER — Starting")

| # | wall (UTC+3) | UTC |
|---|---|---|
| 1 | 2026-10-11 10:00:38 | 2026-10-11 07:00:38 |
| 2 | 2026-10-11 10:04:02 | 2026-10-11 07:04:02 |
| 3 | 2026-10-11 23:31:21 | 2026-10-11 20:31:21 |
| 4 | 2026-10-17 12:10:02 | 2026-10-17 09:10:02 |

`BUILD_FINGERPRINT` accompanies each (boots 1–3 in `.log.1`, boot 4 in `.log`).

## 2. Gaps (≥15 min with no log line = process not logging)

| # | last line (wall / UTC) | first line after (wall / UTC) | duration |
|---|---|---|---|
| G1 | 2026-10-10 00:11:52 / 10-09 21:11:52 | 2026-10-11 10:00:38 / 07:00:38 | **33.8 h** |
| G2 | 2026-10-11 10:09:05 / 07:09:05 | 2026-10-11 23:31:21 / 20:31:21 | **13.4 h** |
| G3 | 2026-10-17 01:27:16 / 10-16 22:27:16 | 2026-10-17 12:10:02 / 09:10:02 | **10.7 h** |

Within the 2026-10-11 morning there is a burst of two short-lived runs:
boot 1 (10:00:38) lasted ~3.4 min, boot 2 (10:04:02) lasted ~5 min (to 10:09:05),
then G2, then boot 3 (23:31:21).

## 3. Shutdown / error markers

`CRITICAL`, `Traceback`, `shutdown`, `KeyboardInterrupt`, `StopIteration` counts:

| file | error-marker count |
|---|---|
| `unified_runner.log.2` | 0 |
| `unified_runner.log.1` | 0 |
| `unified_runner.log` | 0 |

There is **no graceful-shutdown log line and no exception** before any gap. The
process simply stops writing and later a fresh "Starting" banner appears.

## 4. Last ~20 lines before each gap (abridged) and the signal each time

**G1** — the last lines before the 34 h gap show MT5 IPC failure right at the end:
```
2026-10-10 00:11:49  [root] #... BUY/SELL R=... (normal position bookkeeping)
2026-10-10 00:11:50  [Thread.GhostWatcher] WARNING | KR_SYNC_NOTICE ticket=#1000200 ...
2026-10-10 00:11:51  [MT5Gateway] WARNING | symbol_info_tick(XAUUSDm) → None | (-10001, 'IPC send failed') (consecutive failures: 1)
2026-10-10 00:11:51  [MT5Gateway] WARNING | symbol_info_tick(XAGUSDm) → None | (-10001, 'IPC send failed') (consecutive failures: 10)
2026-10-10 00:11:52  [Thread.GhostWatcher] WARNING | KR_SYNC_NOTICE ticket=#1000200 ...
   <33.8 h gap>
2026-10-11 10:00:38  [UnifiedRunner] INFO | UNIFIED RUNNER — Starting
```

**G2** — the last lines are completely normal; **no error at all**, i.e. a hard
kill / external stop (not a Python exception):
```
2026-10-11 10:08:42  [UnifiedRunner] WARNING | Heartbeat OK | 5 threads alive | Equity=6319.16 P&L=-6.75
2026-10-11 10:08:42  [UnifiedRunner] INFO | CB OK | drawdown=-0.00% (limit 10.0%) | entries OPEN
2026-10-11 10:09:05  [MultiPairRunner] INFO | == MULTI-PAIR CYCLE | Total open: 0/999 | Entries: OPEN ==
2026-10-11 10:09:05  [STBot_*] ... WATCHER CYCLE ... (all 10 pairs, normal)
   <13.4 h gap>
2026-10-11 23:31:21  [UnifiedRunner] INFO | UNIFIED RUNNER — Starting
```

**G3** — again the last line is the MT5 IPC failure:
```
2026-10-17 01:27:01  [STBot_*] ... WATCHER CYCLE ... (all pairs, normal)
2026-10-17 01:27:11  [root] ... position bookkeeping (normal)
2026-10-17 01:27:16  [MT5Gateway] WARNING | symbol_info_tick(XAUUSDm) → None | (-10001, 'IPC send failed') (consecutive failures: 1)
   <10.7 h gap>
2026-10-17 12:10:02  [UnifiedRunner] INFO | UNIFIED RUNNER — Starting
```
The same `symbol_info_tick(XAUUSDm) → None | (-10001, 'IPC send failed')`
signature is present in the **current** log tail (2026-10-17 13:11:43 wall), so
the terminal IPC is degraded again right now.

## 5. Parent / launcher

- Live runner launcher: `start_bot.bat` (starts `unified_runner.py`).
- Shadow runner launcher: `run_v2_shadow.bat` (logs to `v2_unified_runner.log`).
- **No watchdog / launcher log** records a PID or parent, so the parent process
  cannot be identified from the logs in hand. Host-side evidence (Windows Task
  Scheduler / Event Viewer) was not collected — that would be a separate,
  host-level read task. Note also the log directory contains a human-made
  `ST_logs.zip` dated 2026-10-10 17:37:56 UTC, i.e. during G1.

## 6. Summary (facts only)

- Four boots; three multi-hour gaps. **Zero** shutdown/exception markers.
- G1 (33.8 h) and G3 (10.7 h) each begin immediately after an
  `-10001 'IPC send failed'` burst from the MT5 gateway (XAUUSDm / XAGUSDm) —
  consistent with the MT5 terminal going away and the runner stopping.
- G2 (13.4 h) ends on a fully normal cycle with no error — consistent with an
  external/hard stop rather than a crash.
- No launcher/watchdog log exists to name the parent process.
