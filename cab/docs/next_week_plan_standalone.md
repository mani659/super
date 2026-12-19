# Next Week Plan — CAB Standalone
**From:** 19 Dec 2026 (prior versions 5 Dec / 28 Nov / 21 Nov / 14 Nov / 7 Nov / 1 Nov / 17 Oct kept below)
**Phase:** **v1.1 + D1 + P0 robustness continues** (broker airbag SL, restart
loop, news entry block). Week Dec 14–19 closed statement-authoritative
**n=12, +$1,907.97, 12W/0L**; see
`cab/docs/week_Dec14_19_p0_measurement.md`. No strategy logic change: D1
0.75R, VWAP 50% partial + trail (MFE 0.40, arm 1.0R), ADX ≥ 35 kill, equity 2%
fuse, cap-fail flatten, recovery triggers and `BASE_RISK_FRAC` are all
unchanged. **Not a pure freeze.**
D1 design freeze: `docs/d1_chop_loss_gate_design_freeze.md`.
Airbag note: `docs/grid_broker_sl_airbag.md`.

## Week ~Dec 20–26 (current) — v1.1 + D1 + P0 robustness continues

- **Live engine unchanged.** Stack carried over from Dec 14–19 measurement week.
- **P0 items (live, unchanged):**
  - Grid broker airbag SL **2.5R** on every BASE and recovery leg
    (`GRID_BROKER_SL_R = 2.5`; airbag only, never 0.75/1.0R).
  - `start_bot.bat` restart loop → `cab_restart.log` (ISO timestamp + exit code),
    10 s restart, 60 s backoff after 3 rapid exits. One console only.
  - News entry block (`NEWS_BLOCK_ENABLED = True`, pad 45 min). Operator refreshes
    `NEWS_BLOCK_WINDOWS_UTC` weekly from the official calendar. No new entries
    inside a window; open trades are not flattened.
- **Success:**
  - Every new Grid ticket shows a broker SL + `[GRID BROKER_SL]` in the terminal.
  - Kill `python main.py` once → the loop restarts it without a human, and
    `cab_restart.log` has a line with the exit code.
  - Inside a news window → zero new entries, `[NEWS_BLOCK]` log lines only; expect
    `[NEWS_BLOCK]` if a signal coincides with a window.
  - Scrape / D1 behaviour byte-identical (same tags, same counts profile).
- **Watch:**
  - Scrape tags healthy; max lone-BASE loss not materially worse than ~−0.75R
    if D1 fires.
  - Any MIXED / `GRID_BE_RECOVERY` / D1 fire / airbag hit → append to
    `recovery_case_log.md`.
- **Non-goals:** v1.2 recovery (range / zone / opposite-B live), multi_pair
  edits or copy, VPS, news auto-flatten of open trades, tightening the airbag to
  0.75/1.0R, D1 threshold or partial/trail constant changes, mid-week param
  edits, edge claims from one green week.
- **Kill / change:** week close only, operator after case review.

## Week Dec 6–12 (previous week) — v1.1 + D1 measurement continues

- **Live engine unchanged:** Smart Recovery v1.1 + D1 (`CHOP_LOSS=0.75R`).
  POLICY line must still show `CHOP_LOSS=0.75R` on runner start.
- **No recovery code**, no USP change, no MC-driven live deploy.
- **Success / watch:**
  - D1 count & $ (`GRID_CHOP_LOSS_075R`).
  - Max lone-BASE loss (target: no lone-BASE close materially worse than ~−0.75R).
  - Scrape count (`GRID_VWAP_PARTIAL` / `GRID_TRAIL_EXIT`).
  - Any new MIXED / `GRID_BE_RECOVERY` → append to `recovery_case_log.md`.
  - ADX ≥ 35 kills count & $.
- **Kill / change only at week close** by operator after case review.
- **Non-goals:** no B lock, snap filter, residual C, lot multipliers; no D1
  threshold / `BASE_RISK_FRAC` / partial-trail constant changes; no multi_pair
  docs unless asked.

## Week Nov 22–28 record (fourth v1.1 measurement week)
- `GRID_BE_RECOVERY` **0** — recovery B still has **0 live samples**; no AGAINST
  B printed (CHOP + SKIP_CHOP), so the recovery path remains untested, not passing.
- Dominant tail: oil `USOILm` `GRID_KILL_ADX35` **−$1,128 (−1.69R)**. Oil's peak
  MFE was only **~0.21R**, so an early MFE-BE/trail arm would not have armed.
- Nov 1–28 GRID partial→trail sample: **33 winners; a −0.75R stop would have
  closed 0/33**. D1 targets the ADX-kill tail, not the scrape cohort.
- 4 ADX kills in that sample; the oil kill was the dominant one.
- Full D1 evidence and rule: `docs/d1_chop_loss_gate_design_freeze.md`.

## Live build (Nov 30–Dec 5)

| Item | Setting |
|------|---------|
| Retired (no new entries) | GBPUSDm, USDJPYm, EURGBPm — `manage_*` still runs |
| Active universe | EURUSDm, AUDNZDm, USOILm, BTCUSDm, ETHUSDm, XAGUSDm |
| BASE risk | `BASE_RISK_FRAC = 0.25` of the 3% basket budget |
| Lone-BASE exit | 50% at VWAP (`GRID_VWAP_PARTIAL`) + trail remainder (unchanged) |
| **D1 chop gate** | **lone BASE floating ≤ −0.75 × stored entry risk → full close, `GRID_CHOP_LOSS_075R`** |
| Recovery B | consecutive-4 M15 AGAINST only (unchanged) |
| Basket exit | `GRID_BE_RECOVERY` / `GRID_BASKET_PEAK_RETRACE` (unchanged) |
| Fuses | equity 2% + ADX ≥ 35 kill + cap-fail flatten (unchanged; **ADX first, else D1**) |
| Continuation | OFF (`ENABLE_CONTINUATION = False`) |
| Grid/Smart Recovery from multi_pair | **Not** copied either way |

Startup proof (must appear on restart):

```
[POLICY] Smart Recovery v1.1 | BASE_RISK_FRAC=0.25 | MULTI_LEG_TIME_STOP_ENABLED=False | BASKET_PEAK_RETRACE_FRAC=0.4 | LONE_BASE half@VWAP 50% + trail (MFE 0.40, arm 1.0R) | fuses: equity 2% + ADX>=35 + cap-fail flatten | CHOP_LOSS=0.75R | BROKER_SL=2.5R airbag | NEWS_BLOCK=on
```

D1 scope: only the lone-BASE path (`recovery_legs_opened == 0`, exactly one
`GRID_BASE` leg). Recovery books never reach the gate. If the stored
`risk_amount` is missing, D1 skips with a throttled log — risk is never inferred
from price/ATR.

## Scoreboard to track
- `GRID_CHOP_LOSS_075R` count; for each: symbol, floating $, entry risk $, R,
  hold time, and whether the ADX kill would have fired in the same cycle.
- **Max Grid loss R** (success: no lone-BASE close materially worse than ~−0.75R).
- Scrape cohort: partial→trail count and net; confirm D1 did not cut winners
  (0/33 in the Nov 1–28 sample).
- `GRID_KILL_ADX35`: count, $, R (W4: oil −$1,128 / −1.69R was the tail).
- `GRID_BE_RECOVERY` count (still 0 live samples; recovery remains untested).
- Post-gate running net since 13 Sep.

## Success / kill (week Nov 30–Dec 5)
- **Success:** no lone-BASE close materially worse than ~−0.75R; scrape cohort
  still green; D1 never fires on a recovery book.
- **Kill patch:** clear evidence D1 stops paths that would have scraped (revisit
  the threshold) or an implementation defect. Revisit at week close only.

## Non-goals (this week)
- **D2** early MFE BE/trail arm; **D3** non-consecutive M15 AGAINST; **D4**
  mixed-book ADX exception — all design-only.
- v1.2 implementation (P2.11 is design-only, gates unchanged).
- Copying multi_pair policy into CAB or vice versa; books stay separate.
- Lower-TF expansion, fluid-ADX live, new magics, ZR.
- No mid-week parameter edits, no re-tuning on a single trade.

## Frozen v1.1 design (unchanged, for reference)
- Throttle `[RETIRE]` / `[SMART ADDON SKIP]` / CHOP logs: per symbol per state
  change or per H4 bar.
- `BASE_RISK_FRAC = 0.25` (of 3% basket budget; was ~0.45).
- Lone BASE: close 50% at VWAP touch, trail the rest (`BE + cost buffer` or
  `peak − 0.40 × peak MFE`); if VWAP never touched but MFE ≥ 1.0R, trail full
  remaining size.
- Basket (BASE + recovery legs): primary `GRID_BE_RECOVERY` (BE + costs);
  secondary `GRID_BASKET_PEAK_RETRACE` (40% retrace from peak basket MFE).
- Multi-leg time stop: OFF (`MULTI_LEG_TIME_STOP_ENABLED = False`) — no-swap
  account.
- Keep: 2% equity fuse, ADX ≥ 35 kill, cap-fail flatten, AGAINST-only M15
  recovery B, retired universe, Cont OFF.

## P&L accounting rule
Quote per-ticket lifecycles from the statement; the statement Positions row is
the lifecycle total and the Deals rows carry the partial and remainder
separately. The runner logs a partial line (partial-$) and may log the trail exit
without a second profit line (remainder from the statement only) — statement is
the lifecycle authority, and log timestamps run **+3 h** ahead of statement
server time. Never quote statement-total deltas.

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
