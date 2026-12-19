# Competition Week (Nov 30 – Dec 5 2026) Summary — CAB Multi-Pair

**Classification:** documentation / observation only. **No code, config, pause-list or
risk-multiplier change this pass.** Window ran the retained Competition W6 policy:
GBPUSDm + XAUUSDm paused, USOILm + USTECm + EURGBPm at ×0.5, everything else
frozen.

**Window / authority:** `cab_multi_pair/cab_performance_ledger.csv`, CloseTime in
`[2026-11-30, 2026-12-06)`. Ledger re-sum is authoritative for this pass
(statement cross-check via `ReportHistory-260714012` if available). Ledger numbers
below.

## Scoreboard

| metric | value |
|---|---|
| n (closes) | **42** |
| Net | **+$175.02** |
| Win rate | **59.5%** (25W / 17L) |
| BE_Hit True | 22 trades, net **+$662.18** |
| BE_Hit False | 20 trades, net **−$487.16** |
| Post-gate running net (since 13 Sep) | **+$1,101.27** (n=456) |

### Exit mix

| exit | n | net $ |
|---|---|---|
| BROKER_SL | 9 | **−381.78** |
| BROKER_TP | 11 | +319.16 |
| H1_STRUCT_BREACH | 18 | +303.11 |
| OPP_H4_SIGNAL | 4 | −65.47 |

## By-symbol

| symbol | n | net $ |
|---|---|---|
| XAGUSDm | 4 | **+152.15** |
| EURUSDm | 3 | +148.10 |
| ETHUSDm | 9 | +129.17 |
| USOILm | 6 | +43.20 |
| BTCUSDm | 3 | +30.38 |
| EURGBPm | 5 | −9.51 |
| USDJPYm | 3 | −49.76 |
| USTECm | 5 | −100.17 |
| AUDNZDm | 4 | **−168.54** |

AUDNZDm was the week's drag (−$168.54, 4 closes, all BE_False). USTECm was the
second drag (−$100.17, 5 closes). USDJPYm mild (−$49.76). Helps came from XAGUSDm
(+152.15), EURUSDm (+148.10) and ETHUSDm (+129.17). USOILm 6 closes ≈ +$43 (vols
0.02–0.04).

## Policy held

- **GBPUSDm / XAUUSDm: 0 closes — pause held.**
- **USOILm ×0.5:** 6 closes, vols 0.02–0.04, avg entry risk $43.86, net +$43.20.
- **USTECm ×0.5:** 5 closes, vols 0.11–0.14, avg entry risk $40.60, net −$100.17.
- **EURGBPm ×0.5:** 5 closes, vols 0.20–0.43, avg entry risk $45.27, net −$9.51.
- No mid-week pause, no re-size, no new half-risk names.

## Honest read

- **Small green week, not edge.** n=42, net +$175.02 — positive but modest. BE
  management still carries: 22 BE_True closes earned +$662.18 while 20 BE_False
  closes cost −$487.16. Entry accuracy (59.5%) did not decide the sign on its own.
- **BE_False + BROKER_SL = structural bleed.** 9 BROKER_SL rows cost −$381.78
  (all at/near −1.00R or ≈−0.50R); 20 BE_False closes cost −$487.16. The manage
  side (BE not arming, then full stop) is the recurring loss shape, same as prior
  weeks.
- **Edge is not claimed.** Single-week green under the same alternating-sign
  policy noise (W1 −$358 / W2 +$435 / W3 +$206 / W4 +$935 / W5 −$330 /
  W6 −$257 / now +$175) is not a new baseline. The standing outlier rule applies.
- **AUDNZDm and USTECm watch:** AUDNZDm −$168.54 is the week's worst symbol and a
  candidate for the end-of-week pause review (chronic BE_False drag). USTECm −$100.17
  at half size is a second watch item.
- **Dual book line (same calendar):** CAB standalone same window ≈ **+$1,504**
  (~18 closes) under its own book (v1.1 / D1). multi_pair does **not** respond by
  copying CAB — different book, different policy, different universe.

## Decision — retain Competition W6 policy (through next weekend close)

**No code change.** Owner decision, recorded 6 Dec 2026: retain W6 policy for the
next week. Win criteria for this book are contained BE_False bleed, held pause
discipline, and improved symbol-level drag — not weekly $ vs CAB.

**Unchanged:** `PAUSED_SYMBOLS = ["GBPUSDm", "XAUUSDm"]`;
`RISK_MULTIPLIER = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`; entry signal,
SL distance, BE/LOCK manage, spread gate, RISK_OFF filter, loss caps, magic and
order-request shape.

**References:** `docs/next_week_plan_multipair.md`, `docs/session_handoff.md`,
`docs/feature_history.md`.
