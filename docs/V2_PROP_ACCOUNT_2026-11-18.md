# Can the funding carry be run inside a funded (prop) account?

**Date:** 2026-11-18
**Status:** answered — **not suitable**, for a structural reason that no rule change at any firm can fix.
**Trials:** unchanged at **87**. This document tests a *venue*, not a strategy. `prop_account_math.py`
is a feasibility calculation on data already cached for F1; it introduces no new rule and no new return.

---

## 0. The answer in one paragraph

A funded account is capital *without a spot leg*. The carry is a spot leg plus a perp leg. Every
route that tries to join them is either impossible on the venue (no spot market), forbidden by the
terms (cross-venue hedging, spot trading in a futures challenge), or — if you drop the spot leg and
run the short perp naked, which is the only structure a prop account can actually hold — measured
here at a **75–83% annual breach rate at every size, with an expected value of −$999 per $999
evaluation**. The rules are not the obstacle. The measured carry passes all of them without a single
breach. The obstacle is the missing instrument, which is the same obstacle D26 already named.

---

## 1. What the strategy needs, stated as a shopping list

| Requirement | Why | Source |
|---|---|---|
| A **long spot** leg | the hedge that makes the position delta-neutral | SPECS_FUNDING §2 |
| A **short perp** leg on the same underlier | the leg that receives funding | SPECS_FUNDING §2 |
| Both legs in **one capital pool** | otherwise the short is naked and it is a different trade | this doc §4 |
| Held for **months**, not days | +3.1/+3.7 bp/day on notional; anything shorter is fees | D26 |
| Sizing **C = 1.25 × N** per leg | measured; 0.8× notional on capital | D26 §1 |

The fourth and fifth rows are why the account must be *boring*: the strategy earns ~9.3%/yr and its
entire risk control is "do not touch it".

## 2. What a funded account is, stated the same way

| Property | Reality | Consequence here |
|---|---|---|
| Capital | **simulated**; you keep a contractual split (typically 80%) of simulated profit | you are renting a return, not owning it |
| Instruments | derivatives only — CFDs, or perps on Hyperliquid/Bybit/BloFin | **no spot leg exists** |
| Exit | breach of a static drawdown or a daily loss limit is **permanent**; fee is not refunded | the account can be closed by a single day |
| Cost | one-off evaluation fee ($999 for $100k at Propr Classic 1-Step) | a certain cost against a rule-limited stream |
| Rules | change often; the firm's own rulebook is the only source of truth | citations below are dated snapshots |

The two lists do not intersect. That is the whole finding, and the rest of this document is the
attempt to force an intersection anyway, because "it doesn't fit" is not an argument until each fit
has been tried.

## 3. Four ways to join them, and what happens to each

### 3.1 Carry inside one prop account — impossible

Requires a spot market on the prop venue. Crypto perp prop accounts do not have one, and the firms
that connect to a **real exchange** are the most explicit about it. HyroTrader, whose accounts run on
the trader's own Bybit or BloFin demo keys, lists under *Prohibited Actions*:

> "Spot trading, USDC perpetuals, COIN-M futures and options … Combining spot and margin trading
> within the same account"

and separately, "Trading spot in a futures-based challenge" may result in account failure. That is
the exact structure of the carry, banned by name, at the one firm whose architecture would otherwise
permit it.

**Result: dead at the instrument level.**

### 3.2 Spot on my exchange + short perp on the prop account — forbidden

This is the arrangement that would work economically, and it is the single most universally
prohibited practice in the industry, because it converts the evaluation into account selection: the
prop side wins or loses against your own book.

- **FTMO** reaches beyond its own walls: opposite positions "coordinated across connected accounts,
  accounts held with other providers, or accounts in the Program Group" are manipulation.
- **Propr** (Hyperliquid) lists "hedging across your own accounts or against an outside exchange" as
  grounds for termination.
- **Lucid Trading** prohibits hedging "between different firms or funded platforms".
- **Top One** extends the ban to accounts at other brokers; **AquaFutures**, **Boxcar** likewise.
- Of 17 futures firms checked on 2026-11-09, **16 prohibit cross-account hedging**; the exception
  (Imperial Trader Funding) is a futures firm with no crypto.

Enforcement is at payout review, and the penalty is a terminated account and forfeited profit. This
is not a grey area to be optimised; it is the rule the industry is most built to detect.

**Result: dead by terms, and the terms are the product.**

### 3.3 Same-account hedge at a CFD firm that allows hedging — the sign inverts

Some firms genuinely allow a long and a short on the same instrument inside one account: Breakout
(hedge mode on by default), Blueberry Funded, and FTMO (same-account opposite positions are carved
out of its manipulation rule). On paper that is a delta-neutral position on a funded account.

Two things kill it.

1. **A crypto CFD's short leg does not receive exchange funding.** It pays the broker's swap. IG
   quotes the short BTC rate at −4%/yr; OANDA at −25% + SOFR; a survey of CFD pricing puts a short
   BTC/USD at −8% to −15%/yr, and notes that "CFD brokers frequently charge negative financing on
   both long and short positions to extract dealer margin." The +11.6%/yr that the short perp
   *receives* becomes a *charge*.
2. **The long leg also pays**, at −15% to −28%/yr for crypto CFDs.

So the same-account CFD hedge is not a weakened version of the carry. It is the carry with the
premium reversed and a fee added on both legs.

**Result: dead by sign. The instrument that pays on the exchange charges at the CFD firm.**

### 3.4 Naked short perp on a perp prop — permitted, and measured here

Drop the spot leg and the structure fits every rule. This is the only version a prop account can
hold, so it is the one that had to be measured rather than dismissed.

It is **not** the object in SPECS_FUNDING. It is a short-volatility position that collects funding
while carrying full upside price risk, and D26 already showed the funding regime it depends on
earned **−6.8%/yr in E3**.

`research/alpha/prop_account_math.py` walks every rolling 252-day window of BTCUSDT and ETHUSDT
daily data (2019-09 → 2026-11) under **Propr Classic 1-Step**: 6% static drawdown, 3% daily loss
measured on equity, 10% target, 80% split, $999 fee on $100k. Exposure is notional ÷ capital. Both
stages — evaluation, then a funded year — are simulated on the same rule set.

| Structure | Exposure | Annual breach | Eval pass | Median days to +10% | **EV per $999 eval** |
|---|---|---|---|---|---|
| carry (spot+perp) | 0.80× (tested sizing, interpolated) | **0.0%** | 16–23% | ~170 | **≈ +$4,000** |
| carry | 2.00× | **0.0%** | 54% | 116 | +$11,503 |
| naked short | 0.25× | **75.3%** | 21.6% | 86 | **−$1,009** |
| naked short | 0.50× | 77.9% | 22.1% | 28 | −$999 |
| naked short | 1.00× | 80.3% | 19.7% | 7 | −$999 |
| naked short | 2.00× | 75.8% | 24.2% | 3 | −$999 |

(ETH is the same shape: naked breach 72.7–82.9%, EV −$999 to −$1,000 at every size.)

The EV is −$999 — the whole fee — because the funded stage does not pay. Of the evaluations that
pass at 0.25×, **2.5% (BTC) and 0.6% (ETH)** of the following funded years survive; at 1.00×,
**0 of 409 and 0 of 407**. The reason is not bad luck. Passing the evaluation *selects* the
high-funding, high-volatility regime, and the year after that regime is the year the short perp gets
run over.

Note what the same table says about the rules: **the carry never breaches, at any size, ever.** A
prop account would be a perfectly good home for this position if the position could exist there.

### 3.5 Why not just use less size?

Because the daily loss limit is not a drawdown limit. At 0.25× notional, a 12% up-day breaches the
3% daily rule; BTC had such a day on **0.27%** of days and ETH on **1.06%**, and over 252 days that
is close to a coin-flip. The breach rate is flat at 75–83% from 0.25× to 2.00× because as size
falls, the funding falls with it and the *time* to accumulate a breach grows. There is no exposure
at which the naked short is both safe and paid.

| Exposure | BTC days hitting 3% daily | BTC days hitting 6% static | ETH days hitting 3% daily | ETH days hitting 6% static |
|---|---|---|---|---|
| 0.25× | 0.27% | 0.00% | 1.06% | 0.12% |
| 0.50× | 3.46% | 0.27% | 6.91% | 1.06% |
| 1.00× | 12.14% | 3.46% | 18.05% | 6.91% |
| 2.00× | 23.79% | 12.14% | 30.06% | 18.05% |

## 4. The arithmetic of the fee, without any model

The gross carry is ~9–11%/yr of notional. You keep 80%. To recover the $999 evaluation fee you must
earn **$1,249 gross**, which at 1.00× notional is about **1.6 months** of survival, and at 0.25× is
about **6 months**. The measured probability of a naked short surviving six months is well under
half, and surviving twelve is ~20%. The fee is certain; the stream is not.

For contrast, on your **own** capital the same position needs no fee, pays 100% not to 80%, has no
termination clause, and cannot be voided at payout review. At the tested sizing it earns
**+9.31%/yr** (CI [+6.54, +12.81]) with a **−1.28%** maximum drawdown. The prop account converts
that into **7.45%/yr** with a termination clause, in exchange for capital the strategy does not
need: $10,000 of your own money already runs $8,000 of notional, which is the whole position.

**The prop account supplies the input we do not need and withholds the input we cannot substitute.**

## 5. What would have to be true for a funded account to work

Stated so this can be re-checked when the market changes, rather than re-argued:

1. one firm offers **spot and perp on the same underlier inside a single funded account**; and
2. its terms permit a **delta-neutral position held for months** (no "spot in a futures challenge"
   clause, no arbitrage clause applied to carry); and
3. the swap/funding passthrough is at or near the exchange rate, **not** a dealer markup; and
4. the split and fee leave a net return above simply holding the position on owned capital.

No firm among those checked meets (1). HyroTrader is the closest architecture and bans (1) by name.
Propr meets (2), (3) and (4) and cannot meet (1), because Hyperliquid prop accounts are perp-only.
The condition is not "find a friendlier firm"; it is "find a spot market inside a prop account",
which no program in this survey has.

## 6. Decision

**D27 — funded accounts are not a venue for this strategy.** Recorded as **not suitable**, with the
reason quantified rather than asserted:

1. The carry requires a spot leg. Funded accounts are derivatives-only; the one firm that connects
   to a real exchange bans spot trading and bans combining spot and margin in the same account.
2. Putting the spot leg at another venue is cross-firm hedging, prohibited at 16 of 17 futures firms
   checked, at FTMO across "accounts held with other providers", and at Propr "against an outside
   exchange". It is enforced at payout, not at entry.
3. On a CFD prop account the short leg **pays** swap instead of receiving funding (−4% to −15%/yr
   quoted), so the construction inverts.
4. The only permitted structure, a naked short perp, breaches a 6% static drawdown in **75–83%** of
   years at **every** exposure from 0.25× to 2.00×, and returns **−$999 per $999 evaluation** on
   BTC and ETH. Of passing evaluations, 2.5% / 0.6% of funded years survive at 0.25×; none at 1.00×.
5. The rules are not the binding constraint and never were. The carry passes every prop risk rule
   with a **0.0%** breach rate at 2.0× notional. The binding constraint is the **missing instrument**,
   which is the same conclusion as D26: *the venue is the constraint.*

**No capital moves. Nothing is deployed. No evaluation is purchased.** Trials remain **87**.

## 7. What this does not say

- It does not say funded accounts are a bad product. For a discretionary directional trader with no
  capital they are a rational way to rent leverage. It says they are the wrong venue for a
  delta-neutral carry, because they sell leverage and the carry does not need leverage.
- It does not reopen the directional overlay. The overlay was measured at **−6.99%/yr** against
  passive (D26); renting an account to run it more cheaply does not change its sign.
- It does not claim the breach figures are exact. They use **daily closes**; intraday highs breach
  earlier and more often, so the true rate is **higher** than 75–83%, not lower. The EV model also
  requires a full funded year before payout, which is conservative — on-demand payouts would recover
  part of the gross carry before a breach. Even crediting the entire gross carry over a median
  account life of a few weeks, the stream is a few hundred dollars against a $999 fee. Harvesting
  does not turn the sign.
- The rule citations were read through search results and comparison sites on **2026-11-18**, not
  from each firm's live rulebook. They change often. The direction of every finding is robust to
  that (a firm would have to *add* a spot market, not just relax a clause), but no single citation
  here should be quoted as current without re-reading the firm's own page.

---

## Sources (read 2026-11-18)

- HyroTrader, *Trading Rules* and *Prohibited Trading Actions* — spot trading and combining spot and
  margin prohibited; arbitrage, hedging across accounts, martingale prohibited.
- Propr, *Trading Rules and Evaluation* (rulebook v1.0.x) — Classic 1-Step $100k: $999, 10% target,
  3% daily, 6% static, 5× BTC/ETH, 80% split, no time limit, no consistency rule; funding is
  Hyperliquid hourly at cost with no markup; hedging "against an outside exchange" terminates.
- HyroTrader, *Crypto Arbitrage Trading* — describes the carry and the trailing-drawdown trap;
  notes the capital scale ($333k for $100/day at 0.01%/8h).
- TradeCloner, *Prop Firm Hedging Rules Across Accounts* (checked 2026-11-09) — 16 of 17 futures
  firms prohibit cross-account hedging; cross-firm and "other brokers" extensions named.
- SelectPropFirms, *Hedging Rules* (2026-09-29) — same-account hedging allowed at Breakout, Blueberry
  Funded; FTMO prohibits hedging "used to spread profit without risk"; cross-account banned wherever
  addressed.
- Propvator, *Is Hedging Allowed at FTMO?* (2026-07-24) — same-account carve-out; cross-provider and
  Program Group prohibition.
- IG, *Cryptocurrencies CFD product details* — short BTC −4%/yr; OANDA, *Financing Costs* — short
  −25% + SOFR; BrokerScope, *Crypto CFDs vs Perpetual Futures* — shorts −8% to −15%/yr, both legs
  frequently charged.
- Propfirmbook, *Futures Prop Firms That Allow Hedging* — Lucid, Top One, Apex, AquaFutures wording.
- perpdexguide, *Hyperliquid Prop Firms* (2026-09-29) — Propr rulebook summary, published 15.4%
  pass rate, unregulated status.
