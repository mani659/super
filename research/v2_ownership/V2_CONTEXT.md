# V2 — ownership baseline and trade analysis

**Owner:** this session (V2 detached from V1 by instruction).
**Written:** 2026-11-01, before the W45 open.
**Scope:** V2 only — `v2_unified_runner.py`, `v2/`, account **474228887** (Exness-MT5Trial15).
**Sources:** `v2/ReportHistory-474228887.html` (fresh export 2026-11-01 12:26, true UTC),
`v2_exit_ledger.csv`, `logs/` (runner log, risk guard, inverted shadow), `research/v2_w14/`,
`research/v2_ownership/raw/`.
**Status:** analysis only. No order, no config change, no restart was performed for this document.

---

## 0. Headline

| | |
|---|---|
| Account equity now | **$3,591.23** (balance $3,616.06) |
| Starting balance | $5,000.00 (first deal 2026-08-03) |
| Closed net, all 3,951 positions | **−$1,354.57** |
| Peak → trough (closed balance) | $5,115.78 → $3,516.84 = **−31.8%** (trough 2026-10-29 20:10) |
| Last complete week (W44, Oct 26–30) | 117 closes, **−$35.15** |
| Week before (W43) | 142 closes, **−$151.53** |
| Commission + swap, entire history | **$0.00** (demo trial account) |

Three of the four live strategies have measured **negative** expectancy. The fourth (CAB) is
statistically **zero**, and all of its profit comes from 31 trades out of 362.

---

## 1. What V2 is, as built

| Component | File | Role | State |
|---|---|---|---|
| Runner | `v2_unified_runner.py` (818 lines) | tick loop, switches, risk guard, inverted shadow, session log | running until 2026-11-01 12:26 (terminal closed) |
| SuperTrend | `v2/bots/supertrend_bot.py` (1,123 lines) | M15 SuperTrend, K-means factor per symbol, cluster trend, decay exit | **on** (`supertrend_enabled: true`) |
| CAB | `v2/bots/cab_bot.py` (381 lines) | H4 inversion, 1×ATR(H4) stop, no TP, reversal close | **on** (`cab_enabled: true`) |
| Ghost | `v2/bots/ghost_bot.py`, `ghost_cache.py` | grid / sniper legs 201/202/204 | 201 **off**, 202 **off**, 204 **on** |
| Execution | `v2/execution/` | gateway, router, trade manager (BE+$5 at 1R, trailing 1R behind MFE, H1 invalidation), exit ledger | live |
| Config | `config/config.json` | shared with V1 — switches, symbols, risk guard, shadow | **shared, not detached** |

**V1 coupling that still exists.** `v2/` imports nothing from `core/` or `cab_super/` — the code
is already separate. What is *not* separate:

1. `SWITCHES_CONFIG_PATH = config/config.json` (`v2_unified_runner.py:145`) — the same file V1
   reads. A switch flip today stops both books.
2. `v2_exit_ledger.csv` and `v2_session_log.csv` live at the repo root, next to V1's files.
3. The weekly decay probe reads the **V1** `logs/supertrend_*.log` price series. If V1 stops,
   that research routine stops.

---

## 2. The trade record

### 2.1 By bot, all-time

| bot | n | net $ | mean $/tr | WR | PF | t | 95% CI on mean |
|---|---|---|---|---|---|---|---|
| CAB (H4 inversion) | 1,275 | −170.69 | −0.134 | 31.7% | 0.96 | −0.34 | [−0.90, +0.63] |
| **ST (SuperTrend)** | **516** | **−281.09** | **−0.545** | 37.6% | 0.69 | **−1.92** | **[−1.10, +0.01]** |
| GHOST_CACHE (204) | 61 | −53.79 | −0.882 | 47.5% | 0.42 | **−2.50** | [−1.57, −0.19] |
| **GHOST_REV (old grid)** | **2,080** | **−838.38** | −0.403 | 50.1% | 0.73 | **−4.49** | [−0.58, −0.23] |
| GHOST_SCL | 15 | −10.61 | −0.707 | 46.7% | 0.44 | −1.36 | [−1.72, +0.31] |
| OTHER (manual/test) | 4 | −0.01 | — | — | — | — | — |

### 2.2 Weekly (ISO weeks)

| week | span | n | net $ | mean | WR | split |
|---|---|---|---|---|---|---|
| W32 | 08-04..08-09 | 367 | −53.80 | −0.147 | 48.2 | CAB +145, GHOST_REV −185 |
| W33 | 08-10..08-16 | 518 | −403.89 | −0.780 | 44.6 | CAB −204, GHOST_REV −200 |
| W34 | 08-17..08-23 | 528 | −129.52 | −0.245 | 49.2 | CAB −37, GHOST_REV −83 |
| W35 | 08-24..08-30 | 478 | −141.93 | −0.297 | 45.2 | CAB +53, GHOST_REV −177 |
| W36 | 08-31..09-06 | 414 | +39.36 | 0.095 | 49.8 | CAB +13, GHOST_REV +30 |
| W37 | 09-07..09-13 | 355 | −395.42 | −1.114 | 33.8 | CAB −190, ST −110 |
| W38 | 09-14..09-20 | 252 | +55.04 | 0.218 | 42.1 | CAB −58, ST +126 |
| W39 | 09-21..09-27 | 251 | +52.07 | 0.207 | 40.6 | CAB +35, ST +58 |
| W40 | 09-28..10-04 | 253 | −174.19 | −0.688 | 32.8 | CAB −27, ST −75 |
| W41 | 10-05..10-11 | 132 | −100.96 | −0.765 | 36.4 | CAB +52, **ST −152** |
| W42 | 10-12..10-18 | 130 | +75.99 | 0.585 | 37.7 | CAB +118, ST −37 |
| W43 | 10-19..10-25 | 154 | −141.97 | −0.922 | 26.0 | CAB −119, ST −18 |
| **W44** | **10-26..10-31** | **119** | **−35.35** | **−0.297** | 33.6 | **CAB +49, ST −72, GHOST −12** |

Volume halved after W40 (253 → 119/week) and has not recovered.

### 2.3 Since the Sep 28 change set (T0)

| cohort | n | net $ | mean | WR | t | 95% CI |
|---|---|---|---|---|---|---|
| post-T0 all | 782 | −431.59 | −0.552 | 32.9% | −1.71 | [−1.19, +0.08] |
| CAB | 362 | **+17.71** | +0.049 | 30.4% | **0.08** | [−1.19, +1.29] |
| ST | 279 | **−353.99** | −1.269 | 32.6% | **−3.61** | [−1.96, −0.58] |
| GHOST_CACHE | 29 | −20.92 | −0.721 | 51.7% | −1.74 | [−1.53, +0.09] |
| GHOST_REV | 112 | −74.39 | −0.664 | 36.6% | −1.81 | [−1.38, +0.05] |

ST is the only bot whose post-T0 interval excludes zero, and it has got worse with two more weeks
of data (−$279.77 on 226, t −3.13 at the W43 review → −$353.99 on 279, t −3.61 now).

---

## 3. Why ST loses — three separate mechanisms

### 3.1 The exit geometry is inverted

| ST exit path | n | net $ | mean $/tr | WR | avg R | median hold |
|---|---|---|---|---|---|---|
| DECAYING_TIMEOUT | 295 | **+364.26** | +1.235 | 56.9% | **+0.17 R** | 1.35 h |
| broker SL | 195 | **−678.43** | −3.479 | 6.7% | **−0.82 R** | 0.50 h |
| DEAD (line flip / churn) | 18 | −41.36 | −2.298 | 27.8% | −0.36 R | 0.87 h |
| broker TP (5×ATR) | 7 | +65.35 | +9.336 | 100% | **+4.37 R** | 4.14 h |
| **total** | **516** | **−281.09** | | | | |

Average winner **+0.17 R**, average loser **−0.82 R**. At that ratio the book needs an ~83% win
rate to break even; it produces 60% on the decay path and 0% on the stop path. The 5×ATR take
profit is the only exit that pays properly and it fires 7 times in 516 closes.

### 3.2 Two metals carry 84% of the loss, because min-lot forces over-risk

| symbol | n (post-T0) | net $ | mean $/tr | median risk $ | mean R |
|---|---|---|---|---|---|
| XAUUSDm | 16 | **−134.68** | −8.42 | **17.11** | −0.46 |
| XAGUSDm | 23 | **−163.50** | −7.11 | **16.23** | −0.17 |
| all other 8 | 240 | −55.81 | −0.23 | 0.64–7.19 | — |

Metals = **39 trades, −$298.18 = 84%** of ST's post-T0 loss. The cause is arithmetic, not
prediction: at $3.6k equity a 0.01-lot gold position with a 2.5×ATR stop risks **$17 = 0.47%** of
equity, while AUDNZD at 0.01 lot risks **$0.64 = 0.02%** — a 27× spread in risk per trade that
the sizing code cannot remove, because 0.01 lot is the floor. The bot is *forced* to over-bet the
two instruments that dominate the P&L.

Excluding the metals, ST post-T0 is −$55.81 on 240 (−$0.23/trade): still negative, i.e. removing
the over-risk does not create an edge, it only stops the bleeding.

### 3.3 The entry itself carries no information

The W14 placebo test (`research/w14_placebo/W14_PLACEBO_SUMMARY.md`, pre-registered, seed 20261026)
ran the real BUY entries and 2,000 matched random-entry placebos through the same exit simulator:

- real mean −0.1592 R vs placebo p95 **+0.1558 R** → real sits at the **0.9th percentile**: 99.0% of
  random-time entry sets beat the actual SuperTrend entries;
- vs trend-up-only placebos (C): **5.5th percentile** — the breakout trigger adds nothing beyond
  "being in an uptrend";
- K-means factor selection vs fixed 2.0/3.0/4.0: **no difference** (diff −0.0029 R against a
  CI half-width of 0.0963 R) — it fires 2,839 signals vs 887–1,161 and earns the same per signal;
- fixed-hold with no stops beat the live `2×ATR(M15)` / `5×ATR(M30)` geometry by **+0.115 R/trade**.

This is the load-bearing result: **no parameter change inside the existing ST can fix it**, because
there is nothing in the entry to tune.

### 3.4 The decay exit is doing real work, but the parameter question is now closed

Pooled W14+W15 (`research/v2_w14/raw/probe_decay_20261019_20261031.txt`, n=65 decay closes of 112
ST closes, price path from V1 logs, offset proven +3 h):

| horizon | delta (hold − exit), mean R | t |
|---|---|---|
| +30 m MTM | +0.005 | +0.09 |
| +1 h MTM | **−0.146** | −1.92 |
| +2 h MTM | **−0.225** | −2.14 |
| +4 h MTM | **−0.315** | −2.14 |
| hold to SL / +4 h | **−0.298** | −2.64 |

Negative delta = the exit beat holding. 31 of 65 would have hit the original stop inside 4 h
(−0.967 R each avoided); the other 34 gave up +0.313 R. **The exit is protective and it is
correctly tuned at tolerance = 1.**

The W15 pre-registered rule for raising it (pooled n ≥ 60; mean delta at +1 h ≥ **+0.20 R** with
CI excluding 0; cohort positive ex-top-3) is **not met**: delta is −0.146 R (wrong sign),
ex-top-3 is −$2.38. **Decision: `decaying_tolerance_bars` stays at 1.** The cohort's headline
+$34.05 is three trades.

Caveat that matters: the decay cohort is only "positive" because it avoids stops. Its own average
winner is +0.17 R. The exit is a good brake on a car with no engine.

---

## 4. CAB — zero expectancy, entirely tail-driven

Post-T0, 362 closes, **+$17.71**, mean +$0.049, t = 0.08. Not an edge; not a bleed.

| CAB exit path | n | net $ | mean $/tr | WR | median hold |
|---|---|---|---|---|---|
| scheduled close (blank deal comment) | 206 | **−447.71** | −2.173 | 18.4% | 4.00 h |
| CAB reversal close (`CAB_REV_CLOSE_V2`) | 125 | +18.70 | +0.150 | 36.8% | 8.00 h |
| broker stop, trailed into profit | 31 | **+446.72** | **+14.410** | **83.9%** | 9.76 h |

All of CAB's P&L comes from 31 trades that escaped the scheduled close and were carried by the
trade manager's trailing stop. The 206 scheduled closes lose $448. Top 10 trades = **+$524**, i.e.
2,962% of net.

This is either (a) the only genuinely positive-skew mechanism in the book, or (b) survivorship: the
positions that survive to 9.76 h are, by construction, the ones that moved. With n=31 and one
symbol cluster (XAG +110.7, +103.0, +62.9; XAU +51.1, +47.6) it cannot be distinguished from luck.
**No verdict is available at this sample size** — but the structural question it raises (why does the
scheduled H4 close lose while the trailing exit wins?) is the single most interesting thing in the
V2 book.

---

## 5. Ghost

- **GHOST_REV:** 2,080 closes, **−$838.38**, t = −4.49. The largest single loss in the account.
  Last close **2026-10-02 19:30:49**; it has been off since. Correct decision, should stay off.
- **GHOST_CACHE (204):** 61 closes, −$53.79, t = −2.50; W44 −$12.36 on 6. Still enabled.
- **Ghost 201/202:** already off in `config/config.json`.
- The inverted-Ghost shadow (R1) was concluded negative in the W43 review: 1,266 decisive legs,
  61.8% hit rate against a 66.3% prediction, −$0.135/leg. It still writes ~265 signals/week.

---

## 6. Costs

Commission **$0.00** and swap **$0.00** on every one of the 3,951 closed positions. This is a
trial/demo account with zero funding cost. **Every number in this document is therefore a
best case**: a real account with swap on a 60-hour gold or index hold and a spread wider than the
trial feed would be strictly worse. Two CAB winners were held 58.5 h and 15.8 h.

---

## 7. Instrumentation — what I can and cannot trust

| item | state | consequence |
|---|---|---|
| `logs/v2_unified_runner.log*` | **23.0 h retained** (6 × 5.2 MB, 1.3 h per segment, Oct 31 10:28 → Nov 1 09:26 UTC) | no W44 log exists. No incident can be reconstructed, no clock check (C5) is possible. |
| `v2_exit_ledger.csv` | 214 rows, Oct 12–31; **ExitReason is derived from realised R, not from the bot** | every row except 2 has `BrokerClosed=True`, and the reason is `TP` if R>0 / `SL` if R<0 / `BE_SCRATCH` if \|R\|≤band. Example: ticket 2633250790 closed `DECAYING_TIMEOUT` in the report is `BROKER_TP` in the ledger. **Exit-path analysis must use the report's deal comment; the ledger cannot answer it.** |
| ledger coverage | ST 49/49 complete, **CAB 7 of 63 in W44** | CAB R/exit analysis from the ledger is impossible. |
| `v2_session_log.csv` | all rows `EQUITY_HEARTBEAT` | cannot answer a single trade question. |
| equity series | none | drawdown is reconstructed from the deals table's balance column only (closed-trade basis, no intraday equity). |
| risk guard | 1,169 rows, W44 121 (59 WOULD_VETO / 62 PASS), mode `log` | consistent with the W43 finding; must not be flipped. |

---

## 8. NP-1 shadow — running, but its number is not yet evidence

`np1/np1_shadow.py` + `np1_daily.py` have been running since Oct 17 (two daemons are alive now).
Cumulative shadow P&L **+$163.51** over 15 daily snapshots (+2.6% on $6,256).

Three problems before that number can be used:

1. **Accounting bug.** The counterfactual loop skips any symbol that is not in today's `active`
   set (`if s not in active: continue`). A position whose 1/60/120-bar score crosses to zero is
   dropped and **its P&L is never realised** — the cumulative P&L silently forgets closed legs.
2. **No costs.** Swap and spread are logged in the feasibility table but never charged to the
   counterfactual.
3. **Wrong account.** It reads `mt5.account_info()` from whichever terminal is connected — the
   numbers above are computed on **V1's** equity ($6,256), not V2's ($3,591).

Its gate (from `docs/NEW_PLAN_NP1_PORTFOLIO_TREND.md`) is ≥200 shadow trades or 3–4 weeks with a
bootstrap LB > 0 — neither is close. Statistically +2.6% over 15 days at a 10% vol target is ≈1σ,
i.e. indistinguishable from zero.

Feasibility output is nonetheless useful and correct: at min lot, **XAUUSDm (0.73% equity/day) and
XAGUSDm (0.94%) are already over the 0.5% per-trade cap** and are correctly excluded; the eight
remaining instruments size at 0.03–0.25%.

---

## 9. What the evidence rules out

1. **Tuning SuperTrend.** Entry has no predictive content (placebo, 0.9th percentile); K-means adds
   nothing over a fixed factor; the geometry loses to a stopless hold. No parameter inside ST can
   create an edge that the entry does not have.
2. **Raising `decaying_tolerance_bars`.** Pre-registered test failed on sign and on ex-top-3.
3. **Enforcing the risk guard at 2.5%.** 78% of ST and 24% of CAB would be vetoed — switch-off by
   proxy.
4. **The inverted-Ghost idea.** 1,266 legs, hit rate below the geometry's own breakeven.
5. **Faster exits, more symbols, more leverage.** The loss is not concentrated in a time-of-day,
   a session or a hold bucket; it is in the entry and in the min-lot risk floor.
6. **Adding more SuperTrend-like breakout entries on 9 instruments** — that is the same hypothesis
   the placebo already rejected.

## 10. What the evidence leaves open

1. **CAB's trailing-stop cohort** (31 trades, +$14.41 mean, 84% WR) — the only positive-skew
   mechanism observed. Needs a definition and a test, not a belief.
2. **A slow, diversified, volatility-targeted trend portfolio** (NP-1) — the only family with
   external evidence, and the only one whose sizing naturally *excludes* the metals that break
   min-lot risk. Currently unproven and mis-measured.
3. **Something the book has never tried** — the current suite is three variations of "enter on a
   momentum flip, exit on a stop". A genuinely different hypothesis (mean reversion at a fixed
   session time, volatility-regime carry, etc.) has no data against it yet, only the cost of
   testing it properly.

## 11. Files

- `research/v2_ownership/raw/v2_full_analysis.txt` — full ledger (sections A–J)
- `research/v2_ownership/raw/v2_anatomy.txt` — risk, costs, cohorts
- `research/v2_ownership/v2_full_analysis.py`, `v2_anatomy.py` — re-runnable, read-only
- `research/v2_w14/raw/probe_decay_20261019_20261031.txt` — pooled decay decision
- `research/w14_placebo/W14_PLACEBO_SUMMARY.md` — entry-information test

## 12. Actions taken on this evidence (2026-11-01, after the analysis)

Recorded here so the analysis and the response stay in one place; the decision record is
[docs/V2_OWNER_DECISION_2026-11-01.md](../../docs/V2_OWNER_DECISION_2026-11-01.md).

| action | scope |
|---|---|
| V2 detached to its own config (`config/v2_config.json`) | V2 only; `config/config.json` untouched for V1 |
| SuperTrend entries **off** | V2 only; open positions still managed |
| Ghost 204 **off** | V2 only |
| CAB unchanged, still live | V2 only |
| NP-1 shadow accounting rewritten, series restarted, gate frozen | `np1/`, shadow only, no orders |

## 13. Limits

- One report export; positions open at export (floating −$24.83) are not enumerated.
- Exit path is taken from the out-deal comment; 2 positions have no matched out-deal.
- Drawdown is closed-balance only; intraday equity high/low is not available.
- All comparisons are descriptive; only the decay probe and the placebo were pre-registered.
- The account has zero commission/swap; live costs would reduce every result.
- The V2 runner log retains 23 h, so no W44 claim here is confirmed against the bot's own events.
- Nothing in this document was pre-registered except the decay decision and the placebo test;
  everything else is descriptive and carries no multiplicity correction.
