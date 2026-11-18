# F1 funding carry — **FAILS** (4 of 7 conditions), and the benchmark explains exactly why

**Spec:** `research/alpha/SPECS_FUNDING.md`, frozen at **`e61ca58`** before any return was computed
(two amendments after the freeze, both dated and disclosed: §1.1 daily discretisation, §5.8 the
gate's passive-carry benchmark). **Code:** `research/alpha/funding_product.py`. **Run:** 2026-11-18.
Research only — no account, no capital, no MT5, no order. Alpha trial **87**.

**Answer: the timing rule does not earn.** Net **+2.32%/yr**, 95% CI **[−1.37%, +6.73%]**,
`t_ind` **1.21**, positive in **1 of 3 eras**. Four conditions fail.

**But the premium is real, and the run isolates what destroys it.** The same hedge held
continuously — no on/off overlay — earns **+9.31%/yr (CI [+6.54%, +12.81%], t_ind 6.06, MDD
−1.28%)**. The rule minus the passive hold is **−6.99%/yr, CI [−8.43%, −5.53%]**: the timing
overlay *costs* seven points a year. The tradable object is a **passive carry position**, not a
bot — and this account cannot reach it, because Exness has no perpetuals.

---

## 1. What was tested

Long spot / short perp on BTCUSDT and ETHUSDT (Binance), equal notional per leg, delta-neutral by
construction, collecting the funding the venue pays the short side. Capital **1.25×** perp notional
(1.00 spot + 0.25 margin), fixed **/2** divisor, sample **2019-11-27 → 2026-11-18** (starts when
both funding histories exist). Fees 0.10% spot + 0.05% perp per side, 1 bp slippage per leg per
side (**0.34% per round trip**), hedge re-notionalised when a leg drifts 5%. Rule: hold only
when the **last settled** funding rate (16:00 UTC, day `d-1`) is positive. All frozen before the
run; both legs marked to market from actual closes, so basis risk is in the P&L rather than
assumed away.

## 2. Result (verbatim)

```
F1 FUNDING CARRY | SPECS_FUNDING.md frozen e61ca58 | run once, 2026-11-18
delta-neutral: +1 spot / -1 perp per unit notional; capital 1.25x notional

0. CONSTRUCTION CHECK (the check BETA1 did not have)
  BTCUSDT: held 2,206/2,549 days (86.5%), 662 round-trip trades, mean gross 2.00x notional (max 2.47x), worst 1d adverse perp move 16.37%
  ETHUSDT: held 2,196/2,549 days (86.2%), 875 round-trip trades, mean gross 2.00x notional (max 2.53x), worst 1d adverse perp move 20.94%

1. WHAT IT EARNS (full sample, net of fees, slippage and funding)
  funding carry (BTC+ETH)    n=2549 SR=+1.60 [-1.07,+4.16] t=+4.22 ret=  +2.32%/yr vol= 1.46% mdd=-18.77% DSR=0.97
                             95% CI on mean [-1.37%, +6.73%] | t_ind(monthly)=+1.21 on 85 months

2. DECOMPOSITION (annualised, %/yr; must reconcile to the total)
  funding received        +10.23
  basis / price            +0.16
  fees                     +7.12
  slippage                 +0.95
  net                      +2.32
  reconciliation: |sum(components) - portfolio| = 0.00e+00 %/yr
  funding as a share of net: 440.4%

3. PER ASSET (annual contribution, %/yr)
  BTCUSDT      +1.10   (funding +4.72, basis +0.09, cost +3.71)
  ETHUSDT      +1.22   (funding +5.51, basis +0.07, cost +4.36)

4. ERAS (net, %/yr) - condition 6
  E1 2019-11-27..2022-06-30: n= 947  net=+11.79%/yr
  E2 2022-07-01..2024-12-31: n= 915  net= -0.65%/yr
  E3 2025-01-01..2026-11-18: n= 687  net= -6.76%/yr

5. COST AND SIZE (condition 2 and the size diagnostic)
  2x fees and slippage       n=2549 SR=-2.85 [-5.47,-0.09] t=-7.53 ret=  -5.75%/yr vol= 2.02% mdd=-49.31% DSR=0.00
                             95% CI on mean [-10.69%, -0.19%] | t_ind(monthly)=-2.10 on 85 months
  half size: ret  +1.16%/yr, MDD -9.87% (SR +1.60; scale-invariant by construction)

6. TAIL (condition 7)
  worst 1-day adverse perp move while short: 20.94% of notional
  margin buffer: 0.25 = 25% of notional

7. THE BENCHMARK THE GATE REQUIRES (carry-like: passive = same hedge, no timing)
  passive carry (always on)  n=2549 SR=+7.94 [+6.21,+9.75] t=+20.98 ret=  +9.31%/yr vol= 1.17% mdd= -1.28% DSR=1.00
                             95% CI on mean [+6.54%, +12.81%] | t_ind(monthly)=+6.06 on 85 months
  rule - passive: -6.99%/yr, CI [-8.43%, -5.53%]
  the rule's only possible value is its timing overlay; this line is that value

====================================================================================================
8. DECISION (conditions 1-7, SPECS_FUNDING section 5)
  [FAIL] 1 earns: net>0 and CI low>0                        net=+2.32%/yr CI_low=-1.37%
  [FAIL] 2 survives 2x fees+slippage                        net(2x)=-5.75%/yr CI_low=-10.69%
  [FAIL] 3 t_ind > 2 on non-overlapping months              t_ind=+1.21 on 85 months
  [PASS] 4 DSR > 0.90 at N=87                               DSR=0.97
  [PASS] 5 MDD inside -25%                                  MDD=-18.77%
  [FAIL] 6 positive in >= 2 of 3 eras                       1/3
  [PASS] 7 worst adverse perp move < margin                 20.94% vs 25%

VERDICT: F1 FAILS - 4 condition(s) failed: 1 earns: net>0 and CI low>0, 2 survives 2x fees+slippage, 3 t_ind > 2 on non-overlapping months, 6 positive in >= 2 of 3 eras
F1 is closed as tested. No retry with a different threshold, size, universe,
negative-funding arm or venue. See SPECS_FUNDING section 5 discard rule.
```

## 3. What the decomposition says (the part that matters)

| line | %/yr |
|---|---|
| funding received | **+10.23** |
| basis / price | +0.16 |
| fees | −7.12 |
| slippage | −0.95 |
| **net** | **+2.32** |

The carry is not small: **+10.2%/yr on capital**, ≈ +12.8%/yr on notional, exactly the rate the
feasibility document predicted from the raw funding (+3.1/+3.7 bp/day). What kills it is
**turnover**: the rule flips on and off roughly 50 times a year per asset because a single negative
16:00 settlement closes the book and a positive one reopens it, and each flip pays **0.34%** round
trip. Fees plus slippage take **−8.07%/yr** against +10.2%/yr of carry.

The passive arm pays almost no cost (it enters once) and keeps the premium, including the days it
pays negative funding: **+9.31%/yr**. So the measured value of the *timing* — the only thing a bot
would add — is **−6.99%/yr, CI [−8.43%, −5.53%]**. That is not a marginal loss; it is the whole
premium minus two points.

`funding / net = 440%` is the honest way to read the rule: net is so thin that funding is four
times it, and the sign of net is carried by cost noise.

## 4. Two implementation defects, found and fixed **before this number was recorded**

The programme's rule is that a defect in the measuring instrument is fixed and disclosed, not
tuned away (that is why BETA1b exists). Both of these were found by inspection and neither figure
was published; they are recorded so the run is auditable.

1. **Leverage creep.** The first version rebalanced only when the two legs' **net delta** drifted
   >5% — which is ~0 even when *both* legs have grown. Exposure reached **8.16×** notional
   (mean 2.17×) against a fixed 1.25× capital base, overstating funding by ≈2×. Fixed: each leg is
   re-notionalised at 5% drift, and returns are divided by **capital actually deployed that day**.
   This lowered the return; it did not raise it.
2. **Sign error in the net.** Fees and slippage were summed as positive contributions, which made
   *doubling* costs *raise* the reported return (+18.46 → +26.53%/yr). Fixed: net = funding +
   basis − fees − slippage. This is the check that caught it: a cost stress that improves the
   result is never a real result.

Both corrections are in `SPECS_FUNDING.md` §4.1 and the code, timestamped before the recorded run.
The final number above is the one the frozen conditions were applied to.

## 5. Decision (D26)

1. **F1 fails as specified. Closed as tested.** Conditions 1, 2, 3 and 6 fail; 4, 5 and 7 pass.
   No threshold, band, size, universe, era, negative-funding arm or venue retry — that is the
   discard rule written before the run, and it binds.
2. **The benchmark result is recorded as the finding, not as a consolation.** The carry premium is
   **real and measurable**: +9.31%/yr, CI [+6.54, +12.81], 85 non-overlapping months, t_ind 6.06,
   MDD −1.28% at 1.25× capital. It is a **risk premium paid by leveraged longs to whoever takes the
   other side**, and it is not beta to the coin because the position is delta-neutral.
3. **The product is a position, not a bot.** The timing overlay — the only part a bot could add —
   loses 7 points/yr with a CI that excludes zero. Any implementation of F1 should be *hold the
   hedge and collect*, which needs no strategy code and no runner.
4. **It is not deployable here, and this is a venue fact, not a research gap.** Exness offers no
   perpetual futures; the object does not exist on this account. Deployment would require a crypto
   perp venue — onboarding, identity verification and capital are the reviewer's, per the brief
   §5 — and that decision is now a **venue decision with numbers**, not a research question.
5. **Trial accounting: alpha trials are now 87, closed.** This was the 87th comparison; DSR was
   computed at N=87. Nothing is promoted from this test; the passive number is a benchmark, not a
   validated rule, and it carries risk this backtest cannot measure (see §6).
6. **The brief's stop rule now applies.** F2 (futures roll yield) and F3 (volatility risk premium)
   require a futures or options venue this account does not have; neither is reachable without new
   capital and a new venue relationship. F4 (cross-sectional equity factors) is reachable here but
   pays the same 4–9%/yr long financing that killed every prior book. **The honest conclusion is
   the one the brief pre-committed to: the binding constraint is the venue.**

## 6. What the +9.31%/yr does **not** include

Stated plainly, because a 7.94 Sharpe invites exactly the wrong reading:

- **Counterparty and custody risk.** The book's return is an exchange's promise. FTX is the
  precedent: a delta-neutral carry book on FTX was worth zero, not −9%/yr.
- **Liquidation risk on the short leg.** The worst daily adverse move was **20.94%** (ETH) against
  a 25% buffer — and that is *daily closes*; intraday mark-price spikes are larger. A 25% margin
  is barely adequate; a real venue's maintenance margin would liquidate earlier.
- **The daily volatility is not the risk.** 1.17% annualised vol is the volatility *conditional on
  the exchange working*. The distribution has no exchange-failure branch, which is why the Sharpe
  is not comparable to an equity Sharpe.
- **Funding regime risk.** E1 (2019–2022) paid ≈+12%/yr on the rule; 2022 onward collapsed to
  ≈−0.7 to −6.8%/yr. The premium is a regime, not a constant. The passive arm survives the whole
  sample only because it also collects during the good years.

## 7. What would change the conclusion

Not a different threshold on this data. The measured facts are: the premium is real, the timing
overlay destroys it, and the account cannot reach the instrument. The only paths that change the
answer are **outside** this dataset — a venue that pays shorts and that the reviewer is willing to
fund, or an instrument class this account lacks. Both are venue decisions, and both are the
reviewer's to make. Nothing is armed; the account stays flat at $99,999.99.
