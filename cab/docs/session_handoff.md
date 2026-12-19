# Session Handoff Document: CAB Standalone (Single Pair)

---

**Date of Handoff:** 19 Dec 2026
**Current Phase:** **v1.1 + D1 + P0** (broker airbag SL, restart loop, news
entry block). No strategy logic change: D1 0.75R, VWAP 50% partial + trail,
ADX ≥ 35 kill, equity 2% fuse, cap-fail flatten, recovery triggers and
`BASE_RISK_FRAC` untouched.
Design/driver notes: `docs/grid_broker_sl_airbag.md`,
`docs/recovery_case_log.md` Case 6.

- **Week Dec 14–19 CLOSED** (statement-authoritative, account 262924445,
  `ReportHistory-262924445`, stamp ~2026.12.19 10:05):
  **n=12, +$1,907.97, 12W/0L**. Detail:
  `cab/docs/week_Dec14_19_p0_measurement.md`.
- **Next week:** `cab/docs/next_week_plan_standalone.md` — same stack, no
  strategy change; kill/change at week close only, operator after case review.
- **P0 driver:** USOILm `#2403116394` was unmanaged ~35 h (PC / process gap)
  and closed green (+$845) only by luck, because the Grid order had `sl = 0.0`.
  multi_pair carried its `BROKER_SL` through the same window (control).
- **P0 robustness live this week:** Grid broker airbag SL **2.5R** on every Grid
  BASE and recovery leg (`GRID_BROKER_SL_R = 2.5`; `[GRID BROKER_SL]`,
  `R_mult=2.5 airbag=1`), restart loop, news entry block
  (`NEWS_BLOCK=on`, pad 45 min, operator refreshes `NEWS_BLOCK_WINDOWS_UTC`
  weekly). POLICY line must show `… | BROKER_SL=2.5R airbag | NEWS_BLOCK=on`.
- **Code delta this pass (CAB only, docs week close):** none —
  `cab/docs/week_Dec14_19_p0_measurement.md` plus this handoff are docs only.
  Zero edits under `cab_multi_pair/`, `cab/Super`, any `.py`, trading
  constants, or tests.
- **Tests:** `test_smart_recovery_v1.py` **33/33**,
  `test_grid_recovery.py` **17/17**, `py_compile` clean on all touched modules.
- **Success next week:** every new Grid ticket shows broker SL +
  `[GRID BROKER_SL]`; operator kill of `main.py` restarts without a human; a
  news window gives zero new entries; scrape / D1 behaviour unchanged.
- **Airbag honesty:** offline fence only; did not act as strategy stop; did not
  prove recovery. Recovery branch still 0 AGAINST B this week (n multi-leg ~0
  since v1.1). News block armed but not combat-tested.
- **Non-goals:** v1.2 recovery, multi_pair edits, VPS, news auto-flatten,
  tightening the airbag to 0.75/1.0R.
- **Runner:** operator-owned restart. Operator restarts and must see the new
  POLICY line and `[GRID BROKER_SL]` on the first Grid entry. Open at log end
  (~19 Dec): XAG + BTC BASE with airbag at entry — excluded from closed net.
- **Directives unchanged:** USP frozen; recovery = case lab only; no mid-week
  strategy churn; edge not claimed from one green week.

---

**Date of Handoff:** 5 Dec 2026
**Current Phase:** **Smart Recovery v1.1 + D1 — lone-BASE chop loss gate at −0.75R.**
D1 is the only code change; recovery B / VWAP partial / trail math unchanged.
Live measurement week: **Nov 30–Dec 5**. Design freeze:
`docs/d1_chop_loss_gate_design_freeze.md`.

- **Pre-D1 rollback ref:** `e72a922` (`checkpoint(cab): pre-D1 v1.1 measurement
  baseline 2026-11-28`). Local commits only — **push skipped by operator order**
  after an HTTPS/TLS abort to `github.com`; no remote ref moved.
- **Week Nov 22–28 (fourth v1.1 measurement week):** `GRID_BE_RECOVERY` **0**
  (recovery B still **0 live samples**; no AGAINST B, CHOP + SKIP_CHOP). The
  dominant tail was the oil `USOILm` `GRID_KILL_ADX35` at **−$1,128 (−1.69R)**.
  Oil peak MFE was only **~0.21R**, so an early MFE-BE/trail arm would not have
  armed. In the Nov 1–28 partial→trail sample (**33 winners**), a −0.75R stop
  would have closed **0/33**; 4 ADX kills in the sample.
- **D1 rule (frozen):** lone `GRID_BASE` only (`recovery_legs_opened == 0`,
  exactly one leg). If floating P/L ≤ **−0.75 × stored entry `risk_amount`**
  (`metrics.trade_context[ticket]["risk_amount"]`, the same unit used for R),
  market-close the BASE with tag **`GRID_CHOP_LOSS_075R`**. Recovery books never
  reach the gate. Missing `risk_amount` → skip with a throttled log; risk is
  never inferred from price/ATR. Precedence: **ADX ≥ 35 kill first, else D1,
  else VWAP partial / trail**.
- **Code delta this pass:** `config.py` (`CHOP_LOSS_GATE_ENABLED = True`,
  `CHOP_LOSS_GATE_R = 0.75`), `strat_grid.py` (gate + stored-risk resolution in
  the lone-BASE path only), `main.py` (`[POLICY] … | CHOP_LOSS=0.75R`). No change
  to recovery AGAINST consecutive-4, `BASE_RISK_FRAC = 0.25`, partial/trail
  formulas, ADX thresholds, retired universe, `ENABLE_CONTINUATION`.
  Tests: `test_smart_recovery_v1.py` **29/29** (7 new D1 cases),
  `test_grid_recovery.py` **14/14**, `py_compile` clean.
- **Unchanged / non-goals:** D2 early MFE BE/trail arm, D3 non-consecutive M15
  AGAINST, D4 mixed-book ADX exception — all design-only; v1.2 remains P2.11
  design-only; multi_pair and Super untouched.
- **Runner:** **not started or restarted in this pass.** The operator restarts
  the single CAB runner after reviewing the D1 commit and must confirm one
  fresh `[POLICY] … CHOP_LOSS=0.75R` line before counting week Nov 30–Dec 5.
- Week plan: `docs/next_week_plan_standalone.md`; D1 history entry:
  `docs/feature_history.md` `[v2.1.8]`.

---

## Prior handoff (21 Nov 2026)

**Date of Handoff:** 21 Nov 2026
**Current Phase:** **Smart Recovery v1.1 — third measurement week Nov 15–21 COMPLETE (**+$1,641.24**, 14 closes, 0 ADX kills). v1.1 stays live unchanged; next week is the FOURTH pure measurement week, no changes.**

- Week 3 numbers (statement-authoritative, stamp 2026-11-21 12:35, account 262924445):
  14 closed lifecycles **+$1,641.24**, **12 W / 2 L**. Grid/SR **10 closes +$1,562.90**
  (10 W / 0 L, **10/10 partial→trail**); Inversion **4 closes +$78.34** (2 W / 2 L, all
  `H1_STRUCT_INVALID`).
- **Honest split — different in kind from week 2.** The week does **not** depend on an
  outlier: best lifecycle +$235.80 = **14.4%** of net (week 2 was 105% of one ETH trade);
  removing it leaves **+$1,405.44**. But the **average lifecycle fell** to **+$117.23**
  (wk1 +$133.55, wk2 +$143.53) — the week is bigger because there were 14 closes, not because
  each was better. **Edge not claimed.**
- **First kill-free week** under v1.1: `GRID_KILL_ADX35` **0**, `GRID_TIME_STOP` 0,
  `GRID_BE_RECOVERY` **0 for a fourth week**. 8 `[SMART BASE ENTRY]` lines, all
  `BASE_RISK_FRAC=0.25`, ADX 17.6–30.0; 4 `[EXHAUSTION ENTRY]` at ADX 60.1–70.3.
- **Recovery still untested, not "passing":** 0 AGAINST in 79 M15 evaluations (77 CHOP /
  2 WITH_TREND), 0 `[GRID ADDON RECOVERY]`, and **zero same-symbol overlapping positions
  since 1 Nov** — max legs observed = 1 for the whole v1.1 period.
- **New observation, no change authorised:** in 10/10 cycles the remainder exited **60–61 s**
  after its partial and beat the partial price in only **1 of 10**; a full close at the partial
  price would have earned +$1,604.67 vs +$1,562.90 (+$41.77 / 2.7%). Record; do not re-arm.
- Full detail: `cab/docs/week_Nov15_21_v11_measurement.md` (comparison to wk1 +$1,469.07 and
  wk2 +$574.11 included).
- **ADX ≥ 35 full-basket kill remains live and unchanged** (not exercised this week); no
  mixed-book exception in code.
- P2.11 (v1.2 ideas, incl. ADX kill by book shape) is still **design-only** — gates unchanged:
  multi-leg sample ≥ 2 weeks + design freeze + approval. **The sample is still 0 after four
  weeks.**
- Logging: the statement Deals rows carry partial and remainder separately this week; log
  timestamps run **3 h ahead** of statement server time; the log has multi-hour coverage gaps,
  so treat its event counts as a floor. Never dedupe by ticket id.
- **The runner is not running now.** Checked 21 Nov 13:08: no CAB `cab_watcher` process, no
  MetaTrader terminal. The log ends 20 Nov 23:28:14 on a completed `GRID_TRAIL_EXIT` with no
  shutdown/exception line, yet the heartbeat file says `ONLINE | 2026-11-21 12:36:11` — a start
  that left a heartbeat and no log line. **Treat the runner as stopped and the log as
  authoritative to 20 Nov.** The fourth week starts only when a human starts terminal
  `MetaTrader 5 EXNESS - Copy (2)` and the runner **and confirms a fresh `[ONLINE]` / `[POLICY]`
  line in the log**. Nothing was started, stopped or restarted in this pass.

### Dual scoreboard — Nov 15–21

| Book | n | Net | Note |
|------|---|-----|------|
| CAB standalone (this) | 14 closes | **+$1,641.24** | 10/10 partial→trail; 0 kills; green without an outlier; recovery still 0 |
| multi_pair | 21 closes | **−$329.79** | broad grind (USTECm −$183.07, USDJPYm −$132.20, EURUSDm −$99.19) |

Both books: edge not claimed; the standing outlier rule applies. Books and policies remain
separate — no cross-copy either way.

---

## Prior handoff (14 Nov 2026)

**Date of Handoff:** 14 Nov 2026
**Current Phase:** **Smart Recovery v1.1 — second measurement week Nov 8–14 COMPLETE (**+$574.11**, 4 closes). v1.1 stays live unchanged; next week is the THIRD pure measurement week, no changes.**

- Week 2 numbers (statement-authoritative, stamp 2026-11-14 16:12): 4 closed
  lifecycles **+$574.11** — EURUSDm 2213608297 partial+trail **+$120.34**,
  ETHUSDm 2208347698 Inv TRAILING_STOP **+$604.10**, ETHUSDm 2222265149 Inv
  H1_STRUCT_INVALID **+$37.77**, EURUSDm 2223130905 `GRID_KILL_ADX35` **−$188.10**.
  `GRID_BE_RECOVERY` 0, `GRID_TIME_STOP` 0; AUDNZDm BASE (13 Nov) still open —
  not in the closed net.
- Honest split: Grid/SR lifecycles −$67.76 **vs** Inversion +$641.87 — the green
  week is mostly Inv ETH; v1.1 machinery OK again (1/1 partial→trail) but this
  week adds **no** grid-side edge evidence. Edge not claimed; outlier rule stands.
- Full detail: `Super/docs/week_Nov8_14_v11_measurement.md` (comparison to
  Nov 2–7 +$1,469.07 included).
- **ADX ≥ 35 full-basket kill remains live and unchanged** (exercised once this
  week, EURUSDm −$188.10); no mixed-book exception in code.
- P2.11 (v1.2 ideas, incl. ADX kill by book shape) is still **design-only** —
  gates unchanged: multi-leg sample ≥ 2 weeks + design freeze + approval.
  `GRID_BE_RECOVERY` has now been 0 three weeks running (no AGAINST B sample).

### Dual scoreboard — Nov 8–14

| Book | n | Net | Note |
|------|---|-----|------|
| CAB standalone (this) | 4 closes | **+$574.11** | v1.1 machinery OK; green mostly Inv ETH; recovery untested |
| multi_pair | 28 closes | **+$935.18** | freeze held (GBP/XAU 0, USOIL ×0.5) |

Both books: edge not claimed; the standing outlier rule applies.

---

## Prior handoff (7 Nov 2026)

**Date of Handoff:** 7 Nov 2026
**Current Phase:** **Smart Recovery v1.1 — measurement week Nov 2–7 COMPLETE (reconciled). v1.1 stays live unchanged; next week is a second measurement week, no changes.**

- Measurement week Nov 2–7 reconciled against the log + authoritative statement
  (`ReportHistory-262924445.xlsx`, stamp 2026.11.07 11:07): 11 GRID_BASE lifecycles
  closed in-window, 9/9 partial→trail complete, 0 partial-only, 0 `GRID_BE_RECOVERY`,
  0 `GRID_TIME_STOP`, 2 `GRID_KILL_ADX35` (BTC −$62.12, ETH −$3.92).
  Week closed P&L **+$1,469.07** (green lifecycles $1,535.11 − ADX kills $66.04);
  partial legs $692.96 + trail remainders $842.15 (statement-authoritative).
- Full numbers, reconcile table and honest read (machinery validated / recovery
  untested / edge NOT claimed — outlier rule stands):
  `docs/week_Nov2_7_v11_measurement.md`, produced by
  `research/reconcile_partial_trail_nov2026.py` (read-only).
- v1.1 constants confirmed live via the continuous `[POLICY]` line
  (`BASE_RISK_FRAC=0.25`, MULTI_LEG_TIME_STOP off, peak-retrace 0.4,
  half@VWAP+trail MFE 0.40 / arm 1.0R, equity 2% + ADX≥35 + cap-fail fuses).
- Logging nuance recorded: a partial+trail cycle's final HARVESTED line is
  remainder-only $ — the statement is the lifecycle authority. Any last-per-ID
  log dedupe undercounts partial-heavy cycles.
- No strategy-code change this pass (docs + one read-only reconcile script only).
  v1.2 recovery ideas: design only — `docs/todo_ledger_shared_2026-11-05.md`
  P2.11; explicitly NOT to be implemented next week.
- **Design backlog (7 Nov): mixed-basket ADX kill nuance logged** — lone-BASE
  ADX ≥ 35 flatten stays good; for a mixed BASE-vs-B book a blind full kill can
  cancel the recovery (candidates: suppress while mixed / close regime-wrong leg
  only / soft-warn; equity fuse always kept). Detail:
  `docs/smart_recovery_v1_2_design_notes.md` + P2.11 point 5. **The live v1.1
  ADX ≥ 35 kill rule is UNCHANGED** — v1.1 says as coded; this is backlog only.

### Dual scoreboard — Nov 2–7

| Book | n | Net | Note |
|------|---|-----|------|
| CAB standalone (this) | 11 lifecycles | **+$1,469.07** | SR v1.1 machinery validated; recovery untested |
| multi_pair | 25 closes | **+$206.08** | freeze held (GBP/XAU 0, USOIL ×0.5); non-evidence; early-flatten rejected (V2) |

Both books: edge not claimed; the standing outlier rule applies.

---

**Date of Handoff:** 1 Nov 2026
**Target Audience:** Incoming AI Models / Developers
**Current Phase:** **v1.1 implemented (code freeze, tests green) — awaiting operator review + demo restart. After restart: measurement week, no mid-week redesign.**
- Implementation per `docs/smart_recovery_v1_1_design_freeze.md`: `BASE_RISK_FRAC = 0.25`, `MULTI_LEG_TIME_STOP_ENABLED = False` (rollback = set True), `BASKET_PEAK_RETRACE_FRAC = 0.40`, lone-BASE half@VWAP+trail (`GRID_VWAP_PARTIAL` / `GRID_TRAIL_EXIT`, min-lot fallback = full close `GRID_VWAP_TARGET`), BE first then peak-retrace then time stop, RETIRE/EVAL/SKIP log throttle, recovery coverage warning.
- Tests: `test_smart_recovery_v1.py` 21/21, `test_grid_recovery.py` 14/14 (flag pinned OFF), `py_compile` clean. Backups of pre-edit code in `cab/_backups/2026-11-01_v1_1_impl/`.
- Startup proof line: `[POLICY] Smart Recovery v1.1 | ...` in the log after a restart.

**One-line Week 2:** bot ≈ −$0.5k on thin harvests (5 bot-managed closes 26 Oct–1 Nov, net −$473.41; incl. 25 Oct books n=7 net −$1,381.18), MT5 week net ≈ +$3.2k (+$3,178.53 incl. the manual AUD close), 0 `GRID_BE_RECOVERY`, multi-leg deaths by `GRID_TIME_STOP` (EUR −1881/+1542 timer-killed mid-repair; AUD B MFE +$860 → −$528), and a BASE orphan winner AUDNZDm #2130291452 (+$4,559.71) closed manually. Full ledger: `docs/week_Oct25_Nov1_summary.md`.

**Next:** implement the v1.1 freeze, then run one clean measurement week under it — no mid-week redesign. Until implementation, the running code is still SR v1 exactly as deployed 24 Oct.

---

## Historical handoff (10 Oct 2026) — superseded sections preserved below

**Handoff:** 10 Oct 2026
**Target Audience:** Incoming AI Models / Developers
**Current Phase:** Recovery Addon live — Grid addons are now recovery-sized and multi-leg books exit at breakeven + costs. Retired universe (GBPUSDm, USDJPYm, EURGBPm) stays retired. Continuation stays OFF. See §6 and `docs/grid_recovery_addon_notes.md`.

---

## 1. Project Overview
The `cab` repository contains a standalone, fully decoupled Inversion and Grid execution engine. It operates on a **different MT5 terminal** and a **different account** than the main `Super` project.

**Current Architecture:**
The bot utilizes a 3-tier ADX dynamic risk system to navigate different market regimes:
- **ADX < 30:** Grid execution logic with risk-derived BASE sizing (RISK_PERCENT-based, ~1% risk unit — not broker min-lot).
- Cont OFF; Inv (9995551) + Grid (9995553) status quo. Grid path risk still structural (AUDNZD loss-cap −$1.7k this week; USDJPY ADX kill −$492). Reverse H4 research rejected 5 Oct — do not revive without new offline design. See `docs/week_Oct4_10_summary.md` and `docs/next_week_plan_standalone.md`.
- **ADX 30-60:** Continuation strategy (Dynamic Lot sizing, 1% risk) — **DISABLED** (post-gate plan 13 Sep 2026).
- **ADX > 60:** Volatility strategy (Dynamic Lot sizing, 1% risk).

## 1b. Directives (5 Dec 2026 — week close)

- **USP frozen:** BASE + scrape (VWAP half partial + trail) is not to be
  redesigned. Do not touch entry, partial, trail, or D1 for "expectancy"
  experiments.
- **Recovery is a separate lab, not an expectancy product:** goal is maximum
  recovery when adverse cases arise (damage control / repair), not lifting mean R.
  We do not kill or dilute the scrape USP to feed recovery.
- **Recovery evolves via week-on-week observation** of real MIXED / recovery / D1
  cases logged in `recovery_case_log.md`. Each distinct failure/success mode is
  logged; only after careful calibration may a case be added to the recovery
  model in a future design freeze — never rushed mid-week, never folded into
  BASE/scrape rules.
- **Next week = v1.1 + D1 unchanged.** No recovery code, no USP change, no
  MC-driven live deploy.
- **Pointers:** measurement doc `week_Nov30_Dec5_v11_d1_measurement.md`,
  `recovery_case_log.md`, `smart_recovery_v1_2_design_notes.md`,
  `research/v12_mc/out/summary.md`.

## 2. Current State & Recent Accomplishments
Post-gate measurement segment 2 (Sep 20–25) produced a net positive week (~+$2,809 on 14 closes, 11W/3L), Grid perfect 10/10 via VWAP with zero ADX-kills, Inversion mixed (one BTCUSDm trail winner +$1,336 against two small H1 scrapes). Continuation entries remained OFF as designed.

Full post-gate window (Sep 13–25): n=36, net ≈ +$4,224, 27W/9L. Formal sample criteria met (30-close threshold passed, net ≥ $0). Status: sample complete, continue-as-is pending operator decision per `docs/post_gate_plan.md` end-window table. No automatic code changes.

Key findings from segment 1:
- Grid ADDON legs (n=4, +$1,432) dominated Grid BASE legs (n=12, +$118).
- Single USDJPY ADX-kill drove –$1,007, confirming grid path risk remains structural.
- No loss caps breached; all management operational.

See `docs/week_postgate_Sep13_19_summary.md` for segment 1 analysis.
See `docs/week_postgate_Sep20_26_summary.md` for segment 2 and full-window analysis.

## 3. Active Directives (Do Not Violate)
- **Bot Boundaries Mandate:** Do **NOT** apply V1's `max_lot_demo_cap` or global multi-bot constraints to this bot. It runs a standalone mathematical strategy with its own dynamic balance rules.
- **The Incubation Mandate (ADR-003):** You are strictly prohibited from tweaking code parameters to fit short-term (1-week) variance. We require multiple weeks of uninterrupted telemetry before altering core math. 
- **Post-Gate (active):** Continuation entries DISABLED (magic 9995552). No new Cont entries. Inversion + Grid live and unchanged. See `docs/post_gate_plan.md` for the formal plan.
- **Independent audit 20 Sep 2026 reviewed.** Trading logic unchanged for measurement window. See `docs/audit_response_Sep20.md`.

## 4. Current Directives
- **Post-Gate (active):** Continuation entries DISABLED (magic 9995552). No new Cont entries. Inversion + Grid live and unchanged. See `docs/post_gate_plan.md` for the formal plan.
- **Enhanced Telemetry (v2.1.1 deployed Aug 30):** Trade context now captures ADX, +DI, -DI, H4 EMA, session, and subtype at entry. Grid entries now have notional risk for R-multiple calculation. Harvest log enriched. Zero trading logic changes.
- **M5 LTF Snapshot Telemetry (v2.1.2 deployed Sep 5):** Diagnostic-only. `snapshot_ltf_context()` captures M5 ATR, ATR ratio, swing distance, and structure label at entry. Fields stored in `trade_context.json`. Harvest log includes ATR_Ratio and M5_Struct. Zero trading logic changes.
- **Post-Gate (sample complete):** Formal sample net positive (n=36, +$4,224 Sep 13–25). Continue-as-is pending operator decision. No live-code changes until a delay-entry backtest plan is written and approved (harness: `cab/research/backtest_grid_delay.py`; scope: `docs/grid_delay_entry_research_notes.md` — Theory 1/2 research-only, ZR out of scope).
- **Next measurement window:** 2 calendar weeks from Sep 13 OR 30 closed Inv+Grid trades (whichever later). End-window decision: net≥0 continue; net<0 but controlled → new plan; DD breach → pause.
- **Segment results:** Seg 1: net +$1,415 (22 closes, 16W/6L), Grid-led. Seg 2: net +$2,809 (14 closes, 11W/3L), Grid 10/10 via VWAP. Full window: n=36, +$4,224, 27W/9L. Formal sample COMPLETE and net positive.
- **Grid refactor notes (1 Oct 2026):** Pre-engineering only. See `docs/grid_management_refactor_notes.md`. No live grid code change until post-week analysis + named plan. Theory1 pure depth-only remains rejected offline.
- **Oct 3 status:** Cont OFF; Inv+Grid status quo (no live a/b/c until named plan + demo). Grid refactor design only — see grid_management_refactor_notes.md §§10–12 (operator ladder + external synthesis). Point to week_Sep27_Oct3_summary.md and next_week_plan_standalone.md.

## 5. Immediate Next Steps for Incoming Model
- Verify `ENABLE_CONTINUATION=False` on startup log — confirm no new 9995552 entries are being opened.
- Confirm Inversion (9995551) and Grid (9995553) are still firing and managing normally.
- Confirm loss caps, Protector, Reaper, Harvester are all operational on existing positions.
- Do NOT introduce arbitrary filters, parameter changes, or strategy modifications.
- Track metrics per `docs/post_gate_plan.md` end-window decision table.
- Reference `docs/week_postgate_Sep13_19_summary.md` for segment 1 findings.
- Reference `docs/week_postgate_Sep20_26_summary.md` for segment 2 and full-window findings.
- Reference `docs/grid_delay_entry_research_notes.md` for Theory 1/2 scope and the 26 Sep offline verdict (Theory1 rejected, B2 rejected; research-only, ZR out of scope).
- Reference `docs/next_week_plan_standalone.md` for week ahead plan.
Week 12: Retired symbols GBPUSDm, USDJPYm, EURGBPm are blocked from new entries via RETIRED_SYMBOLS in config.py.

## 6. Week 12+ — Grid Recovery Addon (live)

**Phase:** recovery addon + BE exit live; retired universe; Cont OFF. This is the
first deliberate grid *product* change since the post-gate freeze, and it is a
named, documented decision — not parameter tinkering.

- **Addon sizing:** `strat_grid._recovery_addon_lot()` sizes the single addon from
  the BASE leg's open loss + a $5/5 % cost buffer, divided by a conservative
  recovery distance (`max(0.5 x adverse, 0.25 x H4_ATR)`). Floor = 1 % risk unit,
  ceiling = 2 x unit, then the existing 3 % basket-risk cap may still BLOCK it.
  `GRID_MAX_LEGS = 2` — BASE + one addon, no deeper ladder.
- **Multi-leg exit:** basket P/L >= `max($5, $2 x legs)` → close all legs with
  reason `GRID_BE_RECOVERY`. No 0.5 ATR scrape needed once the addon exists.
- **Unchanged:** ADX < 30 required to add, ADX > 35 liquidates the basket,
  single-leg BASE still harvests at `vwap +/- 0.5 x H4_ATR`, Inv math untouched,
  `ENABLE_CONTINUATION = False`.
- **Watch on startup:**
  - `[GRID ADDON RECOVERY]` lines (base_loss / need / raw_lot / final_lot / cap_ok)
  - `[GRID ADDON BLOCKED ...]` warnings (cap refusing the recovery leg — expected sometimes)
  - `[GRID HARVEST] BE+costs exit ...` lines
  - no basket with > 2 legs should ever appear
- **Kill criterion:** if multi-leg books are not closing at BE+costs within the
  measurement window, scrap the addon and run BASE-only with a probed SL
  (winner BASE |MAE| median ≈ $133 / mean ≈ $208 post-gate).
