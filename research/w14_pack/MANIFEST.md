# W14 analysis pack — MANIFEST

Generated 2026-10-18 (UTC). Folder: `research/w14_pack/`. All hashes are SHA-256 of the
file as listed. This pack is the upload-ready set for the Claude project folder plus the
end-of-W14 analysis.

| File | Size (bytes) | SHA-256 | Purpose |
|---|---:|---|---|
| `st_probe_summaries.md` | 15883 | `8583cfa807840f0f1f72becb1d515945a787c8a8396ff39fece8031b5f659341` | Verbatim concatenation of the three W13 SuperTrend probe SUMMARY.md files (st_probe, st_probe2, st_probe3) with file headers. |
| `st_trades_merged.csv` | 204723 | `f5a99470281071390ddc6106f211c68c686b48b86cc2f9d9a32904f704bcf54a` | `st_trades.csv` (632 trades) joined to `st_entry_types.csv` on `ticket`; adds `etype, repro, minutes_in_bar, trend_age, extension, fin_r`. |
| `PREREG_H-ST-2.md` | 7208 | `6df0997b8a294b1ce6531a37234a41a92b957d546219fb3439dda72f8792b157` | Frozen H-ST-2 pre-registration + PREREG AMENDMENT 1. |
| `st_minute_in_bar_v2.py` | 15610 | `093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97` | Frozen H-ST-2 forward-test script (v2; offline M30 alignment + minimum-sample rule). |
| `r3_amended_status.md` | 3389 | `2e3ffba2319a8cea73e6250e79e691b2eac879ccd98e987fc045d4b44157bdc3` | Amended R3 status (AMENDMENT A1 definition, per-bot tables, weekend-close list). |
| `host_evidence.md` | 13354 | `cef626af3c82158c35c75e252cdbc8d3ffaf4b09d820aa12f90ff9fac8cf0187` | W13-F8 host/terminal outage evidence (Event Viewer, Task Scheduler, MT5 journals, current state, G2 closes). |
| `outage_exposure.md` | 6858 | `60475affe7e519439ab54121c7cd3685b1ea09de700f248b330cc3373c21cb62` | R3-window outage exposure: down-while-open hours by class, open positions, closes + mechanism. |
| `WEEK14_TRADING_PLAN.md` | 7456 | `99efb4e82249307c0fd49dedf6f7fd4dbd8f50a14f65db511e844ff1603e8f4c` | Week 14 plan (updated: outage daily checks, pre-Sunday-open checklist, RESTART_TIME placeholder). |
| `extract_bot_logs.py` | 36233 | `398d2232df478295b4b2b3121b01dd8c407d91c14c8d9c246bbc06a21ef7191e` | Deployed log-extraction script (P7 `--logs-dir` + STALE/INCOMPLETE guard). |
| `config_snapshot.json` | 13460 | `100ac0853782e98e8d087bce4f93692ce42008f56083094dbf6227862d857ce1` | Config snapshot with the **accounts block redacted** (no credentials). |

Notes:
- `extract_bot_logs.py` differs from the 2026-10-11 deployed snapshot — this is the known
  W13-F7 logging-only drift (sha256 `398d2232…` vs snapshot `04a5ab4f…`).
- `config_snapshot.json` is the source config with `accounts` replaced by a redaction
  string; no account number, login, password or token is present.
- `st_trades_merged.csv` join: 632/632 tickets matched.
