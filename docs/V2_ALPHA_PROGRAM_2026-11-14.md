# V2 alpha program — 14 Nov 2026

**Owner-level answer to two questions:** does the "LLM agents are eating the market" story
change anything for us, and what is the actual process that ends with a bot that makes
money rather than one that explains why it didn't?

Companions: `docs/V2_ENTRY_RESEARCH_2026-11-14.md` (H4 screen), `docs/V2_REPLAY_2026-11-14.md`
(exit replay), `docs/V2_W18_PLAN.md` (this week).

---

## 1. The honest answer on LLM agents

The buzz is mostly a story about *who is trading*, not about *what works*.

What is real: agentic flows are large in crypto and DeFi, and short-horizon equity
strategies are crowded with automated flow. What is not real: an LLM reading the internet
gives anyone a forecasting edge in retail FX/metals/indices. There is no latency edge, no
order-flow data, no licensed news feed, and no proprietary dataset. A model that can explain
why EURUSD fell yesterday knows exactly what the market already priced.

What an LLM **genuinely** adds, and what I have been doing since the review started:

| capability | what it changed here |
|---|---|
| research throughput | 140 MB of broker HTML decoded, 25 years of data fetched and aligned in one session |
| measurement discipline | found that the ledger covered 10% of closes and the guard had been blind for two weeks |
| falsification at speed | killed two strategy families in a day with DSR/PBO instead of three months of demo |
| code correctness | caught the exit firing on the first adverse bar, which no log review had spotted |
| honest framing | refused to call a +$35 week an edge because two tickets were 307% of it |

The edge is not "being an LLM". The edge is **process**: broad data, cost awareness,
multiple-testing control, and a gate that can say no. That is what this document builds.

---

## 2. Why the last approach could never have worked

The book traded a 2-bar pattern on H4 bars of 4 symbols, with a stop of 2.5×ATR. That
configuration has three problems, and all three are now measured:

1. **Sample size.** 10 months × 4 symbols × ~11 trades/week gives ~150 *independent*
   observations. Detecting a Sharpe of 0.5 with 150 observations is not possible. Every
   conclusion drawn from that book was noise-fitting by construction.
2. **Cost ratio.** Spread was 0.3%–8.8% of R depending on symbol. At H4 the target move is
   a few ATR, so costs are 1–9% of the gross edge. Replayed: H4 entries gross
   **+0.011R**, net **−0.016R**.
3. **Wrong game.** A retail CFD account has no information edge at H4. It does have
   *patience* — the one advantage a small account has over a fund with quarterly reporting.

**Conclusion: the bot was trying to be a trader. The evidence says build an allocator** —
slow, diversified, volatility-targeted, and indifferent to intraday noise because it
rebalances monthly, not every four hours.

---

## 3. What was built today (and it is reusable)

### Data — free, cached, reproducible (`research/alpha/data.py`)

| panel | size | span | source |
|---|---|---|---|
| daily cross-asset | 8,184 rows × 22 assets | 2001-11 → 2026-11 | Yahoo chart API |
| crypto 4h | 20,243 bars × 10 pairs | 2017-08 → 2026-11 | Binance public API |

22 assets across 6 classes (5 indices, 7 FX, 3 metals, 2 energy, 3 bonds, 2 crypto,
plus DXY). That is **50× the statistical power** of the terminal cache.

### Statistics — `research/alpha/stats.py`

- **Deflated Sharpe** (Bailey & López de Prado): probability the SR survives N trials,
  with skew/kurtosis correction. This is what the old reviews were missing — a t-stat on 25
  configurations is not a result.
- **PBO / CSCV**: probability that the in-sample winner is below-median out of sample.
- Block-bootstrap CI on SR, max drawdown, and a summariser that always reports all of them.

### First two families tested — `screen_tsmom.py`, `robust_tsmom.py`

**Time-series momentum, 22 assets, daily, 60-day lookback, 10% vol target, costs on
turnover:**

| config | SR | 95% CI | t | MDD | DSR | PBO |
|---|---|---|---|---|---|---|
| L=60d, 10% | **+0.65** | [+0.25, +1.01] | +3.66 | −16.5% | **0.98** | **17%** |
| L=250d, 10% | +0.61 | [+0.26, +0.99] | +3.38 | −15.4% | 0.96 | — |
| L=120d, 10% | +0.36 | [−0.02, +0.73] | +2.01 | −26.9% | 0.63 | — |
| L=20d, 10% | +0.27 | [−0.11, +0.63] | +1.55 | −25.7% | 0.45 | — |

Cost sensitivity (L=60): gross 0.72 → base 0.65 → 2× 0.57 → 4× 0.43. Beta to SPX **−0.03**,
correlation **−0.09**, alpha **+4.21%/yr (t = +3.90)**. On the surface: a real,
uncorrelated, cost-tolerant edge. This is the classic trend result and it replicates.

**Then the decomposition, which is where it falls apart:**

| cut | SR | reading |
|---|---|---|
| ex-crypto, 20 assets | **+0.25** [−0.15, +0.64] | CI spans zero; DSR 0.35 |
| ex-crypto, 2× costs | **+0.16** [−0.24, +0.55] | nothing left |
| crypto only (2 assets) | +1.01 [+0.49, +1.50] | vs BTC buy&hold **0.79** |
| long leg only | +0.98 | the P&L |
| short leg only | **−0.23** | a drag, not crisis alpha |
| crypto share of P&L | **67.3%** | metals 14.4%, indices 10.0%, FX 6.5%, bonds −6.0% |

3-year blocks: 2005–07 **−0.44**, 2008–10 +0.82, 2011–13 +0.67, 2014–16 +0.91,
2017–19 **+1.36** (crypto bull), 2020–22 +0.71, 2023–25 +0.63.

**Verdict: the all-asset trend book is not alpha. It is a long-biased bet on assets that
trended up, 67% of it BTC/ETH, with a short leg that loses money.** The alpha-vs-SPX
statistic is real but it is describing *what happened*, not a mechanism that must persist.

The one clean positive: **high-frequency momentum is definitively dead on this account.**
Crypto 4h with a 1-day lookback scores **SR −1.44** (t = −4.36) — costs eat it alive. That
independently confirms the H4 screen and the −$144 fortnight. Any rule that trades four
times a day here starts at a structural disadvantage.

---

## 4. What the evidence says to build instead

Three properties, and each is a direct consequence of a measurement above:

1. **Slow.** Monthly rebalance, not H4. Turnover at 250-day lookback was 2.2%/day and
   costs were immaterial; at 20-day it was 7.7%/day and SR halved.
2. **Broad.** 20+ instruments, because the diversification *is* the Sharpe. 4 symbols
   cannot produce a portfolio, only a bet.
3. **Volatility-targeted and beta-aware.** Size each leg to a risk budget, cap gross
   exposure, and *declare* the long bias instead of pretending it is neutral. A short leg
   that loses money should not be in the book just because the textbook says "long/short".

The last candidate was **carry**: the swap/financing rate is a first-order P&L term on CFDs,
it is absent from every backtest above, and it is a documented risk premium that is not a
trend proxy. `symbol_info()` exposes `swap_long` / `swap_short` per symbol, so it is directly
measurable here. It was measured on 2026-11-15 across all 241 tradable symbols — and the
answer is no. §9 has the numbers.

---

## 5. The program (standing, weekly cadence)

| phase | window | work | gate to pass |
|---|---|---|---|
| **P0** ✅ | done | data + stats + falsify H4 patterns and broad trend | (informational) |
| **P1** | W18 | **benchmark test**: does long-only trend (the only arm that survives financing) beat a vol-matched static buy-and-hold basket? Plus reusable `financing.py`, plus P3 event-table collection | alpha > 0 vs benchmark with CI excluding zero, gate §10 |
| **P2** | W19 | combine whatever survives P1 with correlation-aware weights; vol target 10%; walk-forward 2013→2026 | combo SR > each component, MDD < 20%, gate above |
| **P3** | W20 | the LLM-native question: does text add information? Tag a public news archive (central-bank statements, CPI/NFP prints) and test 1–3 day drift | drift survives costs, n ≥ 100 events, stable across eras |
| **P4** | W21 | shadow: log-only signals on the live feed for 4 weeks, no orders | shadow tracks backtest within tolerance |
| **P5** | W22+ | demo live, 0.25× size, then scale with the same risk caps | 40+ trades, live SR within CI of shadow |

Every phase uses the same judge: forward returns in R, DSR with the true trial count, PBO,
block-bootstrap CI, and a drop-best-5% check. **A phase that fails is written down and
closed, not tuned.**

### Weekly cadence

- **Mon** — freeze the spec (parameters, costs, test window) *before* running anything.
- **Wed** — run it through the validator; record output verbatim.
- **Fri** — one-page read: what passed, what died, what trades Monday.

---

## 6. Constraints that are now visible, and the fix

1. **Account size distorts the book.** At $3.5k, 0.01 lots on XAU is 2.7% risk, which is why
   6 symbols were dropped for "risk-fit". On a $100k demo the same lot is 0.09% and the
   instrument set stops being an artefact of balance. **Recommendation: set the demo balance
   to $100k.** This is a demo setting, reversible, and it removes the single biggest
   distortion in the current config.
2. **Swap data needs one read-only terminal session.** `symbol_info()` is a terminal API.
   No EA is needed and no order is sent, but the terminal does start. **Done 2026-11-15**
   on owner approval: 241 tradable symbols pulled, terminal shut down again; no chart
   profiles exist on this install, so nothing can auto-load.
3. **Data proxies are imperfect.** Spot FX has no carry, continuous futures have no roll.
   Broker swap was the fix for that gap, and it turned out to close the question rather than
   open it — see §9. The trend result is a *lower bound* on futures trend and, on this
   broker, an unreachable one for long-biased books.
4. **Demo fills are optimistic.** Exness demo fills at the touch with no slippage model.
   Any live-readiness claim needs a slippage assumption; the 4×-cost column is the hedge.

---

## 7. Decisions — status

All three were answered on 2026-11-15.

| # | decision | status |
|---|---|---|
| 1 | demo balance → $100k | **approved**, but only the Exness portal can execute it — still pending as an owner action |
| 2 | full broker universe | **approved and done**: 241 tradable symbols pulled read-only |
| 3 | one read-only terminal start for `symbol_info()` | **approved and done**; terminal shut down afterwards, no orders, no EA |

What that bought: the swap table in §9, which removed carry as a strategy and removed the
trend book's apparent edge. The remaining owner action is the balance change; the work
continues offline on the existing panels either way, and the runner stays down.

---

## 8. What I will *not* do

- I will not relaunch the CAB book. It is retired for measured reasons.
- I will not present the +0.65 trend Sharpe as an edge. The same session showed what happens
  when you decompose it.
- I will not tune a rule until it passes. The gate is the deliverable, not the strategy.
- I will not promise a profitable bot this month. I will promise that no rule reaches live
  capital without surviving the judge above — which is a different and more useful promise.

---

## 9. Financing, measured: carry is dead and the neutral pivot is falsified

This section was written *after* §5's original P1. The plan said "pull the broker's swap
rates and build a carry book". The rates were pulled (241 tradable symbols, read-only
`symbol_info()`, terminal shut down). The result does not support a carry book, and it also
removes the short-side/market-neutral pivot that was going to replace it.

### 9.1 What the broker actually charges

Swap is quoted in **points per day**. Annualised as a fraction of notional:
`swap_points x point x 365 / price`. Sanity check: EURUSDm comes out at -1.85%/yr, which
matches the EUR/USD rate differential - so the conversion is right and the number is real.

| symbol | long | short |
|---|---|---|
| BTCUSDm | **-9.11%** | 0.00% |
| ETHUSDm | -9.13% | 0.00% |
| USTECm | -8.32% | 0.00% |
| US500m | -7.83% | 0.00% |
| DE30m | -6.19% | 0.00% |
| XAGUSDm | -4.57% | 0.00% |
| XAUUSDm | -4.43% | 0.00% |
| USDCHFm | 0.00% | -4.48% |
| USDJPYm | 0.00% | -3.18% |
| EURUSDm | -1.85% | 0.00% |
| GBPUSDm | -0.36% | -0.39% |

**The structure is one-sided: positive carry is zeroed, negative carry is charged in full.**
Not a single symbol on this account pays the holder a credit. Two symbols came back with
absurd values (nat gas -206%/yr long, oil -72%/yr short) and are treated as unit artefacts
and excluded, with a printed warning.

Consequence: **carry cannot be harvested here.** The premium exists in the market and the
market-maker keeps it. The planned P1 carry book is therefore cancelled before it was built -
which is the gate working, not a wasted week.

### 9.2 What that does to the trend book

Same 60-day / 10%-target book as §3, now with real financing on the held side:

| variant | SR | 95% CI | t | ret/yr | MDD | DSR |
|---|---|---|---|---|---|---|
| 22 assets, spread only | +0.65 | [+0.25, +1.01] | 3.66 | +3.96% | -16.5% | 0.98 |
| **22 assets, + real swap** | **+0.48** | [+0.09, +0.85] | 2.71 | +2.94% | -21.7% | 0.85 |
| 22 assets, + swap, 2x costs | +0.41 | [+0.01, +0.77] | 2.31 | +2.50% | -23.9% | 0.74 |
| ex-crypto, spread only | +0.25 | [-0.15, +0.64] | 1.27 | +1.15% | -16.5% | 0.35 |
| **ex-crypto, + real swap** | **+0.01** | [-0.39, +0.40] | 0.05 | +0.04% | -21.7% | 0.05 |
| ex-crypto, + swap, 2x costs | -0.08 | [-0.48, +0.31] | -0.40 | -0.36% | -23.9% | 0.02 |

Financing drag **+1.02%/yr = 26% of gross** at a mean gross exposure of 0.98x. The book is
long 56% of the time, and that is exactly the side that pays.

### 9.3 The legs, separated - this is the part that kills the pivot

The replacement plan was "short-side and market-neutral slow strategies, because shorts pay
zero financing". Measured:

| leg | spread only | + real swap | CI | DSR |
|---|---|---|---|---|
| long-only, 22 assets | +0.96 | **+0.80** | [+0.41, +1.17] | 1.00 |
| long-only, ex-crypto | +0.52 | **+0.27** | [-0.10, +0.66] | 0.38 |
| short-only, 22 assets | - | **-0.19** | [-0.60, +0.15] | 0.00 |
| short-only, ex-crypto | - | **-0.25** | [-0.68, +0.17] | 0.00 |

Two things are true at once, and they point in opposite directions:

1. **Shorts are free but they do not work.** -0.19 to -0.25 with the CI covering zero in a
   book that pays no financing on that side. Being untaxed does not create an edge.
2. **Longs work but they are taxed.** The entire P&L of the trend family is the long leg,
   and it pays 4-9%/yr for the privilege. Ex-crypto it does not survive the tax: 0.27 with
   the CI touching zero, DSR 0.38 - fails the gate.

The only configuration that clears financing is **long-only including crypto: SR 0.80,
+3.69%/yr, MDD -11.7%** - and that is not alpha. It is crypto beta wearing a trend filter:
crypto is 67% of the family's P&L, crypto-only is 1.01 versus **0.79 for simply holding BTC**,
and the reason it survives a -9.11%/yr financing charge is that the underlying trend premium
is large, not that the rule is clever.

**So the pivot in the original W18 plan is dead on arrival.** Short-side: measured, negative.
Market-neutral: pays the long-side financing while earning a short-side edge that does not
exist. Writing this down before spending a week building it is what the gate is for.

### 9.4 What is left

Not "find another pattern". Three doors, and only one of them is a strategy door:

1. **Declare the beta.** Long-only, vol-targeted, broad, monthly - an allocator that says
   out loud "I am long risk assets and I size by volatility". Measurable, cheap, honest,
   and it is what most retail accounts actually end up with. Its benchmark is not zero, it is
   a static buy-and-hold basket; that comparison is not yet run.
2. **Buy information, not patterns.** The only place an LLM adds information rather than
   code: event/text drift (P3). Untested, and it does not pay financing if signals are
   short-lived.
3. **Stop.** A legitimate outcome. A demo account that trades nothing loses nothing.

The W18 plan is rewritten around door 1's benchmark test and door 2's data collection.
Nothing here justifies capital.
