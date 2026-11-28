# Next Week Plan — CAB Standalone
**From:** 1 Nov 2026 (updated 21 Nov 2026 after measurement week 3; prior versions 14 Nov / 7 Nov / 1 Nov / 17 Oct kept below)
**Phase:** **v1.1 LIVE AND UNCHANGED (third measurement week Nov 15–21 done: +$1,641.24 / 14 closes, 0 ADX kills, 10/10 partial→trail). Next week = FOURTH pure measurement week under the same freeze. No mid-week redesign, no code changes.**
The design (`docs/smart_recovery_v1_1_design_freeze.md`) is in code and confirmed live via the
`[POLICY] Smart Recovery v1.1` line: `BASE_RISK_FRAC = 0.25`,
`MULTI_LEG_TIME_STOP_ENABLED = False`, basket peak-retrace 0.40,
lone-BASE 50%-at-VWAP + trail. Week Nov 15–21 scoreboard:
`cab/docs/week_Nov15_21_v11_measurement.md` (v1.1 machinery OK at 10/10 cycles; green
without an outlier, unlike week 2; no kills; recovery still untested —
`GRID_BE_RECOVERY` 0 for a fourth week; edge NOT claimed).

## Week Nov 22–28: fourth pure v1.1 measurement week, unchanged
- Success metrics identical to weeks 1–3:
  - `GRID_VWAP_PARTIAL` / `GRID_TRAIL_EXIT` banking on lone BASE
    (wk1 9/9 complete, wk2 1/1, **wk3 10/10**; partial/remainder split 50.4/49.6%).
  - Kill tails stay small (`GRID_KILL_ADX35`; wk1 −$66.04 on 2 kills,
    wk2 −$188.10 on 1 kill, **wk3 0 kills** — watch whether a >$150 single kill
    returns after a clean week; one clean week is not a reduced tail).
  - `GRID_BE_RECOVERY` when an AGAINST B finally appears (**0 four weeks running**,
    0 AGAINST in 79 M15 evaluations, 0 same-symbol overlaps since 1 Nov;
    the recovery path remains untested until then).
  - Watch the trail's contribution: wk3 remainders exited 60–61 s after the partial
    and beat the partial price in only 1 of 10 cycles (+$41.77 / 2.7% give-up vs a
    full close at VWAP). Record it; **do not change the arming rule this week.**
- **No lower-TF expansion. No fluid-ADX live. No v1.2 implementation**
  (v1.2 is design-only, see `docs/todo_ledger_shared_2026-11-05.md` P2.11 and
  `docs/smart_recovery_v1_2_design_notes.md`).
- **No change to the ADX ≥ 35 kill behaviour this week** — including no
  mixed-book exception in code; the live v1.1 kill is unchanged.
- P&L accounting: quote per-ticket lifecycles from the statement; the statement
  Positions row is the lifecycle total and the Deals rows carry the partial and
  remainder separately. The runner logs a partial line (partial-$) and may log the
  trail exit without a second profit line (remainder from the statement only) —
  statement is the lifecycle authority, and log timestamps run 3 h ahead of
  statement server time. Never quote statement-total deltas.


## Frozen design (v1.1) — call it after implementation
- Throttle `[RETIRE]` / `[SMART ADDON SKIP]` / CHOP logs: per symbol per state change or per H4 bar.
- `BASE_RISK_FRAC = 0.25` (of 3% basket budget; was ~0.45).
- Lone BASE: close 50% at VWAP touch, trail the rest (`BE + cost buffer` or `peak − 0.40 × peak MFE`); if VWAP never touched but MFE ≥ 1.0R, trail full remaining size.
- Basket (BASE + recovery legs): primary `GRID_BE_RECOVERY` (BE + costs); secondary `GRID_BASKET_PEAK_RETRACE` (40% retrace from peak basket MFE).
- Multi-leg time stop: OFF (`MULTI_LEG_TIME_STOP_ENABLED = False`) or 120h max — no-swap account.
- Keep: 2% equity fuse, ADX ≥ 35 kill, cap-fail flatten, AGAINST-only M15 recovery B, retired universe, Cont OFF.

## Live until implement — no silent code change in this doc pass
- What runs if the bot is up right now is **still Smart Recovery v1** exactly as coded on 24 Oct (`SMART_RECOVERY_V1 = True`). This doc pass changed no `.py` file and no config default.
- After implement: **one clean measurement week under the v1.1 freeze rules** — no mid-week redesign; features from §D/§E of the freeze doc are the scoreboard (trail path banked above VWAP, `GRID_BE_RECOVERY`/`GRID_BASKET_PEAK_RETRACE` present or time-stop dominance reduced, no basket loss > ~2% equity, readable logs).
- Dual scoreboard vs `multi_pair` still compared at week close; books and policies remain separate (no cross-copy either way).

## Prior plan (17 Oct 2026) — historical, for reference

## Rules
- Only change in flight: the grid recovery addon + BE exit (`docs/grid_recovery_addon_notes.md`). Everything else frozen.
- Cont entries stay OFF (`ENABLE_CONTINUATION = False`).
- Retired symbols stay retired: GBPUSDm, USDJPYm, EURGBPm — no new entries; `manage_*` still runs on open tickets.
- No reverse H4, no Theory1 live, no new magics, no ZR, no further parameter edits mid-week.

## Book
- Magic 9995551 (Inv) + 9995553 (Grid) only.
- Grid: `GRID_MAX_LEGS = 2`; addons only while H4 ADX < 30; ADX > 35 still kills the basket.
- Single-leg grid BASE behaviour unchanged: harvest at VWAP ± 0.5 × H4_ATR.

## Metrics
- Recovery books vs BASE-only: n, net, W/L, avg hold time.
- Addon evaluation outcomes: `[GRID ADDON RECOVERY]` count, `cap_ok=False` count (blocked addons), `final_lot / unit` ratio distribution.
- Exit mix: `GRID_BE_RECOVERY` vs `GRID_VWAP_TARGET` vs `GRID_KILL_ADX35` vs loss caps.
- Multi-leg worst-case: max legs observed (must never exceed 2), max basket floating loss before BE exit, any book that skipped the BE exit and hit a kill/loss cap.
- Net Inv+Grid; rolling post-gate net since 13 Sep.

## Success
- No basket ever exceeds 2 legs.
- Multi-leg books exit at BE + costs (`GRID_BE_RECOVERY`) rather than by kill/loss cap.
- No uncapped size: every addon lot within `[1R unit, 2R unit]` and under the 3 % basket-risk cap.
- Clean measurement week, no mid-week strategy edits.

## Kill criterion (scrap the addon)
If, over the next measurement window, multi-leg books **do not** close at
BE+costs — i.e. recovery addons keep ending in `GRID_KILL_ADX35`, loss caps, or
losses materially worse than the matching BASE-only legs — then the addon is
removed: grid runs BASE-only with a clear TP and a probed SL.

Probe reference (post-gate winner BASE legs): |MAE| median ≈ **$133**, mean ≈ $208.

## Research (paper only)
- `grid_management_refactor_notes.md` — design only.
- Reverse inversion harness: REJECTED (n≈1932, NET E[R]≈−0.64) — no further live path.
- Probed-SL sizing for BASE-only fallback — paper study, no live path until the kill criterion trips.
