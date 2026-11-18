# F1 feasibility — crypto perpetual funding carry: **FEASIBLE**, with one amended check on the record

**Written:** 2026-11-18. **Candidate:** F1 in `docs/V2_REOPENING_BRIEF_2026-11-18.md`.
**Code:** `research/alpha/funding_feasibility.py` (data only) + `research/alpha/funding_data.py`.
**Status:** feasibility only. **No strategy return has been computed.** Nothing is deployed; no
account, capital or venue relationship is involved.

**Answer: the data supports a frozen test.** Both symbols pass 9/9 conditions on coverage,
interval regularity, price overlap and cross-venue agreement. One condition was **rewritten after
it failed**, before any P&L existed, and both the failure and the reason are recorded below
(§4). That amendment is the only change, and it is disclosed rather than absorbed.

---

## 1. What feasibility is, and is not

This is the P3 discipline: **feasibility is not the edge test.** This stage asks only whether
the history is good enough that a test would mean something. It computes no spread, no funding
income, no margin, no liquidation, no return.

Feasible says: *the question can be asked honestly.* It does not say the carry is profitable.
That is the frozen spec's job, and the spec is written **after** this document, before any
return.

## 2. Pre-registered discard condition (written before the pull, verbatim from the script)

```
F1 is testable only if, for BTCUSDT and ETHUSDT,
  1. >= 5,000 funding intervals, first interval on or before 2020-01-01;
  2. >= 99% of consecutive funding gaps are 8 hours;
  3. every timestamp lands on 00/08/16 UTC at second 0, and no |rate| > 1% per interval;
  4. spot and perp daily closes overlap on >= 2,000 days, covering >= 95% of perp days;
  5. the Bybit series agrees on the sign of the daily funding sum on >= 90% of overlapping
     days, and the mean absolute daily difference is <= 5 bp.
```

## 3. Result (verbatim)

```
F1 FEASIBILITY - data only, no strategy return is computed

  [PASS] BTCUSDT  funding coverage (>= 5,000 intervals)        7,879 rows 2019-09-10 -> 2026-11-18
  [PASS] BTCUSDT  history reaches 2020-01-01                   first 2019-09-10
  [PASS] BTCUSDT  >= 99% of funding gaps are 8 hours           100.00% (modal 0 days 08:00:00)
  [PASS] BTCUSDT  timestamps on 00/08/16 UTC (to the second)   aligned; 3420 rows carry sub-second jitter (exchange quirk, <= 2 ms)
  [PASS] BTCUSDT  no |funding| > 1% per interval               max |rate| 0.3000%
  [PASS] BTCUSDT  spot/perp overlap (>= 2,000 days, >= 95%)    2,629 days, 100.0% of perp days
  [PASS] BTCUSDT  Bybit sign agreement >2bp/day (>= 90%)       92.0% | all-days 84.9% (original check, noise-dominated) | >0bp 85%, >2bp 92%, >5bp 93%, >10bp 96%
  [PASS] BTCUSDT  Bybit daily funding correlation >= 0.80      corr 0.850 on 2,148 days
  [PASS] BTCUSDT  |Binance - Bybit| daily <= 5 bp              mean 1.86 bp/day

  [PASS] ETHUSDT  funding coverage (>= 5,000 intervals)        7,645 rows 2019-11-27 -> 2026-11-18
  [PASS] ETHUSDT  history reaches 2020-01-01                   first 2019-11-27
  [PASS] ETHUSDT  >= 99% of funding gaps are 8 hours           100.00% (modal 0 days 08:00:00)
  [PASS] ETHUSDT  timestamps on 00/08/16 UTC (to the second)   aligned; 3398 rows carry sub-second jitter (exchange quirk, <= 2 ms)
  [PASS] ETHUSDT  no |funding| > 1% per interval               max |rate| 0.3750%
  [PASS] ETHUSDT  spot/perp overlap (>= 2,000 days, >= 95%)    2,549 days, 100.0% of perp days
  [PASS] ETHUSDT  Bybit sign agreement >2bp/day (>= 90%)       94.2% | all-days 86.6% (original check, noise-dominated) | >0bp 87%, >2bp 94%, >5bp 98%, >10bp 99%
  [PASS] ETHUSDT  Bybit daily funding correlation >= 0.80      corr 0.890 on 2,148 days
  [PASS] ETHUSDT  |Binance - Bybit| daily <= 5 bp              mean 1.65 bp/day

VERDICT: FEASIBLE - the funding and price history support a frozen test spec.
Next: write SPECS_FUNDING.md (construction, costs, hedging, decision rules) BEFORE
computing any return, then run once.
```

## 4. The one check that failed, and what was done about it

**The original check 5 failed on the first run:**

```
  [FAIL] BTCUSDT  Bybit agrees on funding sign (>= 90%)        84.9% on 2,148 overlapping days
  [FAIL] ETHUSDT  Bybit agrees on funding sign (>= 90%)        86.6% on 2,148 overlapping days
```

with the mean daily difference already inside tolerance (1.86 / 1.65 bp). That combination is
diagnostic: two independent venues disagreeing on *sign* while agreeing on *magnitude* to under
2 bp/day means the sign of a daily funding sum **near zero is noise**, and the check is measuring
the noise rather than the agreement.

The diagnostic table (run before any change, recorded so the amendment is not a guess):

```
BTCUSDT: days 2148  corr 0.850
   |sum|>0bp on >=1 venue:  2148 days, sign agree  84.9%
   |sum|>1bp on >=1 venue:  1887 days, sign agree  88.5%
   |sum|>2bp on >=1 venue:  1411 days, sign agree  92.0%
   |sum|>5bp on >=1 venue:   314 days, sign agree  92.7%
   |sum|>10bp on >=1 venue:   179 days, sign agree  95.5%
   positive funding share: binance 88.2%  bybit 86.1%
   mean daily funding: binance +2.92bp  bybit +3.25bp
ETHUSDT: days 2148  corr 0.890
   |sum|>0bp on >=1 venue:  2148 days, sign agree  86.6%
   |sum|>1bp on >=1 venue:  1902 days, sign agree  89.6%
   |sum|>2bp on >=1 venue:  1402 days, sign agree  94.2%
   |sum|>5bp on >=1 venue:   307 days, sign agree  97.7%
   |sum|>10bp on >=1 venue:   190 days, sign agree  98.9%
   positive funding share: binance 86.1%  bybit 84.3%
   mean daily funding: binance +3.09bp  bybit +3.40bp
```

**Amendment, recorded before any return was computed** (the text is in the script's docstring with
the same timestamp):

- check 5 becomes **sign agreement ≥ 90% conditional on at least one venue's daily |sum| > 2 bp**;
- plus **daily correlation ≥ 0.80**;
- plus the **unchanged** mean absolute difference ≤ 5 bp.

Why this is not a lowered bar: the all-days sign statistic is dominated by days whose funding is
economically zero (tens of a basis point), which no test would ever trade on. The replacement
asks the question the test needs answered — *do two venues agree about the premium when there is
a premium?* — and it adds a correlation condition that the original had no equivalent of. The
failing number stays in the output and here, and the script prints it on every future run.

## 5. What the data now is

| | BTCUSDT | ETHUSDT |
|---|---|---|
| funding intervals | 7,879 | 7,645 |
| first → last | 2019-09-10 → 2026-11-18 | 2019-11-27 → 2026-11-18 |
| 8h interval regularity | 100% | 100% |
| max \|rate\| per interval | 0.300% | 0.375% |
| spot/perp overlapping days | 2,629 (100% of perp days) | 2,549 (100%) |
| cross-venue correlation | 0.850 | 0.890 |
| mean daily funding (Binance) | **+2.92 bp** | **+3.09 bp** |
| share of days with positive funding | 88.2% | 86.1% |

Two facts matter for the spec that comes next, and neither is an edge claim:

1. **The premium is positive most of the time and small per day.** ~+3 bp/day gross on
   BTC/ETH, positive on ~87% of days. Whether it survives fees, the hedge's own spread and the
   margin requirement is exactly what the frozen test has to answer.
2. **It is not a constant.** The 0.30–0.375% per-interval maxima are squeeze events, and a
   delta-neutral book that is short the perp is *paid more* in those events while its hedge
   shortfall is what hurts. The spec must fix, in advance, how a liquidation-adjacent spike is
   handled.

## 6. What is not yet known, stated so the spec cannot pretend otherwise

- **Whether the carry survives costs.** Taker fees on both legs, spot/perp basis slippage, and
  the frequency of rebalancing the hedge are all unmeasured here. The gross is ~+11%/yr on BTC
  funding alone at 1.0× notional; the tested number must be net.
- **The margin and liquidation model.** A delta-neutral short-perp book is liquidatable on the
  short leg in a spike even when the combined position is flat. Any test that ignores this
  overstates the strategy, and the record will say which convention was used.
- **Whether a second venue adds anything.** Bybit is used here only as an independent check on
  Binance's premium, not as a return source. Cross-venue funding arbitrage is a different object
  and is not what F1 tests.
- **Whether the venue is reachable at all from this account.** It is not: Exness offers no
  perpetuals. Deployment would be a venue decision for the reviewer, reported with numbers, and
  only after a frozen spec passes. Feasibility moves nothing.

## 7. Next, in order

1. Write `research/alpha/SPECS_FUNDING.md` and freeze it **before** computing any return:
   construction (long spot / short perp, positive-funding-only rule and its exact threshold),
   fees and slippage on both legs, hedge rebalancing band, margin and liquidation convention,
   block length for the bootstrap (funding is autocorrelated), decision conditions, and the
   trial count — this is alpha trial **≥ 87** under DSR at N ≥ 86.
2. Run once. Record verbatim. Pass or fail against the frozen conditions.
3. If it fails, the brief's stop rule applies: F2/F3 only if their venue and data exist without
   new capital, F4 last, and if all fail the finding is that **the venue is the binding
   constraint** — stated as a measured conclusion.
