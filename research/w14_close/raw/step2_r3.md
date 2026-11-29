# Step 2 - R3 verdict (Amendment A1 method)
window: closed 2026-10-05 00:00:00 .. 2026-10-23 23:59:59 (weekends incl), last close in file = 2026-10-23 20:57:53

| bot | window | n | mean | iid LB | weekly-block LB (sens) | weeks | verdict |
|---|---|---|---|---|---|---|---|
| CAB | W14 incl | 221 | +0.0191 | -1.0550 | -1.2091 | 3 | FAIL |
| ST | W14 incl | 159 | -1.0215 | -1.8303 | -1.4682 | 3 | FAIL |
| CAB | W12-W13 only | 144 | +1.1903 | -0.3488 | +0.6431 | 2 | FAIL |
| ST | W12-W13 only | 105 | -1.2750 | -2.3441 | -1.8738 | 2 | FAIL |

Black: verbatim nothing changed in method; no symbol cut, no
auto switch-off: per A1(c) record FAILED/PASSED only.

## diff vs research/w14_prep/r3_amended_status.md (fixed-method baseline)
- CAB: n 221 vs 221 (delta +0); mean +0.0191 vs +0.0191 (delta +0.0000); iid_lb -1.0550 vs -1.0550 (delta +0.0000); verdict FAIL
- ST: n 159 vs 159 (delta +0); mean -1.0215 vs -1.0215 (delta +0.0000); iid_lb -1.8303 vs -1.8303 (delta +0.0000); verdict FAIL
(Baseline numbers above are as printed in that file: window ended 2026-10-23 20:57:53, same seed/method.)
