# V2 reopening brief — what may replace the falsified books

**Written:** 2026-11-18. **Authority:** D25 §6. **Status:** research direction set by the
owner-operator; the human is the reviewer.

> **OUTCOME (2026-11-18): F1 was tested once and failed; the stop rule has been applied.**
> Net +2.32%/yr (CI [−1.37, +6.73]), 1/3 eras — but funding itself was +10.23%/yr and the timing
> overlay spent 8.07%/yr, while the passive hedge earned **+9.31%/yr (CI [+6.54, +12.81])**. The
> premium is real, the bot destroys it, and Exness has no perpetuals. F2/F3 need venues this
> account lacks; F4 pays the 4–9%/yr long financing that killed every prior book. **The binding
> constraint is the venue**, exactly as §6 pre-committed. Record: `docs/V2_F1_FUNDING_TEST_2026-11-18.md`;
> decision D26. No further candidate is authorised.

D25 closed deployment on this account because nothing measured clears the gate. It left one door
open: a **different object** — an instrument class or data source this venue does not offer — not
another parameter on a falsified family. This brief names the candidates, ranks them, and freezes
the rules they must meet before any of them is tested.

---

## 1. What is excluded, without discussion

- Any lookback, filter, vol target, cap, universe subset, era split or divisor on the H4, trend,
  carry, W18 or BETA books. Those are falsified; re-running them is the multiple-testing failure
  the whole programme exists to avoid.
- Another event study on the same macro releases (P3/P3B closed event drift and reversal).
- Any "small size to see" on an unvalidated rule.
- Any claim that a candidate is an **edge**. At most it is a risk premium, labelled as such.

## 2. The gate every candidate meets (unchanged from §10 of the handoff)

1. Net > 0 after **real costs** and at **2× those costs**;
2. block-bootstrap CI on the mean excludes zero (block ≥ the horizon's autocorrelation length);
3. `t_ind` > 2 on non-overlapping windows;
4. **DSR > 0.90 at the true trial count** — this becomes **N ≥ 87** for any candidate tested now;
5. MDD inside **−25%** at the tested size;
6. positive in **≥ 2 of 3 eras**;
7. a **frozen spec written before the data is touched**, with a discard condition;
8. if it is long-biased or carry-like: **must beat a volatility-matched passive alternative**,
   otherwise the honest product is the passive alternative, not the rule.

## 3. Candidate inventory

| id | object | where the return comes from | venue | data | cost structure | main tail risk |
|---|---|---|---|---|---|---|
| **F1** | **crypto perpetual funding carry** (delta-neutral: long spot / short perp, positive funding only) | the venue pays the short perp holder the funding rate, 3×/day | crypto perps (Binance/Bybit/OKX) — **not Exness** | free public funding history + spot/perp klines, since 2019 | **receives** carry; pays taker fees and margin | exchange failure; liquidation of the short leg on a spike; funding turns negative |
| F2 | futures term-structure / roll yield (commodities, equity index) | roll from backwardation into spot | futures broker — not Exness | continuous futures, uneven free coverage | receives/pays roll; pays commission | regime flip; storage/limit moves |
| F3 | volatility risk premium (short VIX futures / short vol) | implied > realised variance | futures/options venue — not Exness | CBOE blocked from this machine (expired cert); paid sources | receives premium; pays commission | crashes (Feb 2018, Mar 2020) — convex losses |
| F4 | cross-sectional equity factors (momentum/value/quality) | cross-section of stock CFDs | Exness has stock CFDs | heavy (constituents, fundamentals) | pays financing on longs again | closest to "another pattern search"; weak on "different object" |
| F5 | dividend / earnings event drift | announcement drift | equity venue | heavy | pays financing | same event object as P3/P3B — **rejected without testing** |

## 4. Ranking, and the one being pursued

1. **F1 — crypto perpetual funding carry.** It is pursued first for three reasons, and they are
   structural, not a hunch:
   - **It is the mirror of the finding that killed every prior book.** Here, longs pay 4–9%/yr and
     the broker keeps the positive side; there, the venue *pays* the short side a published rate.
     The binding constraint recorded in §0 of the handoff becomes the source of return.
   - **It needs no price forecast.** The premium is a cash flow, so the failure mode "the signal
     is beta" is answered by construction (delta-neutral), not argued.
   - **It is measurable without an account.** Funding history and prices are public, so the test
     costs nothing and cannot be gamed by a broker's indicative quote.
2. F2 — legitimate, but needs a futures venue and uneven free data; only if F1 fails.
3. F3 — real premium, but the tail is convex and the data is blocked here; only if F1 fails.
4. F4 — different object, but heavy data and the closest to another pattern search; last.
5. F5 — rejected: it is the event object P3B already closed.

**Why F1 is not a re-tune of the closed carry family.** That closure was specific and factual:
*this broker zeroes positive swap and charges negative in full* (§4.5). Perp funding is
two-sided, published per interval, and paid by the exchange to the short side. It is a different
object on a different venue, and it is tested as a new trial (N ≥ 87), not as a second look at
the old one.

## 5. Operational boundary (a fact, not an approval request)

Measuring F1 requires **no account, no capital and no venue relationship** — only public data and
a frozen spec. I can do all of that.

**Deploying** F1 would require a crypto-perpetual venue: onboarding, identity verification, and
capital are the reviewer's to provide; they are not mine to assume and no capital moves before a
spec passes. If F1 passes the measurement, the deployment decision is a venue decision, reported
with numbers; until then it is research only.

## 6. Order of work, and the stop rule

1. **Feasibility first** (`docs/V2_FUNDING_FEASIBILITY_2026-11-18.md`): funding-history coverage,
   interval regularity, cross-venue agreement, spot/perp overlap — **no strategy P&L is computed
   at this stage**, exactly as P3 separated feasibility from the edge test.
2. If feasible: **freeze the test spec** (construction, costs, hedging, margin, decision rules,
   trial count) before touching returns.
3. One run. Record verbatim. Pass or fail against the frozen conditions.
4. **Stop rule:** if F1 fails, F2 and F3 are attempted only if their venue and data exist without
   new capital, and F4 only as a last resort. If all fail, the finding is that **the binding
   constraint is the venue**, and the correct output is no bot on this account — stated as a
   measured conclusion, not as an excuse to keep shopping for objects.

This is deliberately finite: five objects, one order, one frozen test each. No carousel.
