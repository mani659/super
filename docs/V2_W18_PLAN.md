# V2 — W18 plan (2026-11-16 → 2026-11-20)

> **STATUS 2026-11-18: the beta product is FALSIFIED (D25) and nothing is armed.** Every alpha
> family tested has been falsified (86 comparisons), P3B closed the h=1 event reversal out of
> sample (0/6), and BETA1b closed the beta product: correctly constructed it earns **+0.79%/yr,
> CI [−0.23, +1.29], SR 0.29**, loses to a volatility-matched static hold, and the hold itself
> breaches the −25% MDD gate at full size. BETA1's +3.74%/yr was a construction artefact. The
> account stays flat. Read `docs/DEEPSEEK_OWNERSHIP.md` §0 and D25 in
> `docs/V2_OWNER_DECISION_2026-11-14.md` before doing anything. **This plan's §2.1 benchmark
> question was answered on 2026-11-18: the trend rule cannot beat the basket, so it is not
> traded.**

**Written:** 2026-11-14 (Sat). **Rewritten:** 2026-11-15 (Sun), after the financing pull
falsified the original objective. **Scope:** V2 only. CAB standalone and `cab_multi_pair/`
untouched. **Market:** reopens **Sun 2026-11-15 ~22:00 UTC**.

Companions: `docs/V2_ALPHA_PROGRAM_2026-11-14.md` (program; §9 is the financing result),
`docs/DEEPSEEK_OWNERSHIP.md` (handoff), `docs/V2_OWNER_DECISION_2026-11-14.md` (D11–D16).

---

## 1. State going in

- CAB H4-inversion entry **retired** (`switches.cab_enabled = false`), runner **down**.
- **Three** families falsified with real data, not opinion:
  - H4 reversal/inversion patterns: net −0.016R, 95% CI [−0.024, −0.005];
  - cross-asset trend as *alpha*: ex-crypto SR 0.25 (CI spans zero), 67% of P&L is crypto,
    short leg −0.23;
  - carry: the broker zeroes positive swap and charges negative in full, so there is no
    premium to collect (`V2_ALPHA_PROGRAM_2026-11-14.md` §9).
- The original W18 pivot — short-side / market-neutral, "because shorts pay no financing" —
  was also measured before being built: short-only trend is SR −0.19 to −0.25, long-only
  ex-crypto after financing is 0.27 with DSR 0.38. Both fail the gate.
- New infrastructure exists: 25-year 22-asset daily panel, 4h crypto panel, a judge
  (deflated Sharpe + PBO), and now real per-symbol financing from the broker.

**W18 is not a trading week. No live capital moves.**

## 2. Objective

The measurements leave exactly one strategy door open and one information door. W18 tests
the first and starts collecting data for the second — it does **not** look for another
pattern, and it does not re-test what §9 already closed.

By Friday:

1. **Answer "is the surviving book anything more than beta?"** The only configuration that
   clears financing is long-only trend including crypto (SR 0.80, +3.69%/yr, MDD −11.7%).
   Its correct benchmark is not zero — it is a **static buy-and-hold basket of the same
   assets, volatility-matched**. If the trend rule cannot beat that after costs, then the
   honest description is "hold crypto", and the bot should not trade it.
2. **A reusable financing module with a known-answer test**, so no future arm can be
   backtested without the broker's swap attached. This is infrastructure, not research.
3. **Start the only genuinely LLM-native question (P3):** does public text carry 1–3 day
   drift that survives costs? Data collection and event tagging only; no backtest claim this
   week.
4. **A written pass/fail**, with numbers, plus an explicit statement of which door is being
   walked through — beta, information, or stop.

## 3. Schedule

### Sun 15 Nov (today)
- **Owner changed account state:** balance now **$100,000.00** and the **runner is up**
  (started 12:48). It cannot enter anything — every switch is `false` — but it *is* managing
  the 5 legacy CAB tickets. Do not flip `cab_enabled` to "manage" them: management runs
  regardless of that switch, and flipping it re-arms a retired entry.
- **ETHUSDm 2768887375 is gone** (closed). The five remaining tickets are on symbols
  deliberately dropped from the book (AUDNZDm, GBPUSDm, USDJPYm, USOILm, XAGUSDm). Worst
  case if every SL fills: **$190.60 = 0.191% of equity**. Leave the SLs; if they should be
  gone, flatten Monday during London, not into the Sunday open where spreads are widest.
- Financing pull **done** (241 symbols, read-only). Owner decisions 1–3 all executed.
- Do not re-enable any strategy this week.

### Mon 16 Nov — freeze the spec before touching data
Write `research/alpha/SPECS_W18.md` and commit it **before** running anything:
- **Spec A — beta test.** Long-only, 60d lookback, 10% vol target, monthly rebalance, 22
  assets, real swap + 1× and 2× spread. Benchmark: equal-weight static buy-and-hold of the
  same universe, matched to the same realised vol. Metric: **alpha vs that benchmark**,
  not vs zero.
- **Spec B — information test (data only).** Define the events (FOMC/RBA/ECB/BoE statements,
  CPI/NFP prints), the source, the tagging rule, and the 1/3/5-day forward windows. No test
  this week; this is the preregistration that makes next week's test admissible.
- **Discard conditions, written now:** Spec A dies if alpha ≤ 0 or its CI covers zero; Spec B
  dies if fewer than 100 usable events can be assembled from free sources.

### Tue 17 Nov — build
- **D17 fix:** align `CABLegacyManager`'s OSI to the 2-bar rule, with a known-answer test on
  synthetic bars committed first. This is the path that manages live CAB tickets; the 14 Nov
  fix only touched `cab_bot.py`, which no longer runs.
- `research/alpha/financing.py`: lift `load_carry` + the drag term out of `swap_impact.py`
  into one module any arm must call. **Synthetic known-answer test**: a 1-lot position at a
  known price with a known swap must produce the hand-computed annual drag (EURUSDm ≈
  −1.85%/yr is the anchor), plus a test that a zero-swap symbol produces zero drag.
- `research/alpha/beta_test.py`: Spec A, benchmark-matched.
- Wire everything into `stats.summarise` + `pbo_cscv`. No bespoke reporting paths.

### Wed 18 Nov — run, and record  → **done early, 16 Nov; FAILED**
Ran on 16 Nov because the spec was frozen and nothing depended on the calendar. Frozen run:
7/7 conditions passed (alpha +2.68%/yr vs B1). Its own output showed B1 at 3.3% realised vol
against S's 4.6%, so the "vol-matched" premise was false. Pre-declared amendment `SPECS_W18b.md`
risk-matched the benchmark causally: alpha **+1.87%/yr, CI [−0.21,+3.92], t-ind 1.80** — 3 of 7
conditions failed. **Trend family closed.** Full record in
`docs/V2_W18_TEST_2026-11-16.md`. No re-parameterisation, no third run.

### Thu 19 Nov — event data (now the only open door)  → **done early, 16 Nov; FEASIBLE**
Probe run against the frozen P3 definitions. **382 usable events ≥ 100**, so the discard
condition is **not** met and P3 stays open. 260 weeks (2021-11-07 → 2026-10-31) from FF weekly
pages: 24,534 rows parsed → 400 family rows → 382 usable (FOMC 40, ECB 39, BoE 39, RBA 45,
US CPI 58, NFP 56, EA HICP 45, UK CPI 60); 9/9 known-answer timestamps pass; 18 exclusions
audited (price gaps / Good Friday / one untimed print), not imputed. Table:
`research/alpha/events_p3.csv`. **Data only — no edge tested.** Record:
`docs/V2_W18_P3_FEASIBILITY.md`.
- **Next:** one preregistered run of the Spec B rule exactly as frozen — no new families, no
  re-tuning. Nothing order-related. No emitter this week: nothing has passed the gate.

### P3 edge test — ran 16 Nov; **FAILED**, family closed
`research/alpha/SPECS_P3.md` was frozen at `6aefd27` before any return was computed, then run
once. **6 of 7 conditions failed**: net −24.5 / −11.3 / −15.5 bp per event at h=1/3/5, and at
the primary h=3 the mean is **−4.17 bp gross** — it loses money before spread or swap. `t_ind`
−0.71, DSR 0.00, daily series −2.57%/yr with MDD −25.1%. Only era positivity passed (2/3).
The h=1 *reversal* (t = −3.71) is a lead, not a result: flipping the sign on seen data is the
re-parameterisation the spec forbids. **Programme finding: no edge found on this account.**
Record: `docs/V2_P3_TEST_2026-11-16.md`.

### Fri 20 Nov — week read
- Reconcile any manual ETH action against `v2/ReportHistory-474228887.html`.
- One page: what passed, what died, which door is next, and what (if anything) trades Monday.
- Update `docs/DEEPSEEK_OWNERSHIP.md` §6/§7 and the decision log (D17).

## 4. Deliverables

| artefact | exists after W18 |
|---|---|
| judge (DSR + PBO + bootstrap) | yes, reusable |
| 25-year 22-asset panel | yes, cached |
| broker financing table (241 symbols) | yes (`broker_symbols.csv`) |
| `financing.py` + known-answer test | yes — every arm must use it |
| benchmark-relative alpha for long-only trend | yes — and it **failed** (+1.87%/yr, CI spans zero, vs a risk-matched benchmark) |
| event table for P3 | yes — 382 usable events (≥100) |
| P3 edge test | **run and FAILED** — net −11.3 bp/event at h=3 (−4.2 bp gross), 6/7 conditions failed |
| shadow emitter | **no** — nothing passed |
| live capital deployed | **no** |

## 5. Gate (unchanged)

SR > 0 net of real financing and 2× spread, block-bootstrap CI excluding zero, **DSR > 0.9
with the true trial count**, **PBO < 0.5**, positive in at least 2 of 3 eras, MDD inside the
drawdown budget, and a frozen spec written before the test. Additionally for anything that
looks like beta: **alpha > 0 versus a volatility-matched static benchmark.** Then four weeks
of shadow before demo live.

## 6. Not doing this week

- No live trading, no relaunch, no "small size to see".
- **No carry book** — measured dead (§9). Not "worth one more look".
- **No short-side/market-neutral build** — measured negative (§9.3).
- No H4 or intraday entries — closed with evidence.
- No exit tuning, no ADX, no early flatten.
- No new symbols on the account without the owner's universe approval.
- No `risk_percent` change; `risk_guard` stays `log`.
- No watchdog or background service (D10).

## 7. Risks

1. **The surviving result may be beta, and beta is not a strategy.** Long-only trend with
   crypto has SR 0.80 and survives financing — but crypto is 67% of the P&L and crypto-only
   (1.01) barely beats holding BTC (0.79). The benchmark-relative test on Wed is designed to
   settle this in one direction or the other, and "it is beta" is an acceptable answer.
2. **P3 may have no data.** Free event archives are patchy. The ≥100-event discard condition
   is written before collection so an empty table cannot be dressed up as a finding.
3. **Swap on demo may not match live.** Exness demo swaps are indicative. Every financing
   statement is about *this broker's demo*; say so rather than hiding it.
4. **The temptation to tune.** Each spec has a pre-written discard condition. A failed rule
   is a successful week.
5. **`financing.py` becomes the new fragile dependency.** Mitigated by the known-answer test
   (hand-computed EURUSDm drag) and a zero-swap case, both committed before use.
6. **Config is outside git.** Any config edit must be mirrored into the decision doc.
