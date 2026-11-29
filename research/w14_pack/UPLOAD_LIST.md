# W14 pack — UPLOAD LIST

Two lists. Times UTC. No credential is included in any file listed below (the config
snapshot has its `accounts` block redacted).

## List A — Replace/add in the Claude project folder

These supersede or add to the copies already in the project folder. Upload as-is.

- [ ] `st_probe_summaries.md`
- [ ] `st_trades_merged.csv`
- [ ] `PREREG_H-ST-2.md`
- [ ] `st_minute_in_bar_v2.py`
- [ ] `r3_amended_status.md`
- [ ] `host_evidence.md`
- [ ] `outage_exposure.md`
- [ ] `WEEK14_TRADING_PLAN.md`
- [ ] `extract_bot_logs.py`
- [ ] `config_snapshot.json` (accounts redacted)

## List B — Upload to Claude at end of W14

Produce/collect these at the W14 close-out and upload together.

- [ ] `ReportHistory-474167713.html` — the MT5 report covering **Oct 19–23 2026** (R3
      verdict window close).
- [ ] `logs/kpi_ledger.csv` — daily equity/balance ledger for W14.
- [ ] `extract_bot_logs.py` output **zip** (the W14 extraction bundle).
- [ ] `research/prereg/` output from running `st_minute_in_bar_v2.py` (H-ST-2 forward
      test output; expect "INSUFFICIENT SAMPLE … no verdict" by design).
- [ ] `logs/cab_watcher.log` excerpt — the **IMMEDIATE_EXIT** lines only (for R2
      context).
- [ ] Runner log spans per family (first/last line + size for `unified_runner.log*`,
      `cab_watcher.log*`, `supertrend_*.log`, `sniper_*.log`) so retention can be
      verified.
- [ ] Any outage notes for W14 (terminal/runner down periods, with `RESTART_TIME` if a
      restart occurred).
