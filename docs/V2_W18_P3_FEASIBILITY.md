# P3 feasibility probe — event data: **382 usable events, P3 stays open**

**Run:** 2026-11-16 (Mon), after the W18 trend family was closed (D20).
**Spec:** `research/alpha/SPECS_W18.md` §3 (frozen 2026-11-16, `acf6028`).
**Code:** `research/alpha/p3_probe.py`.
**Data:** `research/alpha/events_p3.csv` (382 rows, frozen schema) and
`research/alpha/events_p3_excluded.csv` (18 rows, audit).
**Verdict: 382 usable events ≥ 100 → the discard condition is NOT met. P3 is not closed.**
This is a data-availability result. **No edge was tested and nothing trades.**

---

## 1. The question the probe had to answer

The frozen spec asks one thing before any test is allowed:

> if fewer than **100 usable events** can be assembled from free official sources, P3 is closed
> as unmeasurable on this account and no further text work is done.

A 12-month window could not answer that: the event set is 8+8+8+11+12+12+12+12 = **83 events per
year**, so one year is below 100 by construction. The probe therefore uses **260 weeks,
2021-11-07 → 2026-10-31** (five years), which spans the 2022 hiking cycle and the 2023-26
hold/cut cycle. The window was fixed before fetching.

## 2. Source and why the obvious URL does not work

ForexFactory weekly calendar pages, free, no key, server-rendered:

```
https://www.forexfactory.com/calendar?week=nov2.2025
```

Two things had to be established before trusting a single row:

1. **`month=` ignores the year.** `?month=oct2025` serves **October 2026** (the day-breaker says
   "Thu Oct 1", and Oct 1 2026 is a Thursday). `?month=sep2025` serves September 2026. The year
   is silently dropped. The `week=mmmDD.YYYY` form **does** respect history: `week=oct5.2025`
   returns the week beginning 5 Oct 2025. This is why the probe is weekly, not monthly.
2. **Timestamps are in the viewer's timezone (Asia/Riyadh, UTC+3 here), but the row carries the
   local midnight as a UTC epoch.** So `event_utc = data-day-dateline + displayed_clock_time` is
   timezone-agnostic and DST-safe. The dateline already encodes the local day boundary; adding
   the displayed time gives the UTC instant.

Blank time cells are same-timestamp siblings, not missing times: FF puts the time on the first
row of a group (BoE's time sits on "BOE Monetary Policy Report", not on "Official Bank Rate";
US CPI's time sits on "Core CPI m/m", not on "CPI m/m"). The parser carries the last seen time
forward **within a day** and resets at a day-breaker. Nine known releases are asserted; all pass:

```
FOMC   2025-09-17  18:00Z     ECB    2025-09-11  12:15Z
BoE    2025-11-06  12:00Z     BoE    2025-09-18  11:00Z
RBA    2025-11-04  03:30Z     US CPI 2025-09-11  12:30Z
NFP    2025-02-07  13:30Z     EA HICP 2025-10-31 10:00Z
UK CPI 2025-09-17  06:00Z
```

The time-of-day histograms in §4 are the second check: every family appears only at its real
release slots (with the expected DST pairs and the ECB's 2022 schedule change).

## 3. Frozen operationalisation (fixed before collection)

The spec names families, not ForexFactory strings. Only the numeric release row has actual +
consensus; statement/press-conference rows do not. Each family therefore maps to:

| family | FF series | currency | units |
|---|---|---|---|
| FOMC | Federal Funds Rate | USD | % (upper bound) |
| ECB | Main Refinancing Rate | EUR | % |
| BoE | Official Bank Rate | GBP | % |
| RBA | Cash Rate | AUD | % |
| US CPI | CPI m/m (headline) | USD | % m/m |
| NFP | Non-Farm Employment Change | USD | thousands |
| EA HICP | CPI Flash Estimate y/y (headline) | EUR | % y/y |
| UK CPI | CPI y/y (headline) | GBP | % y/y |

`surprise = actual − consensus` in those units. Exposure is the spec's fixed asset per family:
FOMC/US CPI/NFP → `^GSPC`; ECB/EA HICP → `EURUSD=X`; BoE/UK CPI → `GBPUSD=X`; RBA → `AUDUSD=X`.
Entry is the release-day close; returns are +1/+3/+5 of that asset's **own** trading days.

**Usable** means: a real clock timestamp (not "All Day"/"Tentative"), numeric actual, numeric
consensus, the release date present in the exposed asset's own series, and all three forward
closes. Anything else is **counted and excluded, never imputed** (frozen rule 5).

## 4. Output, verbatim

```
P3 feasibility probe | 2021-11-07 -> 2026-10-31 | 260 weeks
source: ForexFactory weekly pages | cache: ...\research\alpha\cache\ff_weeks

  fetched 25/260 weeks (0 failed)
  ...
  fetched 260/260 weeks (0 failed)

parsed 24534 event rows from 260 pages
known-answer timestamps: 9/9 pass

family rows (deduped): 400 | usable: 382 | target for P3 to stay open: >=100
window of usable events: 2021-11-10 13:30:00 -> 2026-10-29 13:15:00

family      raw  usable  exclusions
FOMC         40      40  -
ECB          40      39  no_price_date=1
BoE          39      39  -
RBA          45      45  -
US_CPI       58      58  -
NFP          59      56  no_price_date=2, no_timestamp=1
EA_HICP      59      45  no_price_date=14
UK_CPI       60      60  -

time-of-day (UTC) per family - must be the real release slots, not scattered:
  FOMC      {'18:00': 29, '19:00': 11}
  ECB       {'11:45': 2, '12:15': 20, '12:45': 3, '13:15': 14}
  BoE       {'11:00': 19, '11:02': 1, '12:00': 19}
  RBA       {'03:30': 21, '04:30': 24}
  US_CPI    {'12:30': 39, '13:30': 19}
  NFP       {'12:30': 35, '13:30': 21}
  EA_HICP   {'09:00': 21, '10:00': 24}
  UK_CPI    {'06:00': 34, '06:02': 1, '07:00': 25}

nonzero surprises: 182/382 | causal z available: 318/382
failed weeks: 0

wrote ...\research\alpha\events_p3.csv (382 rows)
wrote ...\research\alpha\events_p3_excluded.csv (18 excluded rows)

==============================================================================
P3 DATA FEASIBLE: 382 usable events >= 100. Discard condition NOT met.
Next: one preregistered run of the Spec B rule (no new families, no re-tuning).
```

The two odd minutes (BoE 11:02, UK CPI 06:02) are FF's own recorded announcement times on two
occasions, not parser drift; every other event sits exactly on a scheduled slot.

## 5. The 18 exclusions, explained

| reason | count | what it is |
|---|---|---|
| `no_price_date` (EA HICP) | 14 | The FF row is complete; the **Yahoo `EURUSD=X` series has no bar on that date**. All 14 are first/last trading days of a month (e.g. 2022-04-01, 2023-03-31, 2026-10-02). Verified: Thursday and Sunday prices exist, Friday is NaN. A provider gap, not a wrong release date. |
| `no_price_date` (NFP) | 2 | 2023-04-07 and 2026-04-03: Good Friday. `^GSPC` is closed, so there is no release-day close. |
| `no_price_date` (ECB) | 1 | 2025-04-17: the same EURUSD series is missing that date. |
| `no_timestamp` (NFP) | 1 | A negative payroll print in a special release with no clock time. |

Excluding rather than imputing is the frozen rule, so **382 is a lower bound**. The EA HICP loss
is a price-data artifact; a complete EURUSD series would recover up to 14 events (~396 total).
It does not change the verdict: 382 is 3.8× the threshold.

## 6. Provenance: what is official, and what is not

The spec's discard condition says **"free official sources"**. This must be stated plainly:

- **Timestamps and actuals were spot-checked against primary official releases, 4/4 match:**

| family | official release | table |
|---|---|---|
| US CPI | BLS, Aug 2025 CPI, embargoed 8:30 a.m. ET Thu 2025-09-11, all items **+0.4%** m/m | 2025-09-11 12:30Z, actual 0.4 |
| NFP | BLS, Jan 2025 Employment Situation, 8:30 a.m. ET Fri 2025-02-07, **+143,000** | 2025-02-07 13:30Z, actual 143K |
| FOMC | Federal Reserve statement, 2:00 p.m. EDT 2025-09-17, target **4 to 4-1/4%** | 2025-09-17 18:00Z, actual 4.25 |
| BoE | Bank of England MPC, 2025-11-06, Bank Rate maintained at **4%** | 2025-11-06 12:00Z, actual 4.00 |

- **Consensus is the one field no official source archives.** Statistical agencies publish the
  actual; the consensus is a market survey (Reuters/Bloomberg/Dow Jones). ForexFactory is the
  free public record of it. There is no free official historical consensus series to substitute.

So a **literal** "official sources only" reading yields **0 usable events** (no official
consensus), which would close P3 by construction. That cannot be the intent of a condition about
whether data can be assembled. The probe therefore takes the reading that is testable:

> official timestamps and actuals where official data exists; a free public aggregator for the
> consensus, because no official alternative exists; the aggregator's actuals spot-checked
> against the official prints.

**This is a recorded deviation from the literal wording, not a silent one.** If the owner
requires literal official-only provenance, the count is 0 and P3 closes — that is the only
alternative reading, and it is recorded here so it cannot be re-litigated later.

## 7. What this does **not** show

- **It is not an edge.** No return, t-stat, Sharpe or p-value was computed for the event rule.
  The CSV's forward returns are **inputs** for next week's test, not a result. The summary
  statistics printed by pandas (std ≈ 0.9%/1.5%/1.8% for 1/3/5 days) are descriptive of the
  sample, not a claim.
- **A larger sample does not imply a signal.** 182 of 382 surprises are nonzero; most are small.
  The test may still find nothing, and the pre-declared discard/decision rules will govern that.
- **Nothing trades.** The runner stays down, every entry switch is `false`, and no order-emitting
  code was added. The account remains flat at **$99,999.99**.

## 8. Consequence and next step

- **P3 stays open.** The discard condition is not met: 382 ≥ 100 usable events.
- **Next:** one preregistered run of the Spec B rule exactly as frozen in `SPECS_W18.md` §3 —
  same eight families, same exposed assets, same entry at the release-day close, 1/3/5-day
  horizons, spreads charged via `data.COST_BPS`, no new families and no re-tuning after seeing
  the result. This week is data only, so the test was **not** run here.
- **If the test fails:** P3 closes and the programme's finding is "no edge found on this
  account" — stated in one sentence, with the account flat. That remains an acceptable outcome.
- **If the test passes:** it still goes to 4 weeks of shadow (D10), then demo at 0.25× size.
  Nothing goes live on a backtest.

## 9. Reproduction

```
python research/alpha/p3_probe.py
```

Weekly HTML is cached under `research/alpha/cache/ff_weeks/` (ignored by git; `*.html`). A
cached rerun does not sleep or refetch. `--known-only` runs just the nine timestamp assertions;
`--weeks N` runs a prefix without a verdict; `--refresh` refetches.

The CSV schema is frozen exactly as specified: `family, utc_timestamp, actual, consensus,
surprise_z, asset, ret_1d, ret_3d, ret_5d`. `surprise_z` is causal — expanding mean/std of
**prior** surprises per family, minimum 8 priors — so the first 8 events per family are blank
(64 rows) and the current event never sets its own scale.
