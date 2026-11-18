# Spec FUNDING — F1: crypto perpetual funding carry, measured as a delta-neutral book

**Frozen:** 2026-11-18, **before any strategy return is computed**. No P&L for this object exists
anywhere in the repo at the time of writing; the only F1 artifact is the feasibility record
(`docs/V2_FUNDING_FEASIBILITY_2026-11-18.md`), which computes coverage and cross-venue agreement
and no return.

**Object:** long spot, short perpetual future, on the same coin, so that the position is
delta-neutral and **collects the funding the venue pays the short side** when funding is positive.
This is candidate **F1** of `docs/V2_REOPENING_BRIEF_2026-11-18.md`.

**Why this object and not a re-tune of a closed family:** the finding that closed every prior book
is that this broker makes longs *pay* 4–9%/yr and never passes positive carry through. Here the
venue publishes the rate and *pays* the short side. It is a different object on a different venue,
and it requires no price forecast, so "the rule is just beta" is answered by construction rather
than argued.

**Trial accounting:** this is **alpha trial 87**. The deflated Sharpe is computed at **N ≥ 86**.
Nothing in this spec may be re-run with a different threshold, size, universe or holding rule to
recover a better number (§7).

---

## 1. Universe and sample

| | |
|---|---|
| instruments | **BTCUSDT**, **ETHUSDT** — Binance spot + USDⓈ-M perpetual |
| sample start | **2019-11-27**, the first day on which **both** funding histories exist |
| sample end | 2026-11-18 (last settled interval) |
| divisor | **fixed at 2**, always. A missing asset under-allocates the book; it is never relevered |

Starting when both series exist is deliberate: BETA1's defect was dividing by the number of
available assets, which silently levered the survivors. That cannot happen here because there is
nothing to be unavailable after the start date.

## 2. The rule, exactly

For each asset, on the **daily** grid (UTC):

- **Funding signal.** At each funding settlement time `t` (00/08/16 UTC), the settled rate `f_t` is
  known. The position decision for the **next** interval uses `f_t` only. No predicted/live
  funding rate is used anywhere; only settled history.
- **Entry.** The asset is held from the interval that begins at `t` if `f_t > 0`.
- **Exit.** The asset is exited at the interval that begins at `t` if `f_t <= 0`.
- The asset is otherwise held unchanged (no daily churn, no signal other than funding sign).
- **Legs.** `+1.0` unit notional spot, `-1.0` unit notional perp, per unit of asset weight. Both
  legs are entered and exited together.
- **Hedge band.** The two legs are re-notionalised back to equal only when the drift between them
  exceeds **5% of the perp notional**; that rebalance is charged as a trade (§3). This is a
  mechanical maintenance rule, fixed in advance, not a signal.
- **Portfolio.** Each asset gets **½ of the book's capital** (fixed divisor 2). Capital per unit of
  perp notional is **1.25×** notional: 1.00 for the spot leg plus a **0.25 margin** on the short
  perp. Returns are stated on that capital.

### 2.1 Why 1.25× capital, and what it does not model

The spot leg must be paid for in full. The short perp needs margin; 0.25 is chosen **a priori** to
sit above any single-day adverse move in these two assets, so that the measured book is not
liquidated by ordinary volatility. It is not a venue-quoted maintenance margin and it does not
model **intraday** mark-price spikes, which are the real liquidation risk in a delta-neutral short
perp. That risk is named here and reported (§6, condition 7) rather than assumed away.

## 3. Costs (all charged; nothing is free)

| item | assumption |
|---|---|
| spot taker fee | **0.10%** of spot notional per side |
| perp taker fee | **0.05%** of perp notional per side |
| slippage | **1 bp** of notional per leg per side |
| round trip, entry + exit | **≈ 0.34%** of notional per round trip (0.17% per side: 0.15% fees + 0.02% slippage, twice) |
| hedge rebalance | same fee+slippage on the **traded** notional only |
| funding | received when short the perp and funding > 0; **paid** if held through a negative interval (only possible on the exit interval's boundary, and charged in full) |

Costs are charged **per round trip**, not per year, so a book that churns pays more. Funding income
accrues **three times per day** (every 8h) on days held.

## 4. Mark-to-market, not a funding-only fantasy

P&L is computed from **actual prices on both legs**, not by assuming the hedge is perfect:

```
pnl_t =  w_spot * r_spot,t  +  w_perp * r_perp,t  +  funding_t  -  cost_t
```

with `w_spot = +0.5/1.25`, `w_perp = -0.5/1.25` per asset and `r` the daily close-to-close return of
that leg. The two price terms nearly cancel; **what survives is the basis change plus funding.**
That is the honest object: if the perp's premium collapses, the short leg loses exactly what a
funding-only calculation would hide. A decomposition is reported separately so the reader can see
funding, basis, fees and slippage as distinct lines and confirm they sum to the portfolio.

Two stated approximations, both unavoidable with daily bars: funding for each 8h interval is
applied to the perp notional **marked at that day's close**, and the hedge band is evaluated once
per day. Neither can manufacture a return; both are fixed before the run.

## 5. Decision conditions (all must pass; fixed now)

1. **It earns.** Net annualised return > 0 **and** the 95% block-bootstrap CI lower bound > 0.
2. **It survives doubled costs.** Condition 1 holds again with every fee and slippage figure
   **×2**. (A carry book whose entire margin is one fee tier is not a product.)
3. **It is not noise.** `t_ind` > 2 on **non-overlapping monthly** observations, and the bootstrap
   CI excludes zero at a block length of **30 calendar days** (funding is autocorrelated; a 1-day
   block would understate the interval).
4. **It survives the multiple-testing bar.** Deflated Sharpe > **0.90** at **N = 87** trials
   (`stats.deflated_sharpe`, per-period scale — trap 5).
5. **Drawdown inside the gate.** Max drawdown > **−25%** of capital at the tested size.
6. **Positive in ≥ 2 of 3 eras**, fixed now: **E1** 2019-11-27 → 2022-06-30, **E2** 2022-07-01 →
   2024-12-31, **E3** 2025-01-01 → 2026-11-18.
7. **Liquidation is not the binding constraint.** Report the worst 1-day adverse perp move while
   short; it must remain below the 25% margin buffer. If it does not, condition 7 fails and the
   finding is that the margin convention, not the carry, is the constraint.
8. **The passive alternative is stated.** This book is delta-neutral, so the honest passive
   alternative is **cash at 0%**, and condition 1 already requires beating it. The report must
   print the gross-funding share of net P&L, so a result carried by a handful of squeeze days is
   visible rather than averaged away.

**Discard condition:** if any of 1–7 fails, F1 is closed as tested. No threshold change, no
ETH-only or BTC-only retry, no "negative funding arm" (that is a different object: short spot /
long perp), no added altcoins, no cross-venue funding arbitrage. Those are new candidates under
the brief's stop rule, and the brief allows no carousel.

## 6. Diagnostics that must be printed (records, not pass/fail)

Required by §5 of the brief and by the gate in the handoff:

- the four-way decomposition (funding, basis, fees, slippage) reconciled to the portfolio;
- per-asset contribution (BTC vs ETH) and the **gross-funding share of net**;
- the three eras, separately;
- the ×2-cost arm;
- the worst 1-day adverse perp move and the margin buffer it consumed;
- the share of days held, and the number of round trips (a carry book with high turnover is a
  different, worse object);
- the same statistics at **½ size**, to show whether the result is size-dependent (it must not be;
  Sharpe is scale-invariant for a linear book, and the number confirms rather than decides).

## 7. What this spec forbids

- Any change to the entry rule, the 5% hedge band, the 1.25× capital, the fee assumptions, the
  universe, the sample start, the era boundaries or the block length **after** seeing a return.
- Reporting any sub-period, single asset, or single era as the result. The result is the tested
  book over the full sample, with condition 6 checked on the pre-fixed eras.
- Calling the outcome an edge. It is a **carry/risk premium** at best, labelled as such, and it is
  beta to the venue's willingness to keep paying shorts.
- Deployment of any kind. This spec authorises **one research run**. The venue is not reachable
  from this account at all (Exness offers no perpetuals); deployment would be a separate venue
  decision for the reviewer, with numbers, after a pass.

## 8. What a pass would and would not mean

A pass would mean: **a delta-neutral book on a venue that actually pays the short side has
positive, cost-surviving, era-stable measured expectation, and it is not beta to the coin.** It
would still not be deployable from this account, and it would still carry exchange, custody and
liquidation risk that the backtest can only bound, not remove.

A fail would mean the same thing it has meant four times now: the cost structure or the premium
itself does not survive contact with fees, and the correct next step is the brief's stop rule —
not a sixth variation of this one.
