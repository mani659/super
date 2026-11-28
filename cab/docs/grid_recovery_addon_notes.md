# Grid Recovery Addon + Breakeven Exit (`grid-recovery-addon`)

**Date:** 17 Oct 2026
**Scope:** CAB standalone only (`cab/`). `cab_multi_pair` and `cab_super` untouched.
**Status:** Live on next run. Grid (magic 9995553) only. Inversion and (disabled) Continuation unchanged.

---

## 1. Why this change

Two facts drove the operator's product decision:

1. **Multi-leg books, not BASE legs, produced the red weeks.** After the gate
   (13 Sep onward) most grid P&L came from BASE-only `GRID_VWAP_TARGET`
   scrapes. The losing weeks were multi-leg books: GBP loss-cap, and the BTC
   ADX kill.
2. **The recorded addons could not recover the BASE leg.** Live addon lots were
   routinely ≈ BASE or smaller. A same-size second leg at a worse price only
   deepens the same-direction exposure — it is "a second BASE with a worse
   entry", not a recovery leg. The book then needed the full 0.5 × H4_ATR
   scrape beyond VWAP (or a kill) to resolve.

So the grid keeps a multi-leg path **only if it is a recovery product**:

- the addon must be sized to cover the BASE open loss path, and
- the basket must exit at **breakeven + costs**, not at a full extraction target.

If that fails in live weeks, the documented fallback is to scrap the addon
entirely and run BASE-only with a clear TP and a probed SL (see §6).

---

## 2. Gates that did **not** change

| Gate | Behaviour |
|---|---|
| `adx >= 30` in `execute_grid_entries()` | No BASE entry, no addon. Addons only exist inside the ADX < 30 branch. |
| `adx > 35` in `manage_grid_positions()` | Full basket kill (`GRID_KILL_ADX35`), checked before any exit target. |
| Retired universe | `RETIRED_SYMBOLS = [GBPUSDm, USDJPYm, EURGBPm]` still blocks new entries in all three `execute_*` paths; `manage_*` still runs on tickets already open. |
| Continuation | `ENABLE_CONTINUATION = False`. Unchanged. |
| Loss caps / portfolio caps / magics | Unchanged. |

Also unchanged: H4-inversion BASE signal, spread filters, H4 bar deduplication,
and the 1 ATR (+0.5 ATR per existing leg) adverse spacing required before an
addon is considered.

---

## 3. Addon sizing (frozen formula)

Implemented in `strat_grid._recovery_addon_lot()`, called from the addon branch of
`execute_grid_entries()` **before** `order_send`.

Inputs at addon trigger time:

- `base_leg` — the **oldest** ticket in the basket (the initial `GRID_BASE`),
  `base_open`, `base_vol`
- `current_price` — ask for a buy basket, bid for a sell basket
- `h4_atr`, `sym_info`
- `unit_lot = calculate_dynamic_lot(sym, h4_atr * ATR_MULT_SL, RISK_PERCENT)` — the
  existing 1 % risk unit (also what the BASE leg was sized from)

Steps:

1. `adverse = base_open - current_price` (buy) / `current_price - base_open` (sell),
   floored at 0. This is the BASE leg's adverse excursion in price.
2. `base_open_loss_$ = adverse / point * point_value * base_vol`, with
   `point_value = trade_tick_value / (trade_tick_size / point)` — the same
   construction the file already uses for `risk_amount`.
3. `cost_buffer_$ = max(GRID_COST_BUFFER_USD_FLOOR, GRID_COST_BUFFER_PCT * base_open_loss_$)`
   → floor **$5**, or **5 %** of the open loss, whichever is larger.
4. `recovery_dist = max(adverse * 0.5, h4_atr * GRID_RECOVERY_DIST_ATR)` with
   `GRID_RECOVERY_DIST_ATR = 0.25` — i.e. assume the price only retraces **half**
   the BASE adverse move (or 0.25 ATR, whichever is larger). Conservative on
   purpose: a slower retrace needs a bigger leg.
5. `need_$ = base_open_loss_$ + cost_buffer_$`
6. `raw_lot = need_$ / max(recovery_dist * per_lot_pnl_per_price, 1e-9)` where
   `per_lot_pnl_per_price = point_value / point`.
7. **Clamp:** `addon_lot = clamp(raw_lot, unit_lot, min(volume_max, GRID_ADDON_MAX_UNITS * unit_lot))`
   with `GRID_ADDON_MAX_UNITS = 2.0`. Floor at 1R so the leg is never token-sized;
   ceiling at 2R so the recovery cannot become an unbounded martingale.
8. Round to `volume_step` / `volume_min`.
9. **Risk cap:** if the projected basket risk of (existing basket + addon) at
   `h4_atr * ATR_MULT_SL` exceeds `MAX_BASKET_RISK_PCT` (3 %) of equity, the addon
   is **BLOCKED**. The cap is never raised to make a recovery leg fit.

Hard leg ceiling: `GRID_MAX_LEGS = 2` — **BASE + one addon**. `len(basket) >= 2`
returns before any sizing or order send, so the old 3–5 layer ladder can no
longer happen. `_calculate_grid_addon_lot()` (1.0x/1.5x/2.0x/2.5x) is retained
for reference but is no longer used for live sizing.

Log line emitted on every addon evaluation:

```
[GRID ADDON RECOVERY] <SYM> base_loss=$.. need=$.. raw_lot=.. final_lot=.. cap_ok=True/False (projected $.. / cap $..)
```

---

## 4. Multi-leg exit: breakeven + costs

In `manage_grid_positions()`, after the ADX > 35 kill switch:

- `len(basket) == 1` → **unchanged**: `target = vwap ± 0.5 * h4_atr` (ADX < 30),
  and the ADX 30–35 escape hatch (`vwap ± 10 points`) still applies.
- `len(basket) >= 2` → the ATR target is **not** used. Instead:

```
basket_profit = sum(p.profit for p in basket)          # broker figure, incl. swap/commission
COST_EXIT_USD = max(GRID_COST_EXIT_USD_FLOOR, GRID_COST_EXIT_PER_LEG_USD * len(basket))
if basket_profit >= COST_EXIT_USD:
    close all legs, reason GRID_BE_RECOVERY
```

with `GRID_COST_EXIT_USD_FLOOR = 5.0` and `GRID_COST_EXIT_PER_LEG_USD = 2.0`
(so a 2-leg book exits at +$5).

A secondary gate covers the odd case where price has already returned to the
basket VWAP but the profit figure is still below the cost line (e.g. swap drag):
if price is at/through VWAP **and** basket P/L >= $0, the book is closed anyway.
Multi-leg books never use the single-leg 0.5 × ATR target — the multi-leg branch
always ends in a close or a hold until ADX > 35 / a loss cap.

Log:

```
[GRID HARVEST] BE+costs exit for <SYM> — basket P/L $.. >= $.. cost line (2 legs, ADX ..)
```

Because the addon is recovery-sized, this threshold is normally reached while
price is still short of VWAP — that is the point: the book converts to cash near
breakeven rather than waiting for a full scrape. Single-leg books keep the old
harvest, so BASE-only behaviour is untouched.

---

## 5. Config constants (`cab/config.py`)

| Constant | Value | Meaning |
|---|---|---|
| `GRID_MAX_LEGS` | 2 | BASE + one recovery addon. |
| `GRID_ADDON_MAX_UNITS` | 2.0 | Addon ceiling as a multiple of the 1 % risk unit. |
| `GRID_RECOVERY_DIST_ATR` | 0.25 | Floor on the assumed recovery distance, in H4 ATR. |
| `GRID_COST_BUFFER_USD_FLOOR` | 5.0 | Minimum cost buffer added to the BASE open loss. |
| `GRID_COST_BUFFER_PCT` | 0.05 | Cost buffer as a fraction of the BASE open loss. |
| `GRID_COST_EXIT_USD_FLOOR` | 5.0 | Minimum basket profit for the multi-leg exit. |
| `GRID_COST_EXIT_PER_LEG_USD` | 2.0 | Extra per-leg buffer on that exit. |

`RETIRED_SYMBOLS`, `ENABLE_CONTINUATION = False`, `RISK_PERCENT`,
`SYMBOL_LOSS_CAP_PCT`, `PORTFOLIO_LOSS_CAP_PCT` are unchanged.

---

## 6. Fallback path if this fails live

If recovery books still lose over the measurement window, the next step is to
**scrap the addon**: BASE-only grid with a clear TP and a probed SL rather than
any form of averaging down.

Probe note for that future SL (post-gate **winner** BASE legs):
median |MAE| ≈ **$133**, mean |MAE| ≈ **$208**. An SL for future BASE sizing
should be set beyond that band, not inside it — i.e. price the stop from the
observed winner excursion, not from the current structural `2.5 × H4_ATR`
notional used for R-multiples.

---

## 7. What this change deliberately does not do

- No Continuation re-enable, no new magics, no pair-list expansion.
- No change to Inversion entry/manage math.
- No change to loss caps, portfolio caps, or the ADX 30/35 gates.
- No change to single-leg BASE entries or their harvest target.
