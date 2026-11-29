# V2 One-Week Test — Pre-Registered Protocol

**Account:** 474228887 (V2, demo) · **Instrument focus:** XAUUSDm · **Broker clock:** UTC = MT5 + 3h
**Authorized:** user, Sep 27 2026 — "apply each of it and let's test it for a week"
**Change set applied:** Sep 28 2026 · **Code:** `v2/execution/risk_guard.py`, `v2/execution/inverted_shadow.py`, `v2/bots/*`, `v2_unified_runner.py`
**Verification:** `python verify_v2_changeset.py` → 47/47 · `python apply_v2_changeset_sep27.py` → idempotent

This document is written **before** the window opens and is not edited during it. The
point of pre-registration is that a rule chosen after seeing the week's P&L is not a
rule — it is a rationalization. If a threshold here turns out to be wrong, the window
restarts; the threshold does not quietly move.

**Operator decision recorded at pre-registration (Sep 28 2026):** the guard opens the
window in **`log` mode**. Ghost's 202 leg stays **enabled**. Enforce is a day-7
decision gated on §6, not a day-0 default. Recorded here because a decision that is
not written down before the window is indistinguishable from hindsight afterwards,
and this one is the difference between measuring the rule and assuming it.

---

## 1. What was applied

| # | Change | Blast radius | Mode |
|---|---|---|---|
| R1 | Inverted-Ghost shadow tracker | none (places no orders) | on |
| R2 | Gold ST stop 2.0 → 2.5 × ATR(**M15**), i.e. ~25% wider in dollars; `risk_percent` now read from config; M1 entry-timing probe | XAUUSDm + BTC/ETH risk halved | on |
| R3 | Cost-aware risk guard wired into `OrderRouter` | none in `log` mode | **log** |
| — | `CONFORMANCE_SNAPSHOT` + `ST_CONFIG_EFFECTIVE` telemetry | none | on |

## 2. What was deliberately NOT applied, and why

Three items from the review did not survive an evidence check. Applying them would
have looked like obedience and cost money.

**2a. The SuperTrend time stop — recommendation did not survive transfer.**
The 2–6h hold bucket that motivated a time stop is a **CAB-book** result (392 of 907
CAB trades, 10.5% hit rate, the largest loss bucket). On **ST's own book** the 2–6h
bucket is its **best** (n=31, +$5.02/trade, R=0.83) and the 0–2h bucket is the weak
one (−$0.41/trade, n=327). A time stop on ST would have cut the profitable cohort.
It is implemented, wired, and left at `time_stop_hours: 0.0`.

**2b. Widening every ST stop to 3.0 × ATR and TP to 6.0 × ATR — no evidence.**
`config.json` carries `sl_multiplier: 3.0` / `tp_multiplier: 6.0` for BTCUSDm, ETHUSDm
and XAGUSDm, but **V1 does not read those keys for SuperTrend either**
(`unified_runner.py:418` reads only `risk_percent`). Binding them would have silently
widened stops 50% and targets 20% on the three symbols where ST's evidence is
thinnest. The override is therefore its own opt-in key (`st_sl_multiplier`), set on
XAUUSDm only.

**2c. `decaying_tolerance_bars` 1 → 3 (V1 parity gap) — wrong direction.**
V2 runs 1 where V1 effectively ran 3. A higher tolerance means holding *longer* on a
decaying signal, and the measured failure mode is that `DEAD_ST_FLIP` is already a
fast reliable loss (−$1.61, 0.16h median). Left at 1. Recorded here as an open
divergence rather than silently "fixed".

---

## 3. What a week can and cannot decide

Measured evidence rate, from the V2 broker export (2026-08-03 → 09-25, 53 days):

| bot | n | /day | per week | mean $/trade | sd $ | t |
|---|---|---|---|---|---|---|
| GHOST | 2,034 | 38.4 | **269** | −0.403 | 4.067 | −4.47 |
| ST | 237 | 4.5 | **31** | +0.308 | 6.986 | +0.68 |
| CAB | 907 | 17.1 | **120** | −0.274 | 14.576 | −0.57 |
| ALL | 3,178 | 60.0 | **420** | −0.313 | 8.651 | −2.04 |

**A 7-day window is a ~420-position sample.** At 80% power and α=0.05 two-sided, a
7-day mean is only distinguishable from zero if it is larger than:

* GHOST ± **$0.70/trade** (its real edge is $0.40 — so 1 week cannot confirm it)
* ST ± **$3.50/trade** (its real edge is $0.31 — 11× beyond reach)
* CAB ± **$3.73/trade** (its real edge is $0.27 — 14× beyond reach)

**One week therefore cannot tell you whether any bot is profitable.** It can tell you
whether the change set is *installed, live and behaving as designed.* That is the
real question this window answers, and it is not a consolation prize: the previous
audit found that three of five earlier changes were unverifiable because the
telemetry never existed. That failure is fixable in a week. Edge is not.

### 3a. The one exception: the shadow is a high-frequency instrument

Ghost fires 38.4 signals/day → **32.3 decisive/day → 226 decisive in a week.** The
mirror's barrier geometry implies a **60.0% null hit rate** (favourable barrier 1.0 ×
real risk, adverse 1.5 ×), against a measured real-book decisive hit rate of 33.7%,
so the mirror should sit at 66.3% — a **+6.3pp** edge.

| edge to detect | decisive signals needed | days | in 1 week? |
|---|---|---|---|
| +6.3pp (as predicted) | 460 | 14.2 | **no** |
| +10pp | 179 | 5.5 | yes |
| +15pp | 77 | 2.4 | yes |

**So the week resolves the inversion's *sign only if the effect is much larger than
predicted.* The predicted effect needs ~2 weeks.** Extending to day 14 is built into
§6 as a pre-planned step, not a reaction.

In dollars, the WIDE variant is where the edge could become a business — barriers
scale with `wide_mult`, the $0.26 spread does not:

| variant | favourable | adverse | gross EV | net EV | sd | n needed |
|---|---|---|---|---|---|---|
| NATIVE ×1 | $2.60 | $3.90 | +$0.41 | +$0.15 | $3.07 | 3,315 (102 days) |
| WIDE ×4 | $10.40 | $15.60 | +$1.64 | **+$1.38** | $12.29 | **624 (19 days)** |

**WIDE is the only version of this idea that could ever pay for itself**, and it needs
~19 trading days. The week begins collecting it; it cannot conclude it.

### 3c. COUNTER-EVIDENCE — the guard's premise is narrower than it looks

This must be read before §6. The guard is built on "a high spread-to-stop ratio marks
a bad trade". **On gold, cross-sectionally, that is false**, and the warning has to
sit next to the switch that acts on it.

Replaying the rule over the 56 gold ENTRY→EXIT pairs in `data/trade_ledger.csv`:

| cost of stop | n | mean P&L | win rate |
|---|---|---|---|
| 0.0–0.5% (cheapest) | 31 | **−$5.955** | 22.6% |
| 0.5–1.0% | 6 | +$13.832 | 66.7% |
| 1.0–2.5% | 19 | +$9.998 | 73.7% |

**`correlation(cost_frac, P&L) = +0.393` on gold.** The *cheapest-stop* cohort is the
**worst** performer, and the ordering the guard assumes is inverted. This holds on the
wider 693-trade mixed-symbol sample too, where mean P&L by bucket runs
−2.93 / +0.08 / −0.72 / +0.07 / +0.94 / −0.09 across rising cost buckets —
non-monotonic, essentially flat.

What this means, stated precisely:

1. **The arithmetic is real; the inference is not.** $0.26 against a $2.60 stop *is*
   10% of the risk unit. But cost ratio is a proxy for stop width, and stop width is
   confounded with regime, volatility and direction. On a trending gold book, wide
   stops simply did better. The ratio is a **correlate of Ghost**, not a causal
   selector of bad trades.
2. **At 2.5%, enforce mode is not risk control — it is Ghost turned off by proxy.**
   Zero of the 56 gold CAB/ST trades would be vetoed. The honest label is "switch
   Ghost off", and it should be recorded as that, not as a general safety net.
3. **The guard gets worse if it is tuned tighter.** At a 1.0% threshold it would start
   cutting the 1.0–2.5% gold cohort, which is the **best-performing** cohort in the
   table above (+$9.998, 73.7% WR). That is the single most dangerous change someone
   could make to this file, and it currently looks like a reasonable tightening.
4. Ghost's own −$819.89 is **not** in this sample — Ghost has no matched ENTRY→EXIT
   pairs in the ledger. That verdict rests on the broker export (n=2,034, t=−4.47) and
   stands on its own. What the ledger refutes is the *generalisation* from it.

Replaying enforce mode over the whole 693-trade ledger sample (`python
v2_risk_guard_replay.py`) separates two things that are easy to confuse:

| bot | n | veto % | veto $/tr | keep $/tr | Δ total $ | average | money |
|---|---|---|---|---|---|---|---|
| ST | 286 | 75.2% | +0.745 | +4.885 | **−160.11** | better | **costs** |
| CAB | 407 | 26.3% | −0.367 | −2.278 | +39.23 | worse | saves |
| ALL | 693 | 46.5% | +0.375 | −0.907 | **−120.88** | worse | **costs** |

**A guard can raise average quality per trade while destroying total profit**, and on
this sample that is what it does: it removes a profitable cohort. Neither reading is
a verdict on its own — the sample excludes Ghost, which is the only cohort the rule
was designed for. But it means the day-7 enforce decision rests on the *live* census
being all-Ghost, and on nothing else.

### 3b. The portfolio effect of the guard

If Ghost is taken off entries (which `enforce` mode does, via the cost rule), the
expected saving is 269 trades × $0.403 = **+$108/week against ±$67 of 1-sigma noise**
— a **1.6σ** event. Readable in sign, not in size. The verdict that Ghost is
loss-making is *already* established at t = −4.47 on n = 2,034; this week is not what
establishes it.

---

## 4. Conformance gates (the actual acceptance criteria)

The week **passes** when C1–C5 all pass. It **fails** — and does not count — if any
gate fails, because a failed gate means the thing being measured was not running.

### C0 — pre-flight, before the window opens
* [ ] `python verify_v2_changeset.py` → **47/47 PASSED**
* [ ] Live log on startup contains all of:
  * `RISK_GUARD_ACTIVE | mode=log`
  * `INVERTED_SHADOW_ACTIVE | enabled=True | wide_mult=4.0`
  * 10 × `ST_CONFIG_EFFECTIVE` — XAUUSDm `sl_mult=2.5`, every symbol `time_stop_h=0.0`
  * no `IPC send failed`, no import error
* **The clock starts only when C0 passes.** A window that begins on a broken deploy is
  a window spent measuring the deploy.

### C1 — guard liveness (by +24h)
* [ ] `logs/v2_risk_guard.csv` exists with **≥ 200 rows** (~one per signal)
* [ ] **≥ 95%** of GHOST rows are `WOULD_VETO / cost_of_stop`
* [ ] `cost_pct_of_stop` median within **20% relative** of: GHOST 10.0%, ST 1.90%, CAB 0.33%
* [ ] **≤ 2%** of ST/CAB rows carry any `WOULD_VETO` rule
* [ ] **Zero** rows with `decision = VETO` *(log mode must not block anything)*
* Fail → the thresholds are miscounted, not the strategy. Recalibrate, restart clock.

**C1 was reviewed on 2026-10-03 and deliberately NOT recalibrated.** It looks like
a counting error (week-1 read ST 75% / CAB 24% against a ≤2% expectation). It is
not: all 393 guard rows are `actionable=True` and every breach is a genuine
`cost_of_stop` rule — zero `_minlot` rules ever fired, so there are no exempt rows
to exclude. The breach is real (a 0.00018 spread over a 0.0005 stop is 36% of the
stop). This *is* the §3c counter-evidence: at 2.5% the guard is not a Ghost-only
filter, which is exactly why §6 says "if ST or CAB rows appear as `WOULD_VETO`,
do not flip". Changing this gate would have hidden the finding the week was run
to produce.

### C2 — shadow liveness (by +24h)
* [ ] rows in `logs/v2_shadow_inverted_ghost.csv` == **2 ×** `INVERTED_SHADOW_SIGNAL`
      count *(one NATIVE + one WIDE per signal)*
* [ ] `resolved / signals` **≥ 0.90** *(median Ghost hold is 3.6 min; both variants
      should clear well inside a day)*
* [ ] every NATIVE win has `realized_R == +0.66667` and every loss `== −1.0`
      *(this is the geometry check — if these drift, the barriers are wrong and every
      downstream number is wrong)*
* [ ] `INVERTED_SHADOW_STATS | dropped=` **== 0**
* [ ] `implied_usd_net` == `implied_usd` − 0.26 on every row
* Fail → the shadow is not measuring what the design says. Fix, restart clock.

### C3 — ST change is actually in the market (by day 3)

The stop is **`sl_multiplier × ATR(M15)`** — the ENTRY log line tags it `SL_ATR=M15`,
so this is not ATR(M30). Two independent ways to check it, both from files that
already exist:

* [ ] from `logs/v2_risk_guard.csv`: median `stop_atr_mult` on XAUUSDm ST rows is
      **≥ 2.3** *(the guard reads ATR from `kr.get_market_state(symbol, "M15")`, the
      same timeframe the stop uses, so this is a like-for-like comparison)*
* [ ] from `logs/supertrend_XAUUSDm.log`: for the first ≥3 post-change `ENTRY` lines,
      `|ref − SL|` divided by ATR(M15) at that time is **≥ 2.3** *(pre-change
      baseline is exactly 2.0)*
* [ ] **≥ 3** `ST_M1_TIMING_PROBE` lines for XAUUSDm entries, with `offset_bps`
      populated (not `0.00` on every row)
* [ ] the gold ST stop in dollars is **~25% wider at the same ATR**. Anchors, so this
      is checkable rather than a vibe:
      * V2 gold ST ledger (n=12): median stop **$13.69 → ≈$17.1**
      * V1 ST gold log (n=38 ENTRY lines): median stop **$17.20 → ≈$21.5**
        (implied ATR(M15) ≈ $8.60)
      * cost of the $0.26 spread falls from 1.51–1.90% of risk to **1.21–1.52%**
* [ ] BTCUSDm / ETHUSDm stop distances unchanged vs the pre-change baseline
      *(confirms 2b did not leak in)*
* Fail → the probe is on an unreached code path. That is a finding; fix it and the
  week restarts.### C4 — no unintended vetoes (by day 3)
* [ ] ST and CAB continue to open positions at a rate within **±30%** of their
      pre-change baseline **measured over the same-length window immediately
      before T0**
* [ ] rows with `actionable = False` are **counted and reported**, not treated as
      failures — they are the min-lot exemption working, and the operator needs the
      number
* Fail → the guard is blocking capital it was not meant to touch. Return to `log`,
      restart.

**Amendment (2026-10-03).** The hard-coded `ST ≈ 31, CAB ≈ 120` per week above
are an *estimate* of the pre-change baseline and are stale. Measured over the
same-length pre-T0 window the real rates were **ST ≈ 44/week, CAB ≈ 62/week** —
+42% and −48% off the constants, i.e. already outside this gate's own ±30%
tolerance before a single live position existed, so C4 could never pass as
written. The criterion is the **measured** pre-window rate; the constants are
retained below only so a reader can see how far apart they are.

| system | protocol constant | measured pre-T0 | delta |
|---|---|---|---|
| ST | ≈31/wk | ≈44/wk | +42% |
| CAB | ≈120/wk | ≈62/wk | −48% |

Implemented in `v2_week_gates.c4_frequency()` (which also prints the stale
constants in the detail string so the discrepancy is never invisible).

### C5 — clock integrity (continuous)
* [ ] `CONFORMANCE_SNAPSHOT` at least every 5 minutes
* [ ] no uptime gap > 15 minutes
* Fail → P&L for the window is void. Telemetry findings still stand. Restart.

---

## 5. Reading rules (get these wrong and the week lies to you)

1. **Subtract the spread from every shadow number.** The shadow places no order, so
   it pays no spread. Use `implied_usd_net`. An unadjusted read overstates the
   inversion by $0.26/trade — roughly 2× on NATIVE.
2. **Never compute V2 expectancy in R.** V2's `Realized_R` sums to −15.02R while the
   same trades sum to +$213.06: per-trade risk spans $2–$106, so R is not additive.
   Use dollars, or use R only within a single bot and a single symbol.
3. **Report confidence intervals, not point estimates.** At n=226 the 95% CI on a
   66% hit rate is roughly ±6pp — wide enough to contain the null. "Above 60%" is not
   a finding until the interval excludes it.
4. **The guard's census is not evidence of P&L.** Multiplying would-be-vetoed trades
   by their mean assumes the vetoed set resembles the set it came from. Report it as
   an estimate.
5. **Do not add a parameter during the window.** Adding one makes the week
   uninterpretable and the fix is symmetrical: if it matters, it is worth its own
   week. If something must change mid-window, restart the clock.

---

## 6. Pre-planned decision sequence

| milestone | action | criterion |
|---|---|---|
| T0 | start | C0 passes |
| +24h | readout | C1, C2 pass? If not, fix and restart |
| +72h | readout | C3, C4 pass? |
| **day 7** | **first verdict** | C1–C5 pass **AND ≥99% of `WOULD_VETO` rows are GHOST** → flip `risk_guard.mode` to `enforce`. If ST or CAB rows appear as `WOULD_VETO`, **do not flip** — see §3c |
| day 7 | shadow | report hit rate **with CI**, per variant. Do not act on a point estimate |
| day 7 | ST probe | mean `offset_bps` and sign of the fill improvement → decides whether an M1 entry-delay is worth building |
| day 7 | ST stop | median `stop_atr_mult` for gold ST should read ≈2.5, not 2.0 |
| day 7 | book | V2 P&L vs the 7 days before the change, against the ±$67 noise band |
| **day 14** | shadow verdict | ~452 decisive signals ≈ the 460 needed. **Only now can the +6.3pp question be answered** |
| **day 28** | book verdict | ~1,700 positions. First point at which bot-level P&L means anything |

**Flipping to `enforce` at day 7 is the deliberate act, not the default.** It is
justified only on the narrow reading that survives §3c: the rule will have been
*verified* to fire on Ghost and on nothing else, the min-lot exemption will have been
verified to protect ST/CAB, and Ghost is the single largest and most statistically
certain loss in the book (t = −4.47). The flip is one config value, re-read live,
with no redeploy.

It is **not** justified as "the book is now protected by a cost filter". On the
evidence in §3c that filter does not select bad trades — it selects Ghost. Anything
that makes it select more than Ghost makes it select *better* trades than average.
Do not tighten `max_cost_fraction` below 0.025 without a fresh measurement, and treat
any future proposal to do so as a new, unevidenced change.

---

## 7. What "as planned" means

**A week in which V2 loses $80 is a success if every counter is clean. A week in which
V2 makes $200 with no telemetry is a failure.**

The failure mode this protocol exists to prevent is not losing money — it is the one
that already happened once: five changes applied, three of them unmeasurable, and a
week of data that could not answer the question it was run to answer. Profitability
needs ~14 days for the inversion and ~28 for the book. **This window buys
observability now and edge later.** Decide at day 7 whether the machinery is honest;
do not decide at day 7 whether you are rich.

---

## 8. Amendment (2026-10-03) — two defects found by week 1, fixed before T0′

The first window did not count: every one of C1–C5 had at least one failing
check. Two of those failures were **telemetry defects**, not strategy findings,
and both are fixed so the next window is measurable.

### D2 — the ST bot was logging nothing, so C3 was blind

`v2_unified_runner.py` suppressed five "noisy" loggers with
`getLogger(name).setLevel(logging.WARNING)`. Setting the level on the **logger**
truncates records before they reach *any* handler, so it silenced the **file**
as well — contradicting its own comment ("file still gets everything").
`SuperTrendBotV2` therefore emitted no `CYCLE`, no `ENTRY` and no
`ST_M1_TIMING_PROBE` after 2026-09-06, and C3's probe gate could never pass.
This is pre-existing code (present in HEAD, not introduced by the change set).

**Fix:** the suppression now lives on the console handler via
`_ConsoleNoiseFilter`, which is what the comment always described. The file is
complete, the console is quiet.

### D1 — the shadow lost in-flight legs on restart, so C2 was unsatisfiable

Open legs lived only in `self._open`. A restart re-initialised that list while
the CSV stayed append-only, so any leg still open at the moment of a restart was
never written. Week 1 lost **16 legs** that way (every one a NATIVE TP whose
WIDE counterpart was still in flight), which is precisely why C2's
`rows == 2 × signals` failed.

**Fix:** open legs and the running counters are mirrored to a sidecar next to
the CSV after every structural change, and reloaded on construction. Reloaded
legs are tagged `meta.reloaded` so a leg that actually resolved just before a
kill is visible as a reload. A corrupt sidecar degrades to "start empty" rather
than raising. The sidecar path is **derived** from `SHADOW_CSV` rather than
being a separate constant, so anything that redirects the CSV (both test
harnesses do) automatically gets a matching sidecar.

**Consequence for test harnesses:** a new shadow instance now inherits previous
state by design. Single-instance harnesses must clear the sidecar to keep their
original precondition — `verify_v2_changeset.py` does this via
`_fresh_shadow()`, and cross-instance survival is covered by
`test_week_gates.py::TestD1ShadowPersistence`.

### What still fails, deliberately

C1 still fails on the ST/CAB veto rates and on the 82.3% Ghost share, and C3
still fails on this window's zero probe lines. Those are real: the first is the
§3c counter-evidence, the second is the D2 measurement gap. **Do not read the
amendments above as gates being loosened — C4's baseline was corrected; C1 was
reviewed and deliberately left alone.**
