# Delay-Entry Event Study — Summary
Generated: 2026-09-26 11:56 | window 2025-03-01 → 2026-09-26 | symbols: XAUUSDm, BTCUSDm, ETHUSDm, USTECm, USOILm, EURUSDm, GBPUSDm, USDJPYm, EURGBPm, AUDNZDm, XAGUSDm
Params: depth=1.0 skip=30.0 hold_grid=48h hold_inv=12h risk_unit=H4_ATR×2.5

## Data coverage (H4)
- XAUUSDm: 2025-03-02 → 2026-09-25 (2515 H4 bars)
- BTCUSDm: 2025-03-01 → 2026-09-26 (3437 H4 bars)
- ETHUSDm: 2025-03-01 → 2026-09-26 (3437 H4 bars)
- USTECm: 2025-09-21 → 2026-09-25 (1625 H4 bars)
- USOILm: 2025-03-02 → 2026-09-25 (2504 H4 bars)
- EURUSDm: 2025-03-02 → 2026-09-25 (2523 H4 bars)
- GBPUSDm: 2025-03-02 → 2026-09-25 (2523 H4 bars)
- USDJPYm: 2025-03-02 → 2026-09-25 (2523 H4 bars)
- EURGBPm: 2025-03-02 → 2026-09-25 (2523 H4 bars)
- AUDNZDm: 2025-03-02 → 2026-09-25 (2523 H4 bars)
- XAGUSDm: 2025-03-02 → 2026-09-25 (2506 H4 bars)

## A) GRID Theory 1 (depth=1.0 skip=30.0)
Events: 1633
- SKIP_ADX: 490
- SKIP_NO_DEPTH: 357
- ENTER_DEPTH: 786
- ENTER exit ADX_KILL: 150
- ENTER exit VWAP_PROXY: 426
- ENTER exit MAX_HOLD: 210

| metric | Live (BASE[+addon]) | Theory1 (depth-only) |
|---|---|---|
| n | 1633 | 786 |
| mean | 0.0274 | -0.1139 |
| median | 0.2 | 0.2647 |
| p_le_neg1 | 0.0349 | 0.1069 |
| p_gt_0 | 0.7722 | 0.6081 |
| addon_fired (live) | 477 / 1633 | — |

### Sensitivity (depth × skip)
| depth | skip | events | n_enter | kill_rate | vwap_rate | t1_mean_R | live_mean_R |
| 0.75 | 30 | 1633 | 932 | 0.1438 | 0.6352 | -0.0717 | 0.0262 |
| 0.75 | 35 | 1633 | 1002 | 0.1567 | 0.6297 | -0.065 | 0.0266 |
| 1.0 | 30 | 1633 | 786 | 0.1908 | 0.542 | -0.1139 | 0.0274 |
| 1.0 | 35 | 1633 | 845 | 0.2083 | 0.5337 | -0.1044 | 0.0279 |
| 1.25 | 30 | 1633 | 645 | 0.2434 | 0.4465 | -0.1571 | 0.0283 |
| 1.25 | 35 | 1633 | 704 | 0.2685 | 0.4361 | -0.1442 | 0.0296 |

## B) INV ADX>60 delayed entry
Events: 364
- B0 signal: n=364 skipped=0 E[R]=0.003 exits={'MAX_HOLD': 104, 'STRUCT_INVALID': 257, 'REAPER': 2, 'HARVESTER': 1}
- B1 +1h ADX>=55: n=355 skipped=9 E[R]=0.0207 exits={'MAX_HOLD': 95, 'STRUCT_INVALID': 257, 'REAPER': 2, 'HARVESTER': 1}
- B2 +1h + M15 align: n=172 skipped=192 E[R]=-0.0062 exits={'MAX_HOLD': 50, 'STRUCT_INVALID': 120, 'REAPER': 2}
- b1 miss rate on B0 big winners (MFE>=1.5R, n=6): 0/6
- b2 miss rate on B0 big winners (MFE>=1.5R, n=6): 5/6

## Limitations (see README)
- Closed-bar only; no spread/commission; entries at bar closes.
- Theory1 VWAP target is a PROXY (return to signal_price, buffer 0).
- PROTECTOR/trailing omitted in Inv sim (REAPER/HARVESTER/STRUCT ported).
- Escape-hatch band uses exact VWAP (10pt offset immaterial).
