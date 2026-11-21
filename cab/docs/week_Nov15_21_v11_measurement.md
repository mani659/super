# CAB Smart Recovery v1.1 — measurement week Nov 15–21 2026 (week 3)

**Status:** documentation / observation only. **No code, config, test, pause or risk change
this pass.** Live Smart Recovery v1.1 is unchanged.
**Sources:** authoritative statement `cab/ReportHistory-262924445.xlsx` (stamp **2026.11.21 12:35**)
+ `cab/cab_watcher_production.log` (partial coverage — §8).
**Statement state at stamp:** Balance **$91,517.40**, Equity **$91,517.40**, Floating P/L **$0.00**
→ book flat at week close.

> Location note: weeks 1–2 records live in `Super/docs/week_Nov2_7_v11_measurement.md` and
> `Super/docs/week_Nov8_14_v11_measurement.md`. This week's record is filed under `cab/docs/`
> per the current docs-only scope.

---

## 1. POLICY confirmation (still v1.1, unchanged)

Two startups inside the window — **15 Nov 22:38** and **18 Nov 17:34** — emitted the identical line:

```
[POLICY] Smart Recovery v1.1 | BASE_RISK_FRAC=0.25 | MULTI_LEG_TIME_STOP_ENABLED=False |
BASKET_PEAK_RETRACE_FRAC=0.4 | LONE_BASE half@VWAP 50% + trail (MFE 0.40, arm 1.0R) |
fuses: equity 2% + ADX>=35 + cap-fail flatten
```

Evidence from entries: **8 `[SMART BASE ENTRY]` lines, every one `BASE_RISK_FRAC=0.25`**, ADX
**17.6–30.0** at print time (grid gate in code is `adx < 30`; the single 30.0 print is a rounded
29.9x — that entry did pass the gate, as the ticket exists). **4 `[EXHAUSTION ENTRY]`** lines at
ADX **60.1–70.3**. No parameter differs from the Nov 2 freeze.

---

## 2. Scoreboard (statement-authoritative)

| metric | value |
|---|---|
| closed lifecycles | **14** |
| net | **+$1,641.24** |
| win / loss | **12 W / 2 L** (85.7%) |
| average lifecycle | **+$117.23** |
| median lifecycle | +$150.45 |
| best | +$235.80 (XAGUSDm Inv) = **14.4% of net** |
| worst | −$239.36 (EURUSDm Inv) |
| net excluding the best lifecycle | **+$1,405.44** |
| Grid / SR v1.1 | **10 closes, +$1,562.90, 10 W / 0 L** |
| Inversion | **4 closes, +$78.34, 2 W / 2 L** |
| `GRID_KILL_ADX35` | **0** (first kill-free week under v1.1) |
| `GRID_TIME_STOP` | 0 (fuse off by design) |
| `GRID_BE_RECOVERY` | **0** (fourth consecutive week) |
| max legs observed | **1** (no multi-leg book existed — §6) |

Commission and swap are **$0.00** on every row (no-swap account), so statement Profit is the
lifecycle net with no adjustment.

---

## 3. Partial→trail table — statement lifecycle $

Ten Grid BASE cycles, each split into a VWAP partial and a trail remainder. Both halves are
visible as separate **Deals** rows (`GRID_VWAP_PARTIAL` / `GRID_TRAIL_EXIT`), so the split is
statement-derived this week — not reconstructed from the log.

| # | ticket | symbol | dir | ADX @ entry | partial $ | remainder $ | **lifecycle $** | gap |
|---|---|---|---|---|---|---|---|---|
| 1 | 2234717854 | AUDNZDm | sell | 10.0 *(carried from 13 Nov)* | +73.64 | +70.52 | **+144.16** | 61 s |
| 2 | 2243730242 | USOILm | sell | 25.0 | +69.63 | +66.99 | **+136.62** | 60 s |
| 3 | 2253564271 | USOILm | sell | 30.0 | +71.04 | +74.88 | **+145.92** | 61 s |
| 4 | 2257975985 | BTCUSDm | sell | n/a *(entry line lost — §8)* | +91.72 | +108.25 | **+199.97** | 61 s |
| 5 | 2259231703 | BTCUSDm | sell | 21.6 | +79.00 | +84.76 | **+163.76** | 61 s |
| 6 | 2262889929 | AUDNZDm | sell | 17.6 | +77.04 | +69.86 | **+146.90** | 60 s |
| 7 | 2266691269 | BTCUSDm | sell | 26.5 | +87.39 | +75.96 | **+163.35** | 61 s |
| 8 | 2266691309 | ETHUSDm | sell | 23.1 | +90.04 | +78.03 | **+168.07** | 61 s |
| 9 | 2264884200 | AUDNZDm | sell | 27.1 | +73.84 | +66.31 | **+140.15** | 61 s |
| 10 | 2277295662 | USOILm | **buy** | 18.0 | +74.80 | +79.20 | **+154.00** | 61 s |
| | | | | **total** | **+$788.14** | **+$774.76** | **+$1,562.90** | |

- **Partial share 50.4%, remainder 49.6%** — close to the design's intended 50/50. Week 1 was
  45/55 ($692.96 / $842.15); the split is stable.
- **10/10 completed** partial→trail. `GRID_VWAP_TARGET` (min-lot full-close fallback) fired **0**
  times; no cycle was left partial-only.
- Every cycle closed **green**; no remainder was given back to its entry price.
- **Observation, no action authorised:** in all 10 cycles the remainder exited **60–61 seconds**
  after its partial. The trail is therefore behaving as a second half-size scrape one loop
  iteration later, not as a trail that rides a continuation. Concretely: the remainder beat the
  partial's price in only **1 of 10** cycles, and closing the whole position at the partial price
  would have earned **+$1,604.67** instead of +$1,562.90 — a **$41.77 (2.7%) shortfall** for the
  trail this week. That is a one-week observation, not a verdict: the trail exists precisely to
  catch the continuation that did not appear this week. **No change is made or proposed.**

---

## 4. Inversion mix

| ticket | symbol | ADX @ entry | exit | lifecycle $ |
|---|---|---|---|---|
| 2241142804 | EURUSDm | 62.0 | H1_STRUCT_INVALID | **−$152.46** |
| 2254189600 | EURUSDm | 63.3 | H1_STRUCT_INVALID | **+$234.36** |
| 2255416169 | XAGUSDm | 60.1 | H1_STRUCT_INVALID | **+$235.80** |
| 2262889863 | EURUSDm | 70.3 | H1_STRUCT_INVALID | **−$239.36** |
| | | | **total** | **+$78.34** |

Four entries, four structure invalidations, **no trailing-stop exit this week** (week 2 had one at
+$604.10). Two EUR shorts lost (−$152.46, −$239.36), one EUR short won (+$234.36), XAG won
(+$235.80). Net +$78.34 across four entries sized at ≈$670 risk each: the Inversion book was
**flat in aggregate** and contributed 4.8% of the week.

ADX at entry was 60.1–70.3 — the exhaustion filter is doing exactly what it was designed to do
(fire only in high-ADX exhaustion), and the outcomes remain coin-flip at n=4. **No edge read.**

---

## 5. Comparison to weeks 1 and 2

| | Nov 2–7 (wk 1) | Nov 8–14 (wk 2) | **Nov 15–21 (wk 3)** |
|---|---|---|---|
| closes | 11 lifecycles | 4 lifecycles | **14 lifecycles** |
| net | +$1,469.07 | +$574.11 | **+$1,641.24** |
| average / lifecycle | +$133.55 | +$143.53 | **+$117.23** |
| best lifecycle | +$334.24 | +$604.10 | **+$235.80** |
| best as % of net | 22.8% | **105.2%** | **14.4%** |
| Grid / SR | +$1,535.11 (9 cycles) | −$67.76 (1 cycle + 1 kill) | **+$1,562.90 (10 cycles)** |
| Inversion | −$66.04 *(all in the kills)* | +$641.87 | **+$78.34** |
| ADX kills | 2 (−$66.04) | 1 (−$188.10) | **0** |
| `GRID_BE_RECOVERY` | 0 | 0 | **0** |

**Cumulative v1.1 (three weeks): 29 lifecycles, +$3,684.42, average +$127.05.**

Honest read of the comparison:

- Week 3 has the **highest net** and the **most closes**, but the **lowest average per lifecycle**.
  It is bigger because there were 14 of them, not because each one was better.
- It is the **first week whose result does not depend on an outlier**: week 2's net was 105% of one
  ETH trade; week 3's best lifecycle is 14.4% of net, and removing it still leaves +$1,405.44.
- It is the **first kill-free week** — 10/10 grid closes green, no `GRID_KILL_ADX35`. That is a
  good tail outcome, not evidence of edge: the same rule produced −$66.04 and −$188.10 in the
  prior two weeks on one or two trades.
- The three weeks remain **constructionally different activity** (9 / 1 / 10 grid cycles). Three
  weeks of alternating mix is still a sample of one regime.

---

## 6. Recovery sample: still 0 — fourth consecutive week

Every available signal agrees, and two of them are statement-level rather than log-level:

1. **`GRID_BE_RECOVERY` = 0** in the statement's Deals comments and 0 in the log.
2. **`[GRID ADDON RECOVERY]` = 0** — no recovery leg was ever *sized*, so no addon was even
   attempted (2 `[SMART ADDON SKIP]` lines, no `[GRID ADDON BLOCKED]` cap refusals).
3. **M15 state never printed AGAINST**: 79 `[SMART ADDON EVAL]` lines in the log — **77 CHOP,
   2 WITH_TREND, 0 AGAINST**. No AGAINST → no AGAINST B → the recovery path has nothing to fire on.
4. **No same-symbol overlap exists anywhere since 1 Nov.** Checking every position pair in the
   statement, the last overlapping (multi-leg) book closed **27 Oct**; there are **zero** overlaps
   in the whole v1.1 period. Max legs observed = **1**, against a cap of 2.

So the recovery branch of v1.1 remains **untested**, not "passing". **v1.2 stays gated** on
`todo_ledger_shared_2026-11-05.md` P2.11: (a) a multi-leg sample of `GRID_*RECOVERY` +
`GRID_BE_RECOVERY` over **≥ 2 measurement weeks**, and (b) a design freeze doc plus operator
approval. Condition (a) has had **zero** observations in four weeks.

---

## 7. What this week establishes, and what it does not

**Establishes (mechanically):**
- the lone-BASE half@VWAP + trail path is **repeatable at 10 cycles**, 10/10 complete;
- the ADX ≥ 35 kill can go a week without firing while 10 grid cycles close — the tail is not
  structural, it is regime-dependent;
- the 50/50 partial/remainder split holds at scale (50.4% / 49.6%);
- a week can be green without a dominant outlier.

**Does not establish:**
- **any edge.** 10 scrapes of $136–200 are a tight, healthy distribution — and exactly what a
  VWAP scrape *should* look like in a trending-down week for all four symbols. The outlier rule
  from `Super/docs/research_adx_path_edge_2026-11-05.md` stands; no edge is claimed.
- **anything about recovery.** Zero observations in four weeks.
- **regime independence.** All 10 grid shorts won; that is one macro week, not a law. A reversal
  week would have produced a different table, and the 2% fuse was never approached.
- **that the trail adds value over a straight full close at VWAP.** With remainders exiting
  60–61 s later and beating the partial price in only 1 of 10 cycles, a full close at the partial
  price would have earned **+$1,604.67** rather than +$1,562.90 — **+$41.77, or 2.7% of grid P&L**.
  That is noise-sized on one week, but it is the correct null hypothesis for the trail and the
  number any v1.2 trail proposal must beat.

---

## 8. Logging nuance (partial $ + remainder from statement)

This is the reconciliation rule for this and every future week:

- **The statement is the lifecycle authority.** One **Positions** row per position carries the
  total; the **Deals** section carries each half as its own row (`GRID_VWAP_PARTIAL`,
  `GRID_TRAIL_EXIT`). This week both halves were present for all 10 cycles, so **partial $ and
  remainder $ are both statement-derived** — the log is not needed for the split.
- **The bot log is not a lifecycle ledger.** `[SMART BASE PARTIAL]` + `[METRICS] HARVESTED ...
  Exit: GRID_VWAP_PARTIAL` prints the first half; the remainder prints as
  `[GRID_TRAIL_EXIT] KILLED #id` **with no profit field**. E.g. #2257975985: HARVESTED $91.72,
  trail line carries no $. A last-per-ID log dedupe therefore undercounts every partial-heavy
  cycle by exactly the remainder. **Never sum log lines per ticket.**
- **Timestamps are offset by 3 hours.** Log time = statement server time **+ 3 h** (consistent
  with local UTC+5 vs server UTC+2). Verified on all 8 matched entries to within 2 seconds, e.g.
  statement open `16 Nov 12:00:31` ↔ log `16 Nov 15:00:30`; statement close `20 Nov 20:28:15` ↔
  log `20 Nov 23:28:14`. **Join log to statement by ticket id, never by raw timestamp.**
- **The log has coverage gaps this week.** There are multi-hour silences (e.g. 18 Nov 07:00 →
  17:34, 19 Nov 20:06 → 20 Nov 23:00) during which trades were open. One Grid entry line
  (#2257975985) is missing because of the 18 Nov gap; its `Dur: 2:35:24` in the HARVESTED line
  places entry at ~15:00 local = 12:00:11 server, matching the statement. **Treat log event counts
  as a floor, not a census.** The statement closes are complete and are what the scoreboard uses.

Unchanged from prior weeks: **never quote a statement-total delta** as week P&L (the export spans
first close 2026-08-10); quote per-ticket lifecycles.

---

## 9. Dual scoreboard — Nov 15–21

| Book | n | Net | Note |
|---|---|---|---|
| CAB standalone (this) | 14 closes | **+$1,641.24** | 10/10 partial→trail; 0 kills; green without an outlier; recovery still 0 |
| multi_pair | 21 closes | **−$329.79** | broad grind: USTECm −$183.07, USDJPYm −$132.20, EURUSDm −$99.19; best single +$140.80, worst −$89.46 |

*Reconciliation:* the export in hand (`cab_multi_pair/ReportHistory-260714012.xlsx`, same stamp)
sums the same 21 lifecycles to **−$329.60**; the stated book figure is **−$329.79**. The $0.19 gap
is an unexplained export/rounding difference, not investigated further — it changes no
conclusion and neither figure is used as an edge signal.

Books and policies remain separate — **no cross-copy either way**. Both books: **edge not claimed;
outlier rule stands.**

---

## 10. Decision

- **Week Nov 22–28 = FOURTH pure v1.1 measurement week, unchanged.** No code, no redesign, no
  v1.2, no mixed-book ADX exception, no same-direction recovery, no expansion gate live.
- Success metrics identical: `GRID_VWAP_PARTIAL` / `GRID_TRAIL_EXIT` banking, kill tails small,
  `GRID_BE_RECOVERY` when an AGAINST B finally appears.
- **ADX ≥ 35 full-basket kill remains live as coded** — unchanged, no exception.
- **Operational state at week close (21 Nov 13:08):** the book is flat and the last production-log
  line is `20 Nov 23:28:14` (a completed `GRID_TRAIL_EXIT`). The heartbeat file says
  `ONLINE | 2026-11-21 12:36:11`, but **no CAB `cab_watcher` process and no MetaTrader terminal
  are running**, and the log has no line after 20 Nov — i.e. a start at 12:36 left a heartbeat and
  nothing else. **Treat the runner as stopped.** The fourth week begins only when a human starts
  terminal `MetaTrader 5 EXNESS - Copy (2)` and the runner **and sees a fresh
  `[ONLINE]` / `[POLICY]` line land in `cab_watcher_production.log`**. This pass started, stopped
  or restarted nothing.
- v1.2 remains **P2.11 design-only**, gated on a multi-leg sample (≥ 2 weeks) + design freeze +
  approval. Four weeks in, the sample is still **0**.
- No implementation from `smart_recovery_v1_2_design_notes.md`.

Full evidence for this pass: this file + statement stamp 2026.11.21 12:35. Backups of the four
edited docs: `cab/docs/_backups/2026-11-21_w3_close/`.
