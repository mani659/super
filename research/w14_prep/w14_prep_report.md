# W14 Pre-registration Fixes — Preparedness Report

**Task:** `w14-prereg-fixes`. **Prepared:** 2026-10-17 (UTC). **Deadline:** before
2026-10-19 00:00 UTC.

**Hard constraints (all respected):**
- Documentation + research-script changes only. **No** bot code, config, switch or
  process change; **no** restart; **no** trading call; **no** forward test run.
- Every edited file backed up to `research/w14_prep/backup/` (see §6; one backup
  reconstructed — see the note there).
- Times stated in **UTC** (bot/log wall clock is UTC+3; both given where relevant).
- Frozen document text was **not overwritten** — dated amendments were appended.

---

## 1. FIX status summary

| Fix | Deliverable | Status |
|---|---|---|
| **FIX 1** — carry R3 AMENDMENT A1 to all governing docs | W12 plan §4, W14 plan §6, MDP, roadmap, todo_tracker, session_handoff, system_changelog | **DONE** |
| **FIX 2** — amended R3 numbers from the MT5 report | `r3_amended_status.md`, `r3_amended_trades.csv`, `r3_amended.py` | **DONE** |
| **FIX 3** — re-freeze H-ST-2 (offline + min-sample) + PREREG AMENDMENT 1 + register H-ST-3 | `research/prereg/st_minute_in_bar_v2.py`, `PREREG_H-ST-2.md` AMENDMENT 1, roadmap registry | **DONE** |
| **FIX 4** — read-only root cause of the shadow-writer silence (W13-F3) | `fix4_shadow_writer_rootcause.md` | **DONE** |
| **FIX 5** — unexplained restarts / log gaps, read-only | `fix5_restarts.md` | **DONE** |
| **FIX 6** — no-change attestation | `fix6_no_change_attestation.md`, `no_change_attest.py` | **DONE** (PASS) |

---

## 2. Deliverables in `research/w14_prep/`

| File | Purpose |
|---|---|
| `r3_amended.py` | Recomputes amended R3 (i.i.d. seed 20261023 + weekly-block) from the report + logs. |
| `r3_amended_status.md` | Amended R3 definition, per-bot tables, weekend-close list, reconciliation vs W13-F2. |
| `r3_amended_trades.csv` | Per-trade rows used (window closes, both bots). |
| `fix4_shadow_writer_rootcause.md` | FIX 4 findings + owner options. |
| `fix5_restarts.md` | FIX 5 restart/gap timeline + evidence. |
| `fix6_no_change_attestation.md` | FIX 6 attestation (generated). |
| `no_change_attest.py` | Reproducible attestation script (read-only). |
| `w14_prep_report.md` | This report. |
| `backup/` | Pre-edit copies of every edited doc (9 files). |
| `w14_prep.zip` | Zip of this folder (excludes files >5 MB; none apply). |

## 3. R3 AMENDMENT A1 and amended numbers (FIX 1 + FIX 2)

**AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens):**
- (a) R3 verdict method = **i.i.d. trade-level bootstrap**, 10,000 resamples,
  one-sided 95% lower bound of mean net $/trade, **seed 20261023**; weekly-block
  bootstrap is **sensitivity only** and cannot change the verdict.
- (b) R3 window = all trades **CLOSED** 2026-10-05 00:00 → 2026-10-23 23:59:59 UTC,
  **weekends included**.
- (c) R3 fallback **REPLACED**: on a fail, **NO symbol cut and NO automatic
  switch-off**; ST keeps running on all currently enabled pairs; result recorded
  FAILED/PASSED per bot only.
- (d) R4 ($6,000 hard stop) unchanged; `W12_CUT_RUNBOOK.md` R4 cut procedure
  **not** amended → **open owner question**.
- (e) No other pre-committed rule changed.

**Amended R3 through the latest close (2026-10-16 20:04:44 UTC, weekends included):**

| Bot | n | mean net $/trade | i.i.d. 95% LB (seed 20261023) | weekly-block LB | verdict |
|---|---|---|---|---|---|
| CAB | 140 | +1.2724 | **−0.3184** | +0.6431 | **FAIL** |
| ST | 105 | −1.2750 | **−2.3441** | −1.8738 | **FAIL** |

Reconciliation: counts already matched W13-F2 (W12 68 + W13 60 weekday + 12 Sun
2026-10-11 crypto closes = 140; ST weekend = 0). The only change vs W13-F2 is the
**pre-committed seed** (was ad-hoc): CAB LB −0.337 → −0.318, ST LB −2.307 → −2.344;
**verdicts unchanged**. Detail: `r3_amended_status.md`.

## 4. H-ST-2 re-freeze (FIX 3)

- Script: `research/prereg/st_minute_in_bar_v2.py`
  `sha256 = 093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97`,
  **15,610 bytes**, `--selftest` **PASS** (cells unchanged: early 5–15 n=65 mean
  +0.3371; late 15–30 n=439 mean −0.1349; only USTECm R-mismatch).
- Changes: (i) M30 alignment check is now **offline** (no MetaTrader5 / no terminal),
  reads `research/w13_st_probe2/raw.pkl`; (ii) **minimum-sample rule** — verdict only
  when early n≥60 AND ≥6 ISO weeks, else `INSUFFICIENT SAMPLE … ; no verdict`
  (exit 0), single look.
- v1 hash `771709de…` **SUPERSEDED**; every document citing it updated to v2 and/or
  marked superseded.
- `decided by end of W14` corrected everywhere to "decided when the sample threshold
  is met (expected about 8 weeks; the end of W14 produces INSUFFICIENT SAMPLE by
  design)".
- `PREREG AMENDMENT 1` appended to `research/prereg/PREREG_H-ST-2.md` (frozen text
  left intact).
- **H-ST-3** (partial-bar volume gate) **REGISTERED** in the roadmap hypothesis
  registry (exploratory, offline; not run).

## 5. FIX 4 / FIX 5 / FIX 6 (summaries; full detail in the linked files)

- **FIX 4** — The `ghost_shadow_fills.csv` writer (`unified_runner.py:404`, gated at
  `:1162`, called at `:1185`; mirror `ghost_super/ghost_sniper.py:619/1382/1402`) is
  reachable **only** when switch `ghost_grid.201` is on. Last row
  **2026-10-09 20:55:59 UTC** (61 rows); 201 is `False` in config (mtime
  **2026-10-10 21:57:45 UTC**) and at every boot fingerprint since 2026-10-11;
  `FIRE_201_VIRTUAL` count = 0. **Not a code bug** — silence is by design with 201
  off. Two owner options listed (resume 201 / close R1); neither chosen.
- **FIX 5** — 4 boots (2026-10-11 10:00:38, 10:04:02, 23:31:21 wall; 2026-10-17
  12:10:02 wall), 3 multi-hour gaps (**33.8 h**, **13.4 h**, **10.7 h**), **zero**
  shutdown/exception markers. G1 and G3 begin immediately after an MT5
  `-10001 'IPC send failed'` burst (terminal unavailable); G2 ends on a normal cycle
  (external/hard stop). No launcher/watchdog log exists to name the parent process.
- **FIX 6** — **PASS.** 11/12 deployed source files match
  `research/deployed_snapshot_2026-10-11.zip`; the only difference is
  `extract_bot_logs.py` (known W13-F7 logging-only change). `global_settings`,
  `switches` and all 10 per-symbol magic numbers match the snapshot's redacted
  subset. Switches unchanged: `st=true, cab=true, 201=false, 202=false, 204=true,
  st_symbol_allowlist=null`. USTECm absent (disabled).

## 6. Documents updated (append-only) and backups

Edited docs (pre-edit copies in `backup/`):
`docs/WEEK12_TRADING_PLAN.md`, `docs/WEEK14_TRADING_PLAN.md`,
`docs/MASTER_DEVELOPMENT_PLAN.md`, `docs/roadmap.md`, `docs/todo_tracker.md`,
`docs/session_handoff.md`, `docs/system_changelog.md`,
`research/prereg/PREREG_H-ST-2.md`, `research/w13_close/DOC_UPDATE_REPORT.md`.

> **Note:** `DOC_UPDATE_REPORT.md` was edited before its backup existed; the backup
> was reconstructed from the append-only structure (the added block is tagged with
> the "Update 2026-10-17 (W14 prep, FIX 3)" header, so the pre-edit content is
> recoverable exactly by removing that block). No other file had this issue.

## 7. Not completed / open (no recommendation made)

- **R4 cut procedure** in `docs/W12_CUT_RUNBOOK.md` is **not amended** — listed as an
  **open owner question** per AMENDMENT A1(d).
- **FIX 4 decision** — the choice between resuming 201 shadow collection and closing
  R1 is the owner's; not decided here.
- **Host-side restart evidence** (Windows Task Scheduler / Event Viewer) was not
  collected; FIX 5 names the gap signal but not the parent process.
- **Pre-W13 patch set commit** ("tree and repo agree") — unchanged, carried from W13.

## 8. Compliance

No bot source, `config/config.json`, switch, or process was changed; the runner was
not restarted; no order was sent; no forward test was run. All work is confined to
`docs/` (append-only amendments), `research/prereg/` (new v2 script + amendment),
and `research/w14_prep/`. This report **makes no parameter, gate, or config
proposal.**
