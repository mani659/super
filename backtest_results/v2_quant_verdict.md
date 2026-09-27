# V2 Trade Analysis + Logic Audit of the W10/W11 Change Set
**Prepared as a quant review. Read-only: no code was changed.**
**Date:** Sep 27 2026 · **Data cut:** 2026-09-27 23:40

---

## 0. Question

> "Run V2 trade analysis and the logic analysis — as a quant expert, give me your
> verdict [on whether] the changes/recommendations lead to profitability."

Two separate questions are hiding in that sentence and they must not be conflated:

1. **What does V2 actually earn?** (measured)
2. **Do the five Sep 22-23 "recommended changes" move the estate toward positive expectancy?** (assessed)

---

## 1. Data and method

| Source | Content | Window |
|---|---|---|
| `v2/ReportHistory-474228887.html` | V2 broker ground truth, 3,178 classified closed positions | 2026-08-03 → 09-25 |
| `ReportHistory-474167713.html` | V1 broker ground truth, 3,825 classified closed positions | 2026-07-30 → 09-25 |
| `v2_exit_ledger.csv` | V2 bot-side exit ledger, 371 rows | 2026-09-14 → 09-25 |
| `logs/v2_unified_runner.log` | V2 runtime telemetry | 2026-09-06 → 09-27 |
| `logs/unified_runner.log(.1-.5)` | V1 runtime telemetry | 2026-09-25 02:55 → 09-27 |
| `logs/cab_ob_shadow.log` | CAB Track B shadow | 2026-09-26 → 09-27 |

Conventions used (previously established, unchanged):
`UTC = broker time − 3h`; net = profit + commission + swap; sessions
LONDON 08-11 / NY_OVERLAP 12-15 / NY_CLOSE 16-20 / else ASIAN (UTC).
Machine local clock is UTC+3 (same as the Exness feed), so log wall-clock hour
is broker hour and UTC = log_hour − 3.

Reproduce with `python v2_trade_analysis.py` → `backtest_results/v2_trade_analysis.txt`.

---

## 2. V2 trade analysis (broker ground truth)

### 2.1 Headline

| System | n | WR | net P&L | avg/trade | PF | avgWin | avgLoss |
|---|---|---|---|---|---|---|---|
| **ALL** | 3,178 | 44.6% | **−$995.89** | −$0.313 | 0.84 | $3.71 | −$3.55 |
| GHOST (`G_REV_V2`,`G_CACHE_V2`,`G_SCL_V2`) | 2,034 | 50.3% | −$819.89 | −$0.403 | **0.72** | $2.08 | −$2.91 |
| CAB (`CAB_INV_V2`) | 907 | 32.1% | −$248.90 | −$0.274 | 0.92 | $9.47 | −$4.88 |
| ST (`ST_V2`) | 237 | 43.5% | **+$72.90** | +$0.308 | **1.24** | $3.71 | −$2.31 |

Account: **$5,000 → $4,018 = −19.6%** over ~8 weeks.

V2's single largest strategic problem is visible in one line: **Ghost hits 50.3%
and still loses money** (PF 0.72). A 50% hit rate with a $2.08 average win
against a $2.91 average loss is arithmetically guaranteed to bleed. This is not
an entry-selection problem — it is a **payoff-geometry** problem.

### 2.2 V1 as the control

| System | n | WR | net P&L | avg/trade | PF |
|---|---|---|---|---|---|
| ALL | 3,825 | 38.7% | −$1,158.20 | −$0.303 | 0.87 |
| GHOST | 2,245 | 41.7% | −$770.09 | −$0.343 | 0.80 |
| CAB | 910 | 30.0% | −$348.99 | −$0.384 | 0.89 |
| ST | 670 | 40.3% | −$39.12 | −$0.058 | 0.98 |

Account: **$10,000 → $6,453 = −35.5%**.

Both arms of the same intellectual property lose at **−$0.30/trade** with PF
0.84-0.87. That is the base rate that any recommendation has to beat.

### 2.3 Exit-mechanism census (V2, n=371 ledger)

| ExitReason | n | share | sum USD |
|---|---|---|---|
| BROKER_SL | 186 | 50.1% | −$501.12 |
| BROKER_TP | 134 | 36.1% | +$709.62 |
| BROKER_BE_SCRATCH | 50 | 13.5% | **+$1.45** |
| LOGIC (GRID_TP) | 1 | 0.3% | +$3.11 |

**100% of V2 exits are broker-side.** There is effectively no software exit
layer in V2. The one managed-close rule that does fire (`IMMEDIATE_EXIT` in
`CABLegacy`, 38 logged occurrences) averages **−$2.31**.

Two quantified defects:

* **Break-even scratches are pure friction.** 50 exits marked `BROKER_BE_SCRATCH`
  produced **+$1.45 total**, i.e. $0.03 each. Ghost gives away 15.4% of its
  opportunity set for nothing. Either the BE move is premature or the BE
  distance is inside the noise band.
* **The `Realized_R` column is not usable for expectancy math.** Over the same
  371 rows, `sum(Realized_R) = −15.02R` while `sum(Realized_USD) = +$213.06`.
  Per-trade risk spans $2 → $106, so R is being denominated against
  inconsistent risk. Any analysis that aggregates R across V2 trades is invalid.

---

## 3. V2 vs V1 head-to-head, common window (Sep 14-25 UTC)

| | n | WR | net | PF |
|---|---|---|---|---|
| V1 | 856 | 41.2% | −$65.28 | 0.96 |
| V2 | 491 | 41.5% | **+$105.33** | 1.14 |

V2 looks profitable here. It is not. Decompose by symbol:

| | all | ex-XAGUSDm | XAG contribution |
|---|---|---|---|
| V1 | −$65.28 | −$230.53 | **+$165.25** (n=19) |
| V2 | +$105.33 | **−$93.72** | **+$199.05** (n=13) |

XAGUSDm made **+$199.05 in 13 trades (+$15.31/trade)** for V2 — and the same
silver move made **+$165.25 for V1** in the same window. Two accounts earning the
same money in the same direction on the same symbol is a *market event*, not
edge. Strip it and both books are losing.

The concentration is worse than that at trade level: in the V2 ledger the single
largest P&L is one XAGUSDm SELL, **+$107.75 on $106.45 of risk** — that one trade
is **50% of the ledger's entire +$213.06**. An "improvement" carried by one trade
is not a result.

### 3.1 Where the losses live (V2 overlap window)

* Session: NY_CLOSE −$0.618/tr (n=83); ASIAN +$0.159 (n=229)
* Cluster: CRYPTO −$0.930 (n=62), FX −$0.134 (n=127), METALS +$0.668 (n=261)
* Symbols (n≥3): GBPUSDm −$0.856, BTCUSDm −$1.573, ETHUSDm −$0.433, EURGBPm −$0.229, EURUSDm −$0.314
* Hold time: **76.8% of trades close under 2h** and that bucket is −$141.28
  (avg −$0.617); the 1-2h bucket is +$103.73 and 6-24h +$92.20. The book's entire
  positive mass sits in the slow tail it rarely reaches.

### 3.2 V2 telemetry is not trustworthy as-is

| Defect | Evidence |
|---|---|
| CAB exits never reach the ledger | ledger CAB n=7 vs broker HTML CAB n=135 in the same window |
| Close-retry loop with no bound | `Close BLOCKED` **8,455** times across 23 unique tickets, 6,495 of them `spread 1000pts > 500pt emergency limit`; top ticket 1,745 retries |
| Same guard exists in V1 | 100 `Close BLOCKED` in V1 logs — a shared, un-escalated condition (position becomes unmanageable; broker SL decides) |
| Two clocks in one ledger | ledger `OpenTime` is local (UTC+3); audit CSVs are UTC |

---

## 4. Logic audit of the five recommended changes

The W10 change set (deployed Sep 23) is:
R1 Ghost H22 session gate · R2 SuperTrend exit fix · R3 Ghost liquidity gate
+ M15 TP · R4 CAB Track A 2.5→3.5 ATR · R5 CAB Track B OB shadow.

**First, the framing fact: V2 does not contain the change set.**
`grep` of `v2/` returns zero hits for `liquidity_gap`, `REVERSAL_LIKELY`;
`v2/bots/supertrend_bot.py:62` is `decaying_tolerance_bars: int = 1`;
V2's ghost has no session gate. V2 is therefore the **counterfactual arm**, not
a validation vehicle. That is actually useful — it lets each change be read
against a live untreated twin.

### R1 — Ghost H22 session gate (block arming 12-16 UTC) · **partly sound, mis-staged**

*Live and executing:* 6,306 `GHOST_ARM_BLOCKED_SESSION` lines, all inside
12:00-16:00 UTC, sessions emitted by `get_session()` off `datetime.utcnow()` with
the canonical taxonomy. The gate is correct in clock and in window.

*Replication on independent data* (my sweep used 874 matched fills, Aug 24-Sep 15):

| dataset | baseline avg | remove NY_OVERLAP | keep NY_OVERLAP only |
|---|---|---|---|
| V1 full (n=2,245) | −$0.343 | **−$0.280** | −$0.666 |
| V1 overlap (n=567) | −$0.117 | **−$0.041** | −$0.561 |
| V2 full (n=2,034) | −$0.403 | **−$0.346** | −$0.736 |
| V2 overlap (n=235) | −$0.268 | −$0.323 | +$0.292 (n=21) |

The direction replicates in 3 of 4 datasets: NY_OVERLAP is the worst session.
**But removing it never turns the book positive** (−$0.343 → −$0.280 on V1 full).
The sweep's own best case was −$0.087/tr, and +$0.265/tr only with an additional
ATR ≥ 2.0 entry filter on n=180.

*Implementation gap:* the gate suppresses **arming**, while the sweep's filter was
defined on **fill time**. Post-change, NY_OVERLAP fills are **16.5% (42/255)** of
Ghost entries vs **16.4% (326/1,990)** pre-change — unchanged. All 42 are
`SNIPER_R`, the exact magic the gate guards. The gate is removing the
arming *attempt* but not the trades the evidence was measured on.
(What it did remove cleanly: `SNIPER_S`, 100 → 0.)

**Verdict R1:** the only one of the five with replicated support, worth on the
order of **$0.06/trade** against a −$0.30/trade book — a ~20% reduction in bleed.
Not a path to profit, and currently not even delivering its full measured effect.

### R2 — SuperTrend exit fix (`decaying_tolerance_bars` 1 → 3) · **no measurable effect yet**

Confirmed in all three places (`config.json` = 3, `core/supertrend_bot.py:242`
default = 3, `unified_runner.py:427` plumbing). Direct measurement from the broker
books on hold = close − open:

| | n | pct over 2h | median hold | avg/trade |
|---|---|---|---|---|
| V1 pre-Sep23 | 639 | 8.6% | 1.04h | −$0.066 |
| **V1 post-Sep23 (fix live)** | **31** | **9.7%** | **1.06h** | +$0.105 |
| V2 pre-Sep23 (no fix) | 204 | 7.4% | 1.00h | +$0.292 |
| V2 post-Sep23 (no fix) | 33 | **9.1%** | 1.02h | +$0.407 |

Treatment moved +1.1pp; the **untreated control moved +1.7pp**. Median hold is
flat. The W11 target is >20%. At n=31 this is not a refutation — but the first
post-deployment read shows nothing, and the protocol's own instrument
(`pct_over_2h`) is 16 trading hours of data away from being able to say anything.

*Deeper logic problem:* the justification is the sweep's 2-6h cohort (+$5.02,
n=31, WR 74.2%) vs 0-2h (−$0.41, n=327). That cohort is **8.7% of the book**, and
it is defined by the very exit rule being changed. Raising the tolerance enlarges
the 2-6h bucket *mechanically* without changing the expectancy of the trades that
land in it. This is selection on the dependent variable, and it will look like
success on the W11 metric even if nothing improved.

**Verdict R2:** unproven, unmeasurable at current n, and the chosen success metric
is confounded by construction.

### R3 — Ghost liquidity gate + M15 dynamic TP · **no evidence it is running**

Code exists (`ghost_super/ghost_sniper.py:503,545`; `unified_runner.py:833`) and
is uncommitted (+248 / +56 lines vs HEAD). Implementation quality looks fine —
fail-open, INFO-level logging, shared logic with the unit tests.

**But across the entire retained V1 log (Sep 25 02:55 → Sep 27 23:34):**

```
GHOST_LIQ_GATE_BLOCK        0
GHOST_LIQ_GATE_PASS         0
GHOST_TP_DECISION           0
M15_TP_TARGET               0
substring "liquidity"       0
```

Meanwhile Ghost triggered 13 times in that window (`GHOST_FIRE_QUALITY`), and the
guards that would have to precede the gate never fired either
(`SKIP_SPREAD` 0, `GHOST FIRE BLOCKED` 0, circuit breaker 0). So those 13 fires
were dropped by the **only silent branch** — `daily_pairs >= MAX_DAILY_PAIRS` —
or the running process does not contain the gate. Both are defects; a silently
dropping branch is its own bug regardless.

This matters operationally, not academically. W11's checklist says:

> Check 2 — Ghost liquidity gate active (most important W11 check).
> If `GHOST_LIQ_GATE_PASS` is zero after Day 2 … gate may be too strict.

and the W11 trigger table then instructs: *PASS < 5 for the week → widen gap range
to 0.8-2.5 ATR in W12.* **The protocol will diagnose a wiring failure as a
parameter problem and re-tune a gate that is not running.**

*Evidence quality also does not support the conviction level.* The gate rests on
one bucket: n=60, WR 53.3%, avg +$0.503, drawn in-sample from a 874-fill book. At
n=60 the 95% interval on average P&L spans roughly −$0.5 to +$1.5 — it cannot
separate edge from noise. Describing it as "the highest-conviction change in the
project's history" is a stronger claim than the data licenses.

**Verdict R3:** unverifiable in production; not presently evaluable; the monitoring
plan will misfire if executed as written.

### R4 — CAB Track A (XAUUSDm `atr_multiplier` 2.5 → 3.5) · **unmeasurable, and the rationale is circular**

`config/config.json` confirms 3.5. But the actual broker SL geometry does **not**
show the expected ~40% widening:

| | pre-Sep23 median initial SL distance | post-Sep23 |
|---|---|---|
| V1 CAB XAUUSDm | $81.21 (n=76 ≈ 2.4× ATR) | $73.56 (n=**2**) |
| V2 CAB XAUUSDm (control) | $80.63 (n=75) | $73.61 (n=**2**) |

The control moved identically. **n=2 is not evidence of failure — but there is no
positive evidence of the change taking effect either**, and the same $73.56 in the
untreated twin is a hint that those two entries took their SL from a different
geometry path. This needs the `sl_dist_r` field the W11 plan defines, not P&L.

*The rationale is circular.* The change is justified by "SL_HIT cohort WR 90.7%,
avg +$21.13 → widen SL so more trades reach PROTECTOR at 1.2R". `SL_HIT` is an
exit-event label assigned to trades that were walked into profit **after the
fact**. Conditioning on the exit label and then recommending the change that makes
that label more likely is selection on the dependent variable. The counterfactual —
the trades that never worked and which a wider SL would let run further against
you — is precisely the set the label excludes.

Corroborating that the direction is wrong: 71% of CAB losers are the un-tagged
`MANAGED_WATCHER` cohort (median hold 8.7h, avg −$1.94). A wider SL gives *that*
cohort more room to lose more. And my own ATR sweep of the same book found raising
vol thresholds on gold collapses P&L (−$0.255 → −$5.34 avg at ATR ≥ 31, with SELL
at −$10.46). The ATR evidence in this book does not read "more room is better".

*The risk cost is immediate and real:* at $6,453 equity the 0.01-lot floor means
XAU CAB risk per trade rises **$70.75 → $99.06 (+40%, 1.09% → 1.52% of equity)**,
and it is now easier for one symbol to breach the −1.5R group-invalidation
cascade threshold. On a bar 1/15th of that distance, widening the SL would at
least buy information; at 1.52% of a 35%-in-drawdown account it buys variance.

**Verdict R4:** unmeasurable in the current window and unjustified by its own
cited evidence, while carrying a certain 40% per-trade risk increase.

### R5 — CAB Track B (order-block shadow) · **the counter measures the wrong thing**

`logs/cab_ob_shadow.log` has 15 lines. They are **not 15 signals**: the Sep 26
00:21 block and the Sep 27 23:00 block carry byte-identical `entry`/`sl`/`tp`
values for USOILm, EURUSDm, GBPUSDm, EURGBPm, XAGUSDm — the same order blocks
re-logged on each cycle. Unique signals ≈ 11, and several are stale
(`bars_since_impulse=7`, `ob_candle_time` three days old), i.e. an old OB is
re-offered as a fresh fill.

So the "30+ virtual fills" activation gate counts log lines, not signals, and the
W11 gate ("≥ 10 virtual fills → check hypothetical P&L") **cannot be evaluated at
all**: the log records entry geometry only — no exit, no tracking, no P&L field.
There is nothing to compute hypothetical P&L from.

**Verdict R5:** cannot activate as designed; both its trigger and its success
criterion are unimplemented.

---

## 5. Verdict

> **No. The recommended change set does not lead to profitability.**

The arithmetic that has to be crossed is explicit. At V2's 44.6% hit rate with
avgWin $3.71 / avgLoss −$3.55, the book loses **−$0.313/trade**. To reach zero it
needs **≈ +$0.31/trade of improvement**. The change set supplies:

| change | measured / expected contribution | status |
|---|---|---|
| R1 session gate | ≈ **+$0.06/trade** on Ghost (best replication), and less as implemented | live, partial |
| R2 ST exit fix | **unmeasured**; first read 8.6%→9.7% vs control 7.4%→9.1% | no signal |
| R3 liquidity gate | **unknown** — 0 decisions logged in production | not evaluable |
| R4 CAB 3.5× ATR | **unknown**; certain +40% risk per trade | not evaluable |
| R5 OB shadow | **not implemented** (no outcome tracking) | inert |

Even a generous reading — all five work exactly as the best in-sample evidence
suggests — gets roughly **+$0.06/trade on Ghost**, i.e. it converts a −$0.40/trade
book into a −$0.34/trade book, while raising per-trade risk 40% on the CAB leg
that is already the second-worst performer (PF 0.92, −$0.27/trade). It does not
change the sign.

The deeper reason is structural, and the V2 exit census states it plainly:
**100% of exits are broker-side SL/TP, and the book converts a 50.3% hit rate into
a loss because the average win is $2.08 against an average loss of $2.91.** Four
of the five recommendations are *entry* filters (fewer trades, same payoff
asymmetry). On a negative-expectancy book, throttling entry volume reduces total
loss at roughly a constant rate per trade — it does not and cannot cross zero.
The bleed is in the **payoff geometry**, and not one of the five changes touches
take-profit level, trailing distance, time-stop, or the premature BE scratch that
consumes 15.4% of Ghost exits for $1.45 total.

Secondary verdicts worth stating plainly:

* **V2 cannot validate the change set** — it does not contain it
  (`decaying_tolerance_bars = 1`, no liquidity gate, no ghost session gate).
  V2 answers a different question: what the ported logic earns unmodified.
  Answer: **−$995.89 over 3,178 trades, −19.6% on $5,000.**
* **Both arms lose at the same rate** (−$0.30/trade, PF 0.84-0.87 across
  $15,000 of combined notional). This is a property of the strategy, not of the
  account, the runner, or the change set.
* **The apparent V2 profit in Sep 14-25 is one silver move.** Ex-XAG it is
  −$93.72, and one XAG trade is 50% of the ledger total.

---

## 6. What to do instead (in priority order)

1. **Fix measurability before touching another parameter.** Three of five changes
   cannot be evaluated on the data they produced. Add a startup self-check that
   asserts every declared gate emits ≥1 decision per session, and make the
   `daily_pairs >= MAX_DAILY_PAIRS` branch log. Wire `cab_legacy_manager` closes
   into `v2_exit_ledger.csv`, and add exit/P&L tracking to the OB shadow. Nothing
   else matters until a change's own counter increments.
2. **Attack payoff geometry, holding entry selection fixed.** Replay a frozen entry
   set with TP/trailing/time-stop as the only variable. V2 already shows the shape
   of the answer: the 1-2h (+$103.73) and 6-24h (+$92.20) buckets carry the profit,
   the <15m bucket (76.8% of trades) is −$141.28, and 15.4% of exits pay $0.00.
   Killing the premature BE scratch and extending the time-stop is a larger,
   cheaper lever than every entry gate combined.
3. **Re-derive R1 on fill time and implement it where it was measured.** Gating
   arming leaves 16.5% of fills in NY_OVERLAP, unchanged from 16.4%. Move the
   filter to the fill decision or accept a much smaller effect.
4. **Retire R4 and R5 as currently specified.** Neither is measurable, R4 prices a
   certain +40% risk increase for no demonstrable payoff, and R5's trigger counts
   log lines rather than signals. Re-scope them or stop carrying them.
5. **Bound the close-retry loop.** 8,455 blocked closes across 23 tickets is an
   unmanaged-position generator in both arms. Bounded retries, then escalate to a
   widened broker SL and a loud alert.
6. **Re-check sizing.** 1.52% of equity per XAU CAB trade at 0.01 lots, on a 35%
   drawdown account, with a −1.5R group-invalidation cascade, is the largest single
   risk in the estate and it is currently configured to get worse.

---

*Artifacts: `backtest_results/v2_trade_analysis.txt` (full tables),
`v2_trade_analysis.py` (reproducible, stdlib + no project imports).*
