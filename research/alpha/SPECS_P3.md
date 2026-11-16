# Spec C — P3 event drift: the single edge test (frozen before any return was computed)

**Frozen:** 2026-11-16, after the data probe (`docs/V2_W18_P3_FEASIBILITY.md`, commit `7064dee`)
and **before** any return, t-stat, Sharpe or p-value was computed for this rule. The probe
produced the event table; it did not look at whether the drift is profitable.

**Inputs (frozen, not editable by this test):**
- `research/alpha/events_p3.csv` — 382 usable events, schema
  `family,utc_timestamp,actual,consensus,surprise_z,asset,ret_1d,ret_3d,ret_5d`.
- `research/alpha/data.py` — the cached 22-asset daily close panel (`daily_panel()`).
- `research/alpha/broker_symbols.csv` via `financing.carry_map()` — real swap.
- `research/alpha/stats.py` — bootstrap / DSR / drawdown, no bespoke statistics.

Nothing in this spec adds events, changes the eight families, changes the exposed asset, or
changes the entry rule. Those are frozen in `SPECS_W18.md` §3.

---

## 1. Hypothesis

After a scheduled macro release whose outcome differs from consensus, the exposed asset drifts
**in the direction of the surprise** over the next 1/3/5 trading days, by more than the cost of
taking the position.

H1: mean net signed return > 0 at the primary horizon.
H0: mean net signed return ≤ 0.

## 2. Tradeable subset (fixed before the run)

- An event is **tradeable** only if `surprise = actual − consensus ≠ 0`. A zero surprise is no
  signal, so it produces no position; those events are counted and excluded from the return
  test. The probe reported 182/382 nonzero; the test asserts that exact count and aborts if the
  CSV disagrees.
- Direction `d_i = sign(surprise_i)` ∈ {−1, +1}.
- `surprise_z` is **not** used for the decision (it is a diagnostic only; the first 8 events per
  family have no causal z, so a z-weighted rule would silently change the sample).

## 3. Position, entry, exit — exactly `SPECS_W18.md` §3

- Entry: **close of the release day** on the exposed asset (never intraday).
- Exit: close of the h-th subsequent trading day of that asset.
- Horizons: **h = 3 is the primary and the only one that decides.** h = 1 and h = 5 are reported
  and are required only to agree in sign (§6.4). This prevents a best-of-three pick.
- One unit of notional per event, equal weight. Events are pooled across families, equal weight
  per event (the family table is a diagnostic, never a selection).

## 4. Costs (charged, not modelled after the fact)

1. **Spread:** round trip = `2 × COST_BPS[asset class]` in bps (entry + exit). `COST_BPS` is
   already the *per-side* cost, so the base assumption doubles it. Stressed case (§6.7) doubles
   it again.
2. **Financing:** real broker swap from `financing.carry_map()`, charged for the calendar days
   held: `cost = −carry_side_ann × days/365`. Long pays `carry_long`, short pays `carry_short`;
   both are negative for this broker except AUD short (−1.24%/yr) and GBP short (−0.39%/yr).
   Unmapped symbols are charged zero **and printed as an optimistic bias** (none of the four
   exposed assets is unmapped).
3. Net event return: `r_i = d_i × (P_exit/P_entry − 1) − spread − financing`.

## 5. Statistics

- **Primary statistic:** pooled mean of `r_i` at h = 3, in basis points per event.
- **95% CI:** block bootstrap over events in **time order**, blocks of 10 events, 4000 draws,
  seed 7 (`stats.block_bootstrap_mean_ci`-style, but on bps per event — see code). Blocks are
  used because events cluster (CPI/NFP/FOMC weeks are correlated).
- **t_ind:** naive t on a **non-overlapping** subset — one event per asset per window of at
  least h + 1 trading days (earlier event kept, later dropped). Overlapping forward windows
  inflate a naive t by ~√h; this is the honest one.
- **Daily strategy series** (for Sharpe / DSR / drawdown / eras): each active event contributes
  `d_i × daily_return − daily_financing − spread/h` per held day, equal-weighted across
  simultaneously active events. Zero on days with no active event. This is the capital-
  efficiency view: the strategy only deploys when an event is held.

## 6. Pass conditions (all must hold; written before the run)

1. mean net `r_3` > 0;
2. the 95% block-bootstrap CI for mean net `r_3` **excludes zero**;
3. `t_ind` > 2 on the non-overlapping subset;
4. `r_1` and `r_5` have the **same sign** as `r_3` (point estimates);
5. **DSR > 0.90 at N = 84** on the daily series (trial count §8);
6. mean net `r_3` > 0 in **≥ 2 of 3 eras**:
   E1 2021-11-07→2023-06-30, E2 2023-07-01→2025-02-28, E3 2025-03-01→2026-10-31;
7. mean net `r_3` still > 0 when spread is doubled again (4 × `COST_BPS` round trip).

**Fail rule:** if any condition fails, **P3 is closed** and the programme's finding is
"no edge found on this account". No re-parameterisation — no other horizon as the decision, no
z-weighting, no family subset, no dropping the zero-surprise rule, no second bootstrap seed, no
extending the sample. A fail is a result.

## 7. Power, stated before the run (this test is weak, and says so)

182 tradeable events. Per-event 3-day return std is ~1.5% (from the probe's descriptive 1-day
0.86% / 3-day 1.49%). At 80% power and t ≈ 2.8, the smallest detectable edge is roughly

    2.8 × 1.5% / sqrt(182) ≈ 0.31% per 3-day event,

about 25–30 bps after costs. A null result therefore means **"no edge of ~0.3% per event or
larger"**, not "no edge exists". Under the programme rule that a rule must be *measurable* to be
deployed, an undetectable edge is still not deployable and P3 still closes. This is recorded now
so a null cannot later be re-described as "we just needed more data".

## 8. Trial accounting

New comparisons this spec prices: 3 horizons (1/3/5) × 1 direction rule = 3, plus 1 z-weighted
diagnostic = 4. Programme floor was ~80, so **N = 84** for the DSR hurdle. The family table
(8 families) is diagnostic and is **not** counted as a search because it cannot select anything.

## 9. What this spec forbids

- Choosing the horizon, the subset, or the weighting after seeing the result.
- Reporting a per-family winner as "the edge".
- Charging spread but not financing, or quoting a gross number anywhere in the decision.
- Any order-emitting code. This is research; the runner stays down and the account flat.
- Calling a pass a deployment. A pass goes to 4 weeks of shadow (D10), then demo at 0.25×.
