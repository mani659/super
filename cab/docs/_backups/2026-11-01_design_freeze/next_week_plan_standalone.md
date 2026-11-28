# Next Week Plan — CAB Standalone
**From:** 17 Oct 2026
**Phase:** Grid Recovery Addon live (BASE + one recovery addon, BE+costs exit). Retired universe. Cont OFF.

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
