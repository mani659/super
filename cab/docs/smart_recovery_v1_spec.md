# CAB Smart Recovery v1 — Design Freeze

**Date:** 24 Oct 2026  
**Scope:** `cab/` standalone Grid only  
**Status:** New demo hypothesis. `SMART_RECOVERY_V1` selects this path; setting it to `False` preserves the preceding same-direction grid recovery path.

## Product rule

BASE remains the H4 inversion scrape. Recovery legs are damage control only: they follow confirmed M15 state against the original BASE thesis and aim to close the full basket at breakeven plus costs. Same-direction recovery is disabled in v1.

## Frozen behavior

### BASE (A)

- Keep the existing H4 inversion signal, spread gate, active/retired symbol handling, and H4 ADX entry gate. Do not open a new BASE at ADX `>= 30`.
- Size the BASE from `BASE_RISK_FRAC × MAX_BASKET_RISK_PCT × equity`; defaults are `0.45 × 3%` of equity. Round down to broker volume steps. If minimum volume exceeds that budget, skip the BASE.
- While BASE is the only open leg, retain its existing VWAP ± `0.5 × H4_ATR` scrape target.
- The basket equity fuse also applies to BASE-only baskets.

### State check and B

- Evaluate only at the current Grid adverse spacing: one H4 ATR from the BASE entry. Do not add a new distance filter.
- Use the last four **completed** M15 bars (`AGAINST_RUN_N = 4`), fetched without the forming candle.
- For BASE BUY, AGAINST is four consecutive closes below the prior candle low; WITH is four consecutive closes above the prior candle high. For BASE SELL, reverse those comparisons. Otherwise classify CHOP.
- AGAINST opens B opposite BASE. WITH and CHOP open nothing. ADX is not an additional B gate; B is allowed while H4 ADX `< 35`.
- Log state, run count, timeframe, bar times, direction, and basket P/L at every evaluation.

### C

- With B open, a confirmed WITH state means the market has flipped back toward BASE and B is wrong. Close B fully first and record its realized result.
- Recalculate cumulative cycle P/L from realized closed legs plus all remaining open legs. If cycle P/L already meets the BE + cost line, close the remaining basket.
- Otherwise, if the basket remains within its risk budget and fewer than three total entries (A/B/C) have been opened, size C opposite B. In v1 C is not a partial close of BASE.
- If the C size cannot fit the cap, flatten the remaining basket with `GRID_CAP_FAIL_FLATTEN`. If the broker rejects a sized recovery order, flatten the remaining basket with `GRID_RECOVERY_SEND_FAIL_FLATTEN` rather than leave BASE without the planned recovery path.

The freeze uses realized B P/L in C sizing. This is required for the BE objective: ignoring B’s realized result after closing it would size C against the wrong basket hole. MT5 close-deal history replaces the provisional floating estimate when available; until then the state file retains the close-time estimate.

### Recovery sizing and cap

For B, `loss_to_cover` is BASE’s current floating loss. For C, it is the remaining cumulative basket deficit after B is closed.

```text
cost_buffer = max($5, 5% × loss_to_cover)
need = loss_to_cover + cost_buffer
recovery_dist = max(0.5 × abs(BASE open - current price), 0.25 × H4 ATR)
raw_lot = need / (recovery_dist × $ value per price unit per lot)
remaining_budget = 3% × BASE-entry equity - gross notional risk of open legs
```

Gross notional risk uses current `H4_ATR × ATR_MULT_SL` for each open leg. The new lot is rounded down to the broker volume step and limited by broker volume maximum and remaining basket budget. It opens only if the resulting size can cover at least 50% of `need` over `recovery_dist`; otherwise the whole remaining basket closes with `GRID_CAP_FAIL_FLATTEN`. No token leg is opened.

The notional cap is a sizing bound, not a broker-side stop. Grid positions still have no order SL. The separate basket equity fuse below is the realized loss boundary.

### Management and exits

Precedence for every open smart basket:

1. Cumulative basket loss reaches the fuse: close all, `GRID_EQUITY_STOP`.
2. H4 ADX `>= 35`: close all, `GRID_KILL_ADX35`, even if the recovery leg is green.
3. First recovery leg has been open for 24 hours: close all, `GRID_TIME_STOP`.
4. Cumulative basket P/L reaches `max($5, $2 × total entries opened)`: close all, `GRID_BE_RECOVERY`.
5. If only BASE remains, retain the BASE VWAP scrape path while the equity/time fuses remain active.

The equity fuse is `2% × equity captured at BASE entry` and includes realized closed-leg P/L plus current `profit + swap` (and commission/fee fields when MT5 exposes them). A close in progress is retried on later cycles if any position close fails.

### Restart and compatibility

- Lifecycle state is atomically persisted under `cab/logs/cab_state_smart_recovery.json`, including BASE-entry equity, recovery entry count, first recovery time, and realized closed-leg P/L.
- Pre-v1 open `GRID_ADDON` baskets are not converted into A/B/C mid-flight; they remain in a compatibility management path and receive no new smart recovery leg.
- `SMART_RECOVERY_V1 = False` calls the prior implementation unchanged.

## Example sizing

Assume equity `$10,000`, H4 ATR `0.002`, point value `$1/point/lot`, BASE BUY `0.27` lots, and current price `0.002` below BASE. The 3% basket budget is `$300`; BASE uses 45% (`$135`) of it. At a `0.005` notional stop distance, BASE risk is `$135`.

BASE floating loss is `$54`; the buffer is `$5`; need is `$59`. Recovery distance is `0.001`, so raw B size is `0.59` lots. BASE already uses `$135` of the `$300` risk cap, leaving `$165`, or `0.33` lots at the same stop distance. That capped B covers `$33` of the `$59` need (`56%`), so B is allowed. It opens SELL, opposite the BASE BUY.

## Verification

Offline stub-MT5 checks are in `cab/test_smart_recovery_v1.py`. The older legacy checks remain in `cab/test_grid_recovery.py` and run with `SMART_RECOVERY_V1=False`.
