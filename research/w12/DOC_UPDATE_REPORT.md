# W12 Doc Update Report — Oct 4 2026 (verification log + errata register)

Mode was DOCUMENTATION ONLY: no .py/.json/.mq5 touched, no restart,
logs/data untouched. New/modified non-doc files below pre-date this task
and were left alone.

## Pre-existing non-doc modifications (listed, untouched)

M cab_super/cab_watcher.py · M core/knowledge_register.py ·
M core/supertrend_bot.py · M ghost_super/ghost_sniper.py ·
M test_cab_gateway_port.py · M test_supertrend_gateway_port.py ·
M unified_runner.py · M v2/execution/inverted_shadow.py ·
M v2_unified_runner.py · M verify_v2_changeset.py ·
M docs/V2_WEEK_TEST_PROTOCOL.md (doc, outside this task's list — untouched) ·
M cab/* + cab_multi_pair/* docs (outside list — untouched).
Untracked (pre-existing, untouched): research/w12/ diffs, test_w12_changes.py,
research/ghost_shadow_resolver.py, research/w11_extract/, config/, etc.

## Docs changed (this task)

| File | Sections | Lines ≈ |
|------|----------|---------|
| docs/WEEK12_TRADING_PLAN.md | stub → full plan §1–§9 + Errata (kept + E1–E6) | +330 |
| docs/MASTER_DEVELOPMENT_PLAN.md | v2.0 stamp; §2.1 W11 column; §2.3 W11 paragraph; §4 D1–D7 + F6 tags; §5 W10-status marks + W12 board; §7 v2.0 row | +110/−25 |
| docs/todo_tracker.md | v24 stamp; W11 close-out; W12 active; deferred items | +90 |
| docs/roadmap.md | Last-Updated; W10/W11 weekly rows; F6/F-NEW-2/F-NEW-3/H-OB-1; §6 W11 status + Gate-LIQ row; §10 D1–D7; §11 E1–E6; §12 R1–R4 | +110/−8 |
| docs/session_handoff.md | body replaced, dated Oct 4 2026 | rewrite |
| docs/CLAUDE_ROLE.md | v1.2 stamp; W11 rules (a)(b)(c); building-opportunities status | +16 |
| docs/W12_CUT_RUNBOOK.md | created (cut = 3 hot flags; never remove symbols; verify; R3 fallback) | new |
| research/w12/DOC_UPDATE_REPORT.md | this file | new |

## Re-derived from primary sources (this session)

- W11 close $6,325.63, W10-close rows $6,440.83 (Sep 25 21:18–21:22 UTC),
  drawdown-pct +1.91, 8 open positions — logs/kpi_ledger.csv. ✓
- Bot splits (HTML close-day, Mon–Fri): CAB n=81 WR 21.0% −$109.97;
  SNIPER_R n=19 WR 42.1% −$4.74; SuperTrend Bot v2.2 n=50 WR 36.0% −$8.72;
  204: 0; sum −$123.43; Mon +$172.97 total / CAB +$165.54 — ReportHistory-474167713.html (UTF-16). ✓
- Two runners +$60.97 / +$109.70, opened Sep 25 16:00 UTC, held ~57–58 h. ✓
- Ledger EXIT rows: IE n=26, OSI n=44 — data/trade_ledger.csv. ✓
- F6 641 ARM_BLOCKED lines across retained unified_runner.log*. ✓
- Hunter VIRTUAL_FILL: Sep 28 = 14, Sep 29 = 8, Sep 30 = 10, none later. ✓
- Track B shadow log = 75 FILL lines. ✓

## DISCREPANCY-class basis notes (both values kept in docs, tagged
"DISCREPANCY - see errata" with this file as the errata register)

1. W11 dailies Tue–Fri: given −37.34 / −94.86 / −87.52 / −79.12 vs KPI
   last-row UTC-day snapshots −37.59 / −92.21 / −89.31 / −81.69
   (Δ $0.25–$2.65; boundary/basis difference, no contradiction of direction).
2. Exit splits: given IE −$213.99 / OSI −$117.18 / runners +$221.20 vs
   ledger-sum −$211.93 / −$117.68 / implied +$219.64 (cent-level per-trade
   rounding accumulation across 70 rows; HTML-vs-ledger per-ticket diffs
   ≤ $0.15 verified on samples).
3. Monday wording: runners sum +$170.67 vs "CAB Mon +$165.54 came from two
   runners" — $165.54 is the Monday CAB closed total (incl. USOIL +$32.28,
   XAG −$26.20, etc.). Docs now state both precisely.
4. Pre-existing: W11 plan §7 says "W10 close: $6,515.29" vs handoff + KPI
   $6,440.83 (KPI rows at Sep 25 21:18 UTC). W11 plan not in this task's
   list — left untouched, noted here.

## Section A numbers NOT re-derived (taken as given, tags preserved)

Ghost session/H4 splits (19 fills); ST 21 timeouts / 17 at 61.5–71.8 min /
pct_over_2h 9.8% / EURGBPm n=2 / 2–6h bucket n=4 +$1.42; Track B window
38/36, simulator 17/8/23/27, BUY 0/10 SELL 7/7, 40.3% break-even, bursts,
"$45.31" (marked unusable); IE seven-XAU+XAG −$183.1, MFE 0.06R / MAE 0.25R,
Oct 2 12:30 six-exit cohort −$73.0 + seven-12:00-UTC-positions cohort
(CAB logs rolled — only 11 IE lines retained); median IE hold 39 min;
[INFERRED]/[DISPUTED]/[likely...NOT verified] tags kept everywhere given;
W5 close $6,977.50 (prior docs); extract-report basis numbers (n=67 etc.);
process-start equity ~$6,448.5.

## Checks

- [INFERRED]/[DISPUTED] tags preserved in all docs. No credentials written.
- No history deleted; superseded F6 sentences carry SUPERSEDED Oct 4 2026.
- House styles kept (W12 plan mirrors W11 plan section separators).
