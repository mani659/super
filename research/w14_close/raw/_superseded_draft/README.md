# Superseded draft artifacts — do not use

These files came from an earlier, abandoned pass at the same task. They are kept only so the
record is not silently rewritten. Every number in them is either wrong or unsupported:

| file | problem |
|---|---|
| `step1_deals_parsed.csv` | parsed the **Deals** table with **Positions** column indices, so `profit`/`net` are all `0.0` (5785 rows, every `net` zero) |
| `r1_mt5_w14_full_parse.txt`, `r2_mt5_r3_window_parse.txt` | same mis-mapping; r2 concludes "all trades have profit=0.00", which is false |
| `step1_deals_from_xml.txt` | parsed the **Orders** table (pending-order rows), not closed positions |
| `step1_hold_summary.txt`, `step1_hold_detail.txt` | "pct_over_2h = 0.0%" and "no open/close timestamp pairs" — the close-time field was never populated |
| `step1_exit_type_note.txt`, `step1_step2_combined.txt`, `step2_r3_verdict.txt`, `step2_r3_verdict_recomputed.txt` | built on the above; the CAB "weeklyLB" column repeats the W14 mean by mistake; LB comes from an ad-hoc bootstrap draw |
| `step0b_runner_alive_from_session_and_kpi.txt`, `extract_bot_logs_days8.txt`, `extract_bot_logs_surface.txt` | empty files |
| `_hub_marker.txt`, `claimed_partial.csv` | self-declared incomplete-draft markers |
| `extract_bot_logs/` | earlier `extract_bot_logs.py` output directory |

The delivered analysis replaces all of it: `../step0_preflight.txt`, `../step1_ledger.txt`,
`../w14_trades.csv`, `../step2_r3.txt`, `../step3_equity.txt`, `../step4_hst2_verbatim.txt`,
`../step5_standing.txt`, `../step5d_track_b.txt`, and `../../W14_SUMMARY.md`.

Cross-checks that the delivered numbers are the sound ones:
- sum of W14 closed P&L (−195.73) equals the ledger's balance change to the cent (residual 0.00);
- all 33 ST `broker_SL` closes have `close_px == SL` exactly, which proves the deal-comment join;
- R3 n/mean/LB reproduce `research/w14_prep/r3_amended_status.md` with delta 0.0000.
