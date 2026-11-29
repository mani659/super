# PRE-REGISTRATION — NP-1 shadow, corrected build

**Frozen:** 2026-11-01 13:05 UTC (wall 16:05) — before any result from this build was read.
**Author:** V2 owner. **Status:** binding for the NP-1 Phase-0 shadow only. No orders.
**Replaces:** the Oct 17–Nov 1 series (`logs/np1_shadow_v0_buggy.csv`), which is void — its
accounting dropped legs whose score left the active set and charged no spread or swap.

---

## 1. What is being measured

A portfolio shadow, not a bot:

- universe: 10 instruments (XAU, XAG, USOIL, BTC, ETH, EURUSD, GBPUSD, USDJPY, EURGBP, AUDNZD);
- signal: sign of the D1 close over 20 / 60 / 120 bars, averaged to a score in {−1, −⅓, 0, +⅓, +1};
- sizing: inverse-vol weights, 10% annualised portfolio vol target, diagonal covariance;
- caps: 1% per-symbol and 3% portfolio heat, both enforced in code since this build;
- rebalance: weekly (`execution.rebalance_weekday = 4`, Friday), first run opens the book;
- costs: one-way spread charged on every open and close; swap accrued daily per leg;
- sizing equity **pinned at $3,600** so the series is comparable across runs and accounts.

Books that at min lot already exceed the 0.5% per-trade cap are excluded by construction
(XAUUSDm 1.28%, XAGUSDm 1.63% of equity per 1-day move at 0.01 lot on this account).

## 2. Start state

| | |
|---|---|
| first valid row | 2026-11-01 13:02:20 (wall UTC+3), NAV **$3,596.17** |
| start equity | $3,600.00 |
| open legs | 6 — ETH −0.18, EURUSD −0.02, GBPUSD −0.02, USDJPY −0.02, EURGBP −0.04, AUDNZD +0.02 |
| costs paid on day 1 | $3.83 (all spread) |
| `start_utc` in `logs/np1_state.json` | pins the window origin |

## 3. Window and sample

- **Window:** 4 complete ISO weeks, **2026-11-02 → 2026-11-27**, evaluated once on **2026-11-29**.
- Any change to universe, lookbacks, vol target, caps, rebalance weekday or cost model
  **resets the clock to the next Monday**. No exceptions, including "small" ones.
- The shadow must have ≥ 1 valid row (`valid=1`, i.e. the same trading server) on ≥ 20 of the
  window's trading days, otherwise the window is void.

## 4. Statistics (fixed now)

Primary:

1. **NAV change** over the window: `nav_last − nav_first`, expressed as % of `sizing_equity`.
2. **Weekly-block bootstrap** on the four weekly NAV returns (ISO weeks), 5,000 resamples,
   seed **20261101**, one-sided 95% **lower bound** of the mean weekly return.

Secondary (reported, not gating):

- realised vs unrealised split; legs opened/closed; total spread and swap paid;
- per-instrument contribution to NAV; ex-top-3 legs;
- max drawdown from peak NAV inside the window.

## 5. Decision rule (pre-registered)

**Gate A — rejection screen, 2026-11-29.**
STOP the NP-1 track iff **either**:

- the 4-week NAV change is ≤ 0 **and** its bootstrap LB ≤ 0; **or**
- total spread + swap paid exceeds the absolute gross P&L (the book is paying more in friction
  than it earns in direction) regardless of net sign.

Otherwise the track continues — a 4-week window can **reject**, it cannot **confirm**.

**Gate B — promotion, earliest 2027-01-24 (12 weeks) and ≥ 120 leg events.**
Promote to a Phase-1 min-lot live proposal only iff **all** hold:

- bootstrap LB of mean weekly NAV return > 0 over the full window;
- net positive with the 3 best legs removed;
- no single instrument contributes more than 50% of net P&L;
- fewer than 3 of the 12 weeks are individually negative by more than 2× the weekly sd.

Failing Gate B keeps the track in shadow. It never justifies a parameter change on its own.

## 6. What this pre-registration forbids

- Re-running the window with a different universe, lookback, or vol target and reporting the
  better one.
- Rescuing a negative result by excluding "bad" instruments after the fact.
- Treating the Oct 17–Nov 1 series as evidence in either direction.
- Placing any order, or promoting to live, on the strength of the shadow alone.

## 7. Known biases, declared now

- **Cost model is conservative on rebalances**: a size change is booked as a full close and
  reopen, so a leg that merely resizes pays two spreads instead of one. This overstates cost.
- The book trades the D1 close price of the run day, not a fill at that price; no slippage.
- Monthly swap is modelled from `swap_long/swap_short` in points at the current rate; swap is
  not constant and can change without notice.
- Spreads are the *trial* account's, which are wider than a live raw account's.
- Prices come from whichever account the terminal is logged into; the server is verified
  (`valid` column) because the two V2/V1 logins share one server and one feed.
