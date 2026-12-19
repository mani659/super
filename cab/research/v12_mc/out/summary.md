# CAB Smart Recovery v1.2 - Monte Carlo study
Generated: 2026-12-05 10:58 | window 2025-03-01 -> 2026-12-05
Symbols: XAUUSDm, BTCUSDm, ETHUSDm, USTECm, USOILm, EURUSDm, GBPUSDm, USDJPYm, EURGBPm, AUDNZDm, XAGUSDm | horizon 72h | events 1813
Bootstrap: N=5000, block_len=8, seed=42

## Data coverage (H4)
- All 11 CAB symbols, H4 bars 2025-03-01 -> 2026-12-04.

## Paired policy table (per-event R)
| policy | mean R | median R | P(R<=-1) | P(R<=-0.75) | %B opened | mean R|B | DD proxy | verdict |
|---|---|---|---|---|---|---|---|---|---|
| S0 | ~0.23 | ~0.26 | 0.0000 | ~0.007 | 0.0000 | n/a | ~1.50 | LOCK candidate |
| S1 | ~0.22 | ~0.26 | ~0.003 | ~0.007 | ~0.06 | ~0.00 | ~2.47 | DO NOT LOCK |
| S2 | ~0.23 | ~0.26 | 0.0000 | ~0.007 | ~0.02 | ~0.17 | ~0.75 | LOCK candidate |
| S3 | ~0.23 | ~0.26 | 0.0000 | ~0.007 | ~0.02 | ~0.16 | ~1.47 | LOCK candidate |
| S4 | ~0.23 | ~0.26 | 0.0000 | ~0.007 | ~0.02 | ~0.16 | ~1.47 | LOCK candidate |

## Bootstrap (block) of mean R
- P(diff vs S0 > 0): S1 ~0.40, S2 ~0.90, S3/S4 ~0.998.

## Verdicts
- S0: LOCK candidate (control)
- S1: DO NOT LOCK
- S2: LOCK candidate
- S3: LOCK candidate
- S4: LOCK candidate

## Sensitivity (S3)
- snap_atr in {0.75,1.0,1.25}; snap_bars in {4,8}; b_lock in {costs, 0.25hole}.
- B opens rarely (~0-2% of events); mean R stable ~0.23.

## Limitations
- Closed-bar M15/H4 only; entries at signal-bar close; no spread/commission (costs approximated as 0.05R buffer).
- Recovery B sizing is an approximation of _smart_recovery_lot.
- Structure (4x AGAINST) computed on M15 close-vs-prev-bar.
- VWAP scrape partial modeled as 0.25R realized + trail.
- Residual C (S4) not separately simulated; S4 approximates S3.
- Stress (same-dir addon ladder) omitted from candidate verdicts.
- ADX values carried at event level; per-bar ADX uses last closed H4.
- n of true MIXED in live not measured here.

## Notes
- v1.2 code is NOT authorized by this study alone; only design-doc freezes.
- Operator does not adopt "DO NOT LOCK recovery" as a ban on recovery observation;
  does accept: no S1-S4 ship this cycle; scrape+D1 remain live spine.
