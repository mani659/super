# Delay-Entry Backtest — README

Research/backtest harness for CAB Standalone Theories 1 & 2.
**No Zone Recovery. No opposite-side hedge. No live-code changes.**

Run from `cab/` (code imports nothing live — all production math is
vendored as offline ports inside the script):

```
python research/backtest_grid_delay.py [--symbols XAUUSDm,BTCUSDm]
    [--start 2025-03-01] [--end 2026-09-24] [--theory both|grid|inv]
    [--depth 1.0] [--skip-adx 30] [--sensitivity] [--csv-dir PATH]
    [--events PATH] [--out DIR] [--terminal PATH] [--validate]
```

Outputs (default `cab/research/out/`):
`grid_theory1_events.csv`, `inv_delay_events.csv`,
`grid_theory1_sensitivity.csv` (with `--sensitivity`), `summary.md`.

## Production definitions used (read-only ports)

| Item | Prod source | Port |
|---|---|---|
| ADX | `shared_utils.get_adx_directional` (SMA rolling-sum/mean, NOT Wilder) | `adx_series()` — same rolling math on closed bars |
| ATR | `shared_utils.get_atr` (SMA rolling-mean) | `atr_series()` |
| H4 inversion | `shared_utils.check_h4_inversion` (engulf rule on last 2 closed) | `inversion_at()` |
| Grid addon spacing | `strat_grid` layer-1: adverse ≥ 1.0×H4_ATR | depth trigger (0.75/1.0/1.25 sensitivity) |
| Grid exits | `manage_grid_positions`: ADX>35 kill; 30–35 escape; <30 VWAP±0.5ATR | mirrored (escape = exact VWAP; 10pt offset immaterial) |
| Inv exits | `manage_inversion_positions`: REAPER / HARVESTER / H1_STRUCT_INVALID | all three ported exactly (`wick_rejection`, `_h1_against`, `_h1_struct_invalid`) |
| Risk unit | `ATR_MULT_SL = 2.5` | R = P&L / (H4_ATR × 2.5); R_atr also stored |

Why vendored, not imported: `cab/config.py` line 6 has a bare
`XAGUSDm` (NameError on import), so no live module is importable
in this environment. Reported as a live defect; intentionally NOT
fixed here (live file, out of scope).

## Clock / bar rules

- Signals on **CLOSED H4 bars only**. Decision timestamp = signal-bar
  close time. Prod evaluates on data including the forming bar — the
  study is the conservative variant (documented deviation).
- ADX/ATR series are closed-bar SMA series; "as-of" lookups use the
  last H4/H1 bar closed at or before each M15 step.
- Depth/target/kill evaluated on **CLOSED M15 bars**, chronological.
  Per-bar priority: expiry → ADX kill → target → addon (grid);
  REAPER → HARVESTER → STRUCT_INVALID → BE-floor → protector-arm (inv).
- Entries at triggering/decision bar **close** (no spread model).
- B1/B2 checkpoint: first M15 bar with open time ≥ signal+3600s.
  B1 valid iff H4 ADX-asof ≥ 55. B2 adds one frozen rule: that M15
  bar must close in the entry direction.
- Grid ATR/ADX: closed-bar values (prod: forming-bar). Stated again
  because it shifts every threshold slightly conservative.

## Assumptions & limitations (honest list)

1. No spread, commission, slippage, or lot sizing — R multiples only.
2. Theory-1 "VWAP target" is a PROXY: return to `signal_price`
   (buffer 0). No real BASE fill exists, so no true basket VWAP.
3. Inv sim omits PROTECTOR buffer/trailing (BE floor at entry, no
   buffer — slight pessimism on locked winners) and HARVESTER uses
   the ported wick rule on closed M15 bars (prod: live tick).
4. Escape-hatch band (ADX 30–35) targets exact VWAP, not VWAP±10pts.
5. Only the FIRST grid addon is modeled (deeper layers out of scope).
6. Prod also gates entries on spread + (Inv) H4-EMA50; study events
   are a superset — valid for Live-vs-delay comparison, not for
   absolute expectancy claims.
7. DST/server-clock: MT5 server timestamps used as-is.

## CSV input mode (`--csv-dir`)

For runs without MT5. Files `{SYMBOL}_H4.csv`, `{SYMBOL}_M15.csv`,
`{SYMBOL}_H1.csv` with columns `time,open,high,low,close`
(`time` = `YYYY-MM-DD HH:MM:SS`). Bars must be ascending, no gaps
assumed — gaps are NOT interpolated; windows spanning gaps are
measured in wall-clock time (documented per-run in coverage table).

## Production-signal event list (`--events`)

CSV with `symbol,signal_time,direction` (`signal_time` =
`YYYY-MM-DD HH:MM`, direction BULLISH/BEARISH optional). Events
within one H4 bar of a detected signal restrict that theory's set;
ADX regime at signal routes grid (`<30`) vs inv (`>60`); others
are skipped with no row.

## Validation (`--validate`)

Recomputes ADX/ATR/inversion with independent manual loops (no
pandas rolling) on 3 symbols and asserts equality — verifies the
ports, not prod parity (parity holds by construction from the
source cited above).

## Known data gaps

- Broker history depth varies by symbol (see coverage table in
  `summary.md`); early-window events on thin symbols are dropped
  (60-bar minimum per timeframe).
- `cab/config.py` unimportable (bare `XAGUSDm`); symbol list is a
  vendored fallback identical to the intended config content.
