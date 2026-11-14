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

The missing piece is **carry**: the swap/financing rate is a first-order P&L term on CFDs,
it is entirely absent from every backtest so far, and it is a documented risk premium that
is *not* a trend proxy. On this account it is directly measurable — `symbol_info()` exposes
`swap_long` / `swap_short` per symbol.

---

## 5. The program (standing, weekly cadence)

| phase | window | work | gate to pass |
|---|---|---|---|
| **P0** ✅ | done | data + stats + falsify H4 patterns and broad trend | (informational) |
| **P1** | W18 | carry: pull swap for the full symbol universe, build carry-sorted FX/metal book, test alone and with trend | SR > 0.3 net, DSR > 0.9, PBO < 0.5, positive in 2 of 3 eras |
| **P2** | W19 | combine trend + carry with correlation-aware weights; vol target 10%; walk-forward 2013→2026 | combo SR > each component, MDD < 20%, gate above |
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
   No EA is needed and no order is sent, but the terminal does start. Owner approval
   required, because D10 says nothing starts it automatically.
3. **Data proxies are imperfect.** Spot FX has no carry, continuous futures have no roll.
   The trend result is therefore a *lower bound* on futures trend and an *unknown* for
   FX carry. Carry must be measured from the broker, not inferred.
4. **Demo fills are optimistic.** Exness demo fills at the touch with no slippage model.
   Any live-readiness claim needs a slippage assumption; the 4×-cost column is the hedge.

---

## 7. What I need from you (three decisions)

1. **Demo balance → $100k.** Makes min-lot irrelevant and lets a 20-leg book exist.
2. **Symbol universe.** Approve pulling the full broker list (indices, metals, energies, FX,
   crypto) instead of the current 10-symbol whitelist — a diversified book needs the breadth.
3. **One terminal start (read-only)** to read `symbol_info()` swaps and contract specs, or
   defer carry to W19 and stay fully offline this week.

Until all three are answered, the work continues offline on the existing panels and the
runner stays down.

---

## 8. What I will *not* do

- I will not relaunch the CAB book. It is retired for measured reasons.
- I will not present the +0.65 trend Sharpe as an edge. The same session showed what happens
  when you decompose it.
- I will not tune a rule until it passes. The gate is the deliverable, not the strategy.
- I will not promise a profitable bot this month. I will promise that no rule reaches live
  capital without surviving the judge above — which is a different and more useful promise.
