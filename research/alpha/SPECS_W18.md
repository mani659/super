# SPECS W18 — frozen before any test was run

**Frozen:** 2026-11-16 (Mon) ~01:40, commit that first contains this file
(`git log --follow -- research/alpha/SPECS_W18.md`). **Status:** frozen; nothing below may be
edited after the first run.

**Rule:** any change to any parameter, sample, benchmark or threshold below is a **new spec**
(`SPECS_W18b.md`) and a **new trial**. It does not get called "the same test re-run". This
exists because every earlier result in this programme was produced by searching, and searching
must be priced, not hidden.

Companions: `docs/V2_W18_PLAN.md` (schedule), `docs/V2_ALPHA_PROGRAM_2026-11-14.md` §9
(financing), `docs/DEEPSEEK_OWNERSHIP.md` §10 (gate), `docs/V2_OWNER_DECISION_2026-11-14.md`
(D11–D19).

---

## 0. Baselines this spec must reproduce (recorded 2026-11-16 01:35, commit `02aca1f`)

Output of `research/alpha/swap_impact.py`, daily panel 2000-01-01 → cache end, L=60d, target
10%, vol window 60d, cap 2.0, real broker swap, 1× spread:

| arm | SR | 95% CI | t | ret %/yr | vol | MDD | DSR (N=12) |
|---|---|---|---|---|---|---|---|
| all 22, both sides, spread only | +0.65 | [+0.25, +1.01] | +3.66 | +3.96 | 6.1% | −16.5% | 0.98 |
| all 22, both sides, + swap | +0.48 | [+0.09, +0.85] | +2.71 | +2.94 | 6.1% | −21.7% | 0.85 |
| all 22, both sides, + swap, 2× cost | +0.41 | [+0.01, +0.77] | +2.31 | +2.50 | 6.1% | −23.9% | 0.74 |
| **all 22, long-only, + swap** | **+0.80** | [+0.41, +1.17] | +4.56 | +3.69 | 4.6% | −11.7% | 1.00 |
| all 22, long-only, + swap, 2× cost | +0.76 | [+0.36, +1.12] | +4.29 | +3.47 | 4.6% | −12.0% | 1.00 |
| ex-crypto, long-only, + swap | +0.27 | [−0.10, +0.66] | +1.36 | +0.79 | 2.9% | −7.8% | 0.38 |
| short-only, + swap (all 22) | −0.19 | [−0.60, +0.15] | −1.07 | −0.75 | 4.0% | −34.4% | 0.00 |

Financing drag **+1.02%/yr** (26% of gross). The candidate is the row in bold: **long-only
trend, all 22 assets, 60d, 10% target, after real swap**. Everything below tests that row and
nothing else.

---

## 1. Shared pipeline (frozen definitions)

Used by both arms. Implemented in `research/alpha/beta_test.py`, importing the existing
functions rather than re-writing them.

| element | frozen definition |
|---|---|
| data | `data.daily_panel()` — 22 columns, Yahoo daily closes, cached CSV. No new downloads for the test; if the cache is missing, the test does not run. |
| sample | common index of both arms, `2000-01-01` → last cached date. Report `n` and first/last date verbatim. |
| returns | `panel.pct_change()` |
| volatility | `rets.rolling(60).std() * sqrt(252)` |
| signal | `sign(px.shift(1) / px.shift(61) - 1)` — decided at t−1, held over t |
| size | `(target / vol).clip(upper=2.0)`, target 0.10 |
| weights | `(signal × size).shift(1)`; long-only arm clips at 0 |
| turnover cost | `|w − w.shift(1)| × COST_BPS[class]/1e4`, `COST_BPS` from `data.py` |
| financing | `swap_impact.load_carry()` (Exness demo snapshot, `broker_symbols.csv`), drag `= long_weight×(−carry_long) + short_weight×(−carry_short)` per day. Symbols with \|carry\| > 30%/yr dropped with a printed warning; unmapped symbols get **zero** carry (flatters the strategy — say so when reporting). |
| portfolio | equal weight across available assets per date (`screen_tsmom.portfolio`) |
| rebalance | **daily reweighting** — the configuration that produced the baseline. The old plan's "monthly rebalance" was never the tested config; monthly is a different trial and is not run. |

**Frozen benchmark B1 (primary, causal, vol-matched).** Same pipeline, same universe, same
vol targeting, same costs, same financing — with the trend signal replaced by **always long**
(`signal = +1`). Weights `= size.shift(1)`, clipped at 0 below. This is the "hold the basket,
sized the same way" portfolio. It matches the strategy's *risk level by construction* rather
than by an in-sample vol scalar, so there is no look-ahead.

**Benchmark B2 (reported, not decisive).** Equal-weight buy-and-hold of all 22 assets, weights
drifting (no rebalancing cost), multiplied by a single constant `k` chosen so full-sample
realised vol equals the strategy's full-sample vol. **B2 uses the whole sample to pick `k`, so
it is descriptive only** and can never be the reason a rule passes.

**Endpoint.** `alpha_t = net_strategy_t − net_B1_t` (daily, arithmetic, same units). Report
`alpha_ann = mean(alpha_t) × 252` in %/yr, its block-bootstrap 95% CI (`block=21`,
`draws=4000`, seed 7), and a **t-ind** on non-overlapping 5-day sums of `alpha_t` (overlapping
returns overstate t; this is trap §9.4).

---

## 2. Spec A — is the survivor more than beta?

**Hypothesis (stated so it can fail):** long-only trend on 22 assets, net of this broker's
financing and spread, earns a positive return **beyond** an equally-sized always-long basket of
the same assets. If it does not, the honest description is "hold the basket", and the bot
should not trade it.

**Arms (exactly two runs, no grid):**

| arm | definition |
|---|---|
| S | long-only trend, 60d, 10% target, real swap, 1× spread (the bold baseline row) |
| B1 | always-long, 60d vol-targeted, 10% target, real swap, 1× spread |

**Decision rule — PASS requires ALL of the following.** Written now, thresholds fixed:

1. `alpha_ann > 0` **and** the 95% bootstrap CI of `alpha_t` **excludes zero**;
2. the same holds with **2× spread on both arms** (`alpha_ann(2×) > 0`, CI excludes zero);
3. t-ind on non-overlapping 5-day sums `> 2.0`;
4. `alpha_t` positive in **at least 2 of 3 eras**: 2000–2008, 2009–2016, 2017–end;
5. DSR of the strategy arm **> 0.90 at N=80** (the programme-wide comparison count, trap §9.10),
   reported alongside DSR at N=12 for transparency;
6. PBO < 0.50, computed by `stats.pbo_cscv` on the **12-cell long-only grid** (4 lookbacks ×
   3 vol targets) — that grid *is* the search that produced the candidate, so PBO must be
   computed over it, not over a single column;
7. MDD of the strategy arm inside −25% (the drawdown budget implied by the gate).

**FAIL — if any single condition is missing.** The result is then: *trend is beta; the trend
family is closed.* No re-parameterisation, no "but with 120d it works", no dropping crypto to
make it pass (crypto removal is already measured: SR 0.27, DSR 0.38 — it makes things worse,
not better). A failed spec is a successful week and gets written down in one sentence.

**Reporting format** (`docs/V2_W18_TEST_2026-11-18.md`): the two arms' full `summarise` blocks,
`alpha_ann` with CI and t-ind, the 1× and 2× rows, the three-era split, the 12-cell PBO, DSR at
N=12 and N=80, and a one-line verdict. **No verdict prose before the numbers.** Output is
pasted verbatim; the script prints what it prints.

**What would make me distrust a pass** (record, don't rationalise): alpha concentrated in
2020–2021; alpha turning negative after 2017; a CI that clears zero by less than 10% of
`alpha_ann`; turnover so high that 2× costs flip the sign. If a pass shows any of these, it is
recorded as a weak pass and cannot be deployed — it goes to shadow with that caveat attached.

---

## 3. Spec B — P3 event drift (preregistration, **data only** this week)

No backtest claim is made this week. This section exists so that next week's test is
admissible: definitions first, numbers later.

**Question.** After a scheduled, pre-announced macro release whose outcome differs from
consensus, does the exposed asset drift in the surprise direction over 1/3/5 trading days, net
of spread?

**Event set (frozen; nothing added mid-test):**

| family | source of timestamp | expected count/yr |
|---|---|---|
| FOMC statement | federalreserve.gov calendar | 8 |
| ECB rate decision | ecb.europa.eu press calendar | 8 |
| BoE MPC decision | bankofengland.co.uk calendar | 8 |
| RBA decision | rba.gov.au media releases | 11 |
| US CPI | BLS release schedule | 12 |
| US nonfarm payrolls | BLS release schedule | 12 |
| EA flash HICP | Eurostat release calendar | 12 |
| UK CPI | ONS release calendar | 12 |

**Tagging rule (frozen):**

1. timestamp = **scheduled** release time in UTC, with DST resolved from the official calendar;
2. `surprise = actual − consensus` in the release's own units, taken from the **first** public
   print (revisions are ignored, not backfilled);
3. **exposed asset**, one per family, fixed now: FOMC → `^GSPC`, ECB → `EURUSD=X`,
   BoE → `GBPUSD=X`, RBA → `AUDUSD=X`, US CPI → `^GSPC`, NFP → `^GSPC`, EA HICP → `EURUSD=X`,
   UK CPI → `GBPUSD=X`;
4. entry = **close of the release day** (never intraday); forward returns over 1, 3 and 5
   trading days from that close;
5. events without a timestamp **and** a matched price series are excluded and counted, not
   imputed.

**Deliverable this week:** `research/alpha/events_p3.csv` (one row per event: family, UTC
timestamp, actual, consensus, standardized surprise, exposed asset, three forward returns) plus
a count. Schema frozen before collection.

**Discard condition (written now):** if fewer than **100 usable events** can be assembled from
free official sources, P3 is closed as unmeasurable on this account and no further text work is
done. If ≥100, next week's test is a single preregistered run of the rule above.

---

## 4. Trial ledger (what the multiple-testing correction must price)

| search | comparisons |
|---|---|
| `screen_tsmom` grid (4 lookbacks × 3 targets) | 12 |
| both-sides / long-only / short-only, all-22 / ex-crypto / crypto, per-class sleeves | ~15 |
| H4 inversion family (W16–W17) | ~20 |
| carry / carry-harvest variants | ~10 |
| swap anchors and symbol exclusions | ~8 |
| **total to date (floor)** | **~65–80** |

The gate uses **N=80**. Recording this is the point: a DSR of 1.00 at N=12 is not evidence at
N=80, and the spec must not let the smaller number become the headline.

---

## 5. What this spec forbids

- Any parameter change after a run (new spec, new trial, higher N).
- Any second benchmark chosen after seeing B1's result.
- Reporting `alpha` vs zero as if it were `alpha` vs the basket.
- Dropping crypto, changing the era split, or extending the sample to rescue a fail.
- Any order-emitting code. Nothing here touches MT5; the runner stays down.
- Calling a P3 event count a "finding".

## 6. Changelog

| date | change |
|---|---|
| 2026-11-16 | frozen. Baselines recorded from commit `02aca1f`. Monthly rebalancing explicitly excluded (never tested). DSR hurdle set at N=80, not N=12. |
