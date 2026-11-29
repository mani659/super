# FIX 4 — Root cause of the `ghost_shadow_fills.csv` silence (W13-F3)

**Scope:** read-only code + log investigation. No code, config, switch, or process
change. **Times:** bot/log wall clock = UTC+3; UTC given in brackets. The CSV
timestamp column is written with `datetime.utcnow()` (true UTC).

## 1. Where the shadow-fill writer lives and what gates it

`logs/ghost_shadow_fills.csv` is written only by `_write_ghost_shadow_fill()`.
There are exactly two copies of that helper, and both are reached only when
bucket **201** is enabled:

**`unified_runner.py`**
- `:404` `def _write_ghost_shadow_fill(row: dict):` — header-once append helper,
  failures swallowed, "never affects the fire path".
- `:1162` `if gates[201] and switches["ghost_grid"]["201"]:` — the 201 shadow leg.
- `:1164` `success = gh.send_order(..., "SNIPER_S", ..., is_shadow=True)`.
- `:1167` `if success:` — **the writer call is nested inside this success branch**.
- `:1185` `_write_ghost_shadow_fill({...})`.

**`ghost_super/ghost_sniper.py`** (standalone mirror)
- `:619` `def _write_ghost_shadow_fill(row: dict):` — "mirror of
  unified_runner's helper".
- `:1382` `if gates[201]:` — the 201 shadow leg.
- `:1392` `if _shadow_ok:` — writer nested inside this branch.
- `:1402` `_write_ghost_shadow_fill({...})`.

So the writer is reachable **only** when switch `ghost_grid.201` is true. With
201 off, `gates[201]` is false and the whole block (including the writer) is
skipped — the file cannot receive new rows by construction.

## 2. Data evidence

`logs/ghost_shadow_fills.csv`:
- 61 data rows (62 lines incl. header), file mtime **2026-10-09 20:55:59 UTC**.
- First row **2026-10-04 22:14:52**, last row **2026-10-09 20:55:59** (UTC).

`logs/unified_runner.log*` (current + `.log.1`):
- `FIRE_201_VIRTUAL` occurrences: **0** (the 201 leg has not fired since the logs
  in hand).
- `GHOST_FIRE_SUMMARY gate=PASS legs: 201=off 202=off 204=on`: **61** lines
  (33 in `.log.1`, 28 in `.log`), all dated 2026-10-12 onward. I.e. the ghost
  gate passes but the 201 leg is reported **off** every time.

`BUILD_FINGERPRINT` at every boot from 2026-10-11 10:00:39 wall onward (4 boots):
```
switches={'supertrend_enabled': True, 'cab_enabled': True,
          'ghost_grid': {'201': False, '202': False, '204': True},
          'st_symbol_allowlist': None}
config_mtime=1791669465  ->  2026-10-10 21:57:45 UTC
```

## 3. Root cause

The silence is **explained by the 201 switch being off**, not by a code bug or a
file-lock/permission problem:

- The writer is structurally gated behind `switches["ghost_grid"]["201"]`.
- 201 is `False` in the live config (`config.json` mtime
  **2026-10-10 21:57:45 UTC**) and was already `False` at every boot fingerprint
  from 2026-10-11 10:00:39 wall.

**Residual timing note (not a contradiction):** the last shadow row is
2026-10-09 20:55:59 UTC and the main runner kept logging until 2026-10-09
21:11:52 UTC (i.e. ~16 min longer), while the config was only *persisted* with
201=false on 2026-10-10 21:57:45 UTC. The natural reading is that 201 was turned
off by a runtime flip on 2026-10-09 evening and the config file was saved the
next day — or the process that produced the rows was stopped ~20:56. Either way,
**once 201 is off the shadow file stops growing by design**; there is no evidence
of a defect, exception, or write failure (the helper swallows errors, but the
`FIRE_201_VIRTUAL=0` count shows the code never even reached the write).

## 4. Owner options (listed, not chosen)

1. **Hot-flip `switches.ghost_grid.201` → true** and restart the runner so the
   201 shadow leg (and its fill-row writer) resumes; document the flip in
   `docs/todo_tracker.md` the same day. (Note: this also enables the 201 virtual
   fire path, which was the W12-T3 collection purpose.)
2. **Formally close R1** (the 202/201 shadow collection) with the collection
   discontinued, and record the reason; leave 201 off.

No recommendation is made here (task constraint). A separate decision — and
possibly a restart — would be required to act on either option; neither is done
in this task.
