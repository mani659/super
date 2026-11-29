# V2 Week Review — week of Oct 19–23 2026

**Account:** 474228887 (V2 demo, Exness-MT5Trial15) · **Equity at export $3,657.42 /
balance $3,650.40** (`v2/ReportHistory-474228887.html`, exported 2026-10-24 10:13)
**Window:** closes 2026-10-19 00:00:00 → 2026-10-23 23:59:59 UTC (Mon–Fri, true UTC)
**Sources:** the V2 report (authoritative, 3,844 closed positions all-time) ·
`v2_exit_ledger.csv` · `v2_trade_ledger.jsonl` · `logs/v2_risk_guard.csv` ·
`logs/v2_shadow_inverted_ghost.csv` · `v2_session_log.csv`
**Raw output + script:** `research/v2_w14/raw/v2_week_analysis.txt`,
`research/v2_w14/analyze_v2_week.py`
**Prior review:** `backtest_results/v2_week_review_2026-10-09.md` · protocol: `docs/V2_WEEK_TEST_PROTOCOL.md`

---

## Bottom line

**The week lost $151.53 on 142 closes (mean −$1.067, WR 25.4%, PF 0.47, t = −2.49,
95% CI [−1.91, −0.23]).** That is a statistically negative week, and it reverses the
prior week's +$81.48 — but the reversal is one bot, not the system: **CAB swung
+$123.16 → −$130.65 (−$253.81)** while ST was flat-to-slightly-negative.

Two pre-registered questions are now answerable, and both answers are unhelpful:

1. **The inverted-Ghost shadow is answered: no edge.** **1,266** decisive NATIVE signals
   since Sep 28, hit rate **61.8% (95% CI 59.1–64.4%)** against the protocol's
   predicted **66.3%** — the prediction lies outside the interval. Net of the $0.26
   spread, NATIVE loses **−$0.135/leg**; the "only version that could pay for itself",
   WIDE, loses **−$0.895/leg**. This is a concluded question, not a small sample.
2. **The guard must not be flipped to enforce.** 78% of ST rows and 24% of CAB rows
   are `WOULD_VETO` at the 2.5% threshold — exactly the §3c counter-evidence, now more
   severe for ST. §6 says: if ST or CAB appear, do not flip.

**The one thing that is genuinely broken is instrumentation, not strategy:** the V2
runner log now retains **6.4 hours**. I cannot verify C5 (clock integrity), reconstruct
a single incident from last week, or check any C3 probe. That is the top of my list.

---

## 1. The week in numbers

| window | n | net $ | mean $/tr | WR | PF | t | 95% CI on mean |
|---|---|---|---|---|---|---|---|
| **Oct 19–23** | **142** | **−151.53** | **−1.067** | 25.4% | 0.47 | −2.49 | [−1.91, −0.23] |
| Oct 12–16 | 128 | +81.48 | +0.637 | 38.3% | 1.35 | +0.83 | [−0.87, +2.14] |

By bot:

| bot | n | net $ | mean $/tr | WR | PF | t | prior-week net |
|---|---|---|---|---|---|---|---|
| **CAB** | 77 | **−130.65** | −1.697 | 19.5% | 0.30 | −2.74 | +123.16 |
| **ST** | 59 | −15.63 | −0.265 | 30.5% | 0.82 | −0.43 | −37.22 |
| GHOST (cache only) | 6 | −5.25 | −0.875 | 50.0% | 0.44 | −0.73 | −4.46 |

Ex-top-3 the week is **−$194.95** — this was not one bad trade, it was a broad loss.

**Weekly shape (net $ by ISO week):** W38 +55.04 · W39 +52.07 · W40 −174.19 ·
W41 −100.96 · W42 +75.99 · **W43 −151.53**. Volume halved after W40 (253 → ~132–142
closes/week) and has not recovered.

---

## 2. Where the money went

**Symbols — two instruments carry 86% of the loss:**

| symbol | n | net $ | mean $/tr | WR |
|---|---|---|---|---|
| XAUUSDm | 14 | **−78.42** | −5.60 | 28.6% |
| XAGUSDm | 11 | **−52.40** | −4.76 | 18.2% |
| USOILm | 22 | −16.96 | −0.77 | 36.4% |
| EURUSDm | 15 | −11.30 | −0.75 | 20.0% |
| GBPUSDm | 14 | −9.02 | −0.64 | 21.4% |
| AUDNZDm | 15 | −5.27 | −0.35 | 13.3% |
| EURGBPm | 9 | −4.43 | −0.49 | 11.1% |
| USDJPYm | 9 | −0.90 | −0.10 | 11.1% |
| BTCUSDm | 11 | +16.59 | +1.51 | 54.5% |
| ETHUSDm | 22 | +10.58 | +0.48 | 27.3% |

**Hold-time buckets — the 15–60 m cell is the anomaly of the week:**

| hold | n | net $ | mean $/tr | WR |
|---|---|---|---|---|
| 0–15 m | 19 | −11.05 | −0.58 | 21.1% |
| **15–60 m** | **27** | **−78.56** | **−2.91** | **0.0%** |
| 1–2 h | 39 | −18.07 | −0.46 | 35.9% |
| 2–6 h | 27 | −64.04 | −2.37 | 14.8% |
| 6 h+ | 30 | +20.19 | +0.67 | 46.7% |

**0 wins in 27 trades** is not a coin flip (p ≈ 7×10⁻⁹ under a fair coin). The cell is
15 CAB scheduled H4 closes and 12 ST broker stop-outs, spread across all 10 symbols —
it is a structural "opened, went straight against, died inside the hour" cohort, not a
symbol or bot artefact.

**Sessions (by entry hour) / direction:** ASIAN +9.26 (n=17) · LONDON −19.07 (n=12) ·
OVERLAP −65.55 (n=54) · NY −76.17 (n=59). BUY 91 / −$132.00 (mean −1.45) vs
SELL 51 / −$19.53 (mean −0.38).

---

## 3. By bot

### CAB — the whole week, and it is within its own variance

77 closes, −$130.65, mean −$1.70, WR 19.5%, PF 0.30. Exit mix: 52 scheduled
`runner_market_close` (−$115.70, WR 15.4%), 23 `CAB_REVERSAL` (−$29.48, WR 21.7%), 2
broker SL that had moved into profit (+$14.53). Closes cluster on the H4 boundary
(hour 0: 17, 4: 6, 8: 6, 12: 11, 16: 11, 20: 17), median hold 4.00 h.

**Read:** CAB's weekly net has a standard deviation of **$88.2** across W38–W43
(−58, +35, −27, +52, +118, −131). This week is **1.5σ** from its own mean of −$1.8.
Post-T0 CAB is **−$43.08 on 290 trades, t = −0.23** — indistinguishable from zero.
The prior week's +$123 was equally unremarkable. **CAB is a coin flip with a wide tail;
this week is not evidence that it broke, and last week was not evidence that it works.**
The concentration inside it (XAG −57.70 on 5, XAU −43.09 on 5, USOIL −24.78 on 10) is
the tail doing what tails do at this sample size.

### ST — the only statistically persistent loser, and it is not this week's story

59 closes, −$15.63, mean −$0.27, t = −0.43 — flat this week. But post-T0:
**−$279.77 on 226 trades, t = −3.13, CI [−2.01, −0.46]** — the one bot-level result on
this account that excludes zero. W41 was −$152.2, W40 −$74.7; this week merely stopped
bleeding.

Its exit split is a split personality:

| ST exit | n | net $ | mean $/tr | WR |
|---|---|---|---|---|
| DECAYING_TIMEOUT | 34 | **+37.47** | +1.10 | 50.0% |
| broker_SL | 23 | −52.88 | −2.30 | 0.0% |
| ST_LINE_FLIPPED | 2 | −0.22 | −0.11 | 50.0% |

**This is the sharpest V1/V2 divergence in the whole book.** V1's ST fired **zero**
DECAYING_TIMEOUT exits in the entire R3 window (Oct 5–23; last anywhere Oct 2); V2's ST
fires 34 in one week and that cohort is its only profitable one. The protocol's §2c
recorded `decaying_tolerance_bars` = **1 on V2 vs effectively 3 on V1** as a known,
deliberately unfixed divergence. The two ST books are therefore not comparable, and V1's
"ST exit reasons" conclusions do not transfer to V2.

> **Correction (2026-10-24):** the *values* above are right, the *cause* was not. It was
> not a configured divergence: `config/config.json` carries
> `"decaying_tolerance_bars": 3` for XAUUSDm and BTCUSDm, and **neither runner ever read
> that key** — V1 got 3 from `core/supertrend_bot.py:247`, V2 got 1 from
> `v2/bots/supertrend_bot.py:62`. Two dataclass defaults, one inert config key. Now wired
> for V2 as `st_decaying_tolerance_bars` (behaviour unchanged) and logged as `decay_tol=`.

### Ghost — the live book is dormant; only the shadow is still running

**`G_REV_V2` (the Ghost reversal leg) last closed a position on 2026-10-02 19:30:49** —
three weeks ago. `G_SCL_V2` stopped 2026-08-05. Only `G_CACHE_V2` still trades, and
barely: 6 closes this week (−$5.25), last on 2026-10-21. So V2's Ghost exposure is
effectively switched off, while the inverted shadow keeps generating ~265
signals/week against it.

---

## 4. Pre-registered question 1 — the inverted-Ghost shadow (ANSWER: no edge)

The protocol said the +6.3pp prediction needs ~460 decisive signals, i.e. ~2 weeks, and
that the WIDE variant needs ~624 legs (19 days) to be readable. Both thresholds are long
past.

| window | variant | decisive | hit rate | 95% CI | sum net $ | mean $/leg |
|---|---|---|---|---|---|---|
| this week | MIRROR_NATIVE | 265 | 57.4% | [51.4%, 63.3%] | −110.72 | −0.418 |
| this week | MIRROR_WIDE | 265 | 41.1% | [35.2%, 47.1%] | −1,084.85 | −4.094 |
| **all-time** | **MIRROR_NATIVE** | **1,266** | **61.8%** | **[59.1%, 64.4%]** | **−170.82** | **−0.135** |
| **all-time** | **MIRROR_WIDE** | **1,250** | **54.2%** | **[51.5%, 57.0%]** | **−1,119.11** | **−0.895** |

- The **66.3%** the design predicted sits **above** the all-time NATIVE CI upper bound
  (64.4%). The predicted edge is rejected. (NATIVE has 1,266 resolved legs and WIDE 1,250
  — 16 WIDE legs are still unresolvable, the residue of the old D1 in-flight loss; C2's
  `rows == 2 × signals` still does not hold all-time, though it does hold for this week.)
- The measured edge over the 60.0% null is **+1.8pp, CI [−0.9, +4.4]** — it cannot be
  distinguished from no edge, and at $0.26 spread per leg it is negative money.
- Geometry is exact, so the barrier accounting is right: 782 NATIVE wins at exactly
  `+0.66667R`, 480 losses at exactly `−1.0R`, and 4 TIME-expired partials (−0.05 to
  −0.50R) — nothing else. **The shadow is measuring what it claims to measure; the idea
  underneath it does not pay.**
- WIDE is not a scaling story either: 54.2% hit rate × scaled barriers still loses
  $0.895/leg because the win/loss asymmetry (1.0 R favourable vs 1.5 R adverse) eats the
  gross.

**Owner call: the inversion is answered negative. It should stop consuming shadow
capacity and be recorded as a closed experiment.** It is not a parameter problem — the
hit rate is short of the geometry's own breakeven.

---

## 5. Pre-registered question 2 — the risk guard (ANSWER: do not flip)

| | value |
|---|---|
| rows this week | 141 (span 10-19 00:59:47 → 10-23 20:00:47) |
| mode | `log` on all 141 — **0 `VETO` rows**, nothing blocked (as designed) |
| decisions | PASS 71 / WOULD_VETO 70 |
| `WOULD_VETO` by bot | **ST 46/59 (78%)** · CAB 18/76 (24%) · GHOST 6/6 (100%) |
| median `cost_pct_of_stop` | CAB **1.51%** · ST **4.36%** · GHOST **7.22%** |

§6 of the protocol: *"if ST or CAB rows appear as `WOULD_VETO`, do not flip — see §3c."*
78% of ST is far past that. The §3c counter-evidence has not weakened with more data; it
has sharpened (week 1 read ST 75%, now 78%). Enforcing 2.5% would veto three-quarters of
the ST book and a quarter of CAB — it is "switch ST off by proxy", not risk control.

**Owner call: the day-7 flip decision is 19 days overdue and the answer is no.** The
guard stays in `log`. I am not recalibrating the threshold either: §3c warns explicitly
that tightening below 2.5% starts cutting the best-performing gold cohort, and loosening
it to make the gate pass would be fitting the rule to the answer.

---

## 6. Instrumentation — what I can and cannot verify

This is the section that should worry us more than the P&L.

| item | state | consequence |
|---|---|---|
| **`logs/v2_unified_runner.log*`** | **retains 6.4 h** — 30.8 MB over 6 rotations, Oct 24 03:52 → 10:13, i.e. **4.9 MB/h** against a 5.2 MB rotation cap | **zero log coverage of the week.** C5 (no gap > 15 min), C3 probes, and any incident forensics are unverifiable. The retention is ~1 h per file. |
| `v2_exit_ledger.csv` | 68 of 142 closes this week | **CAB is effectively absent: 3 of 77 rows.** ST 59/59 and Ghost 6/6 are complete. Any CAB R/exit analysis from the ledger is impossible; the report's deal comments are the only source. |
| `v2_trade_ledger.jsonl` | 136 entries vs 142 closes | **not a gap** — the 6 difference is exactly the 6 CAB positions carried in from Fri Oct 16 and closed Mon Oct 19. Entry logging is complete. |
| `v2_session_log.csv` | 14,854 rows, **all `EQUITY_HEARTBEAT`** | by design, not a regression (the Oct 10 copy is heartbeat-only too) — but it cannot answer a single trade question. |
| `logs/v2_risk_guard.csv` | 141 rows vs 136 entries this week (≈1 per signal) | healthy, and the only per-trade telemetry that survived the week intact. |
| `logs/v2_shadow_inverted_ghost.csv` | 2,516 rows, every leg `RESOLVED` | healthy, geometry exact. |
| equity series | **none** | no V2 kpi ledger exists; the only equity figure is the report snapshot (3,657.42). Week-level drawdown is not measurable. |

The runner-log rotation is the one I would fix first: at 6.4 h of retention, **any future
week is as unverifiable as this one**, and the protocol's own rule is that a window whose
clock integrity cannot be checked does not count.

**Current state (2026-10-24 19:48 UTC):** the V2 runner is **down**. Its last line is
`account_info() → None | (-10001, 'IPC send failed')` at **2026-10-24 07:13:56 UTC**, 34 s
before the MT5 journal logged the expert removed and `shutdown with 0` (07:14:28/07:14:30
UTC) — the same terminal-close event that stopped the V1 runner. The terminal
was reopened at 11:58 UTC, but **the V2 runner has not been relaunched** — ~12.5 h idle,
nothing written to the log, shadow CSV or session log since. W15 is therefore not yet
being measured on this account.

---

## 7. Signal vs noise (so next week's read is not re-litigated)

- **Signal:** ST's post-T0 mean (n=226, t=−3.13); the inverted-shadow hit rate (n=1,266);
  the ST veto rate under the guard (46/59). All three have intervals that exclude their
  relevant null.
- **Noise:** CAB's −$130.65 (1.5σ of a bot with a $88 weekly σ and a post-T0 t of −0.23);
  XAU/XAG concentration (5 trades each); the single −$22.81 XAU close; and the prior
  week's +$123 CAB result, which is the same noise pointing the other way — not a
  turnaround, and not evidence that this week is a breakdown.
- **Structural, not noisy:** the 15–60 m bucket's 0/27. Worth a cohort definition, not a
  parameter change.
- **Unchanged:** the account opened at **$5,000.00** (2026-07-28) and holds **$3,657.42**
  equity now — **−26.9% lifetime**. No week in this review changes that trajectory in
  either direction; the book has been roughly flat-to-slowly-down since W40.

## 8. Limits

- One week, n=142, on a bot-level book whose per-bot weekly σ is $88–98. Only the pooled
  week mean and ST's post-T0 mean are readable; **no bot-level weekly result is.**
- The report lists closed positions only; positions open at export are not enumerated.
- **No V2 runner log exists for the week**, so nothing here is confirmed against the
  bot's own emitted events — every trade statement is from the broker report and the
  ledgers, and exit *type* is inferred from the MT5 out-deal comment.
- **Balance does not fully reconcile to the deal history:** the last closed deal leaves
  balance at **$3,641.85** (2026-10-23 20:58:09) but the report summary prints
  **$3,650.40** — **+$8.55 with no matching deal**. A balance change without a deal is a
  deposit/withdrawal or a server-side correction; it is not explained by anything in this
  export and I am not treating it as P&L.
- The shadow's `implied_usd_net` is a simulated $ figure at a fixed $0.26 spread; it
  assumes fills at barrier prices and one leg at a time.
- Ex-top-3, ex-symbol and bucket cuts are descriptive; they are not pre-registered tests
  and carry no multiplicity correction.
- Times are UTC (MT5 report). No parameter, config or process change was made to produce
  this review.
