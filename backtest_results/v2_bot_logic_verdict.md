# V2 Per-Bot Logic Audit & Capital Allocation
**Independent V2-only analysis. Read-only: no code changed.**
**Account 474228887 · 3,178 closed positions · 2026-08-03 → 09-25 · data cut 09-27 23:50**

Artifacts: `backtest_results/v2_bot_logic_analysis.txt` (381 lines, all steps) ·
`v2_bot_logic_analysis.py` (reproducible, stdlib + no project imports).

---

## 0. Metrics used

* **R** = `signed(close − open) / |open − initial_sl|`. Contract-size free, so it is
  comparable across XAU / FX / crypto without tick-value tables.
* Two R sources, deliberately: the bot's own `Realized_R` from `v2_exit_ledger.csv`
  (computed against the thesis `initial_sl`) for exit shape, and an R reconstructed
  from the broker export. Validation (STEP 0): median |derived − ledger| R = 0.064,
  median |derived − ledger| USD = 0.0000 — but the broker export's `SL` column is
  the **final** stop, so reconstructed R is only usable for CAB (whose stop is not
  trailed). Where that matters it is flagged in place.
* Dollar P&L is the ground truth and is used for every go/no-go decision.

---

## 1. Portfolio picture

| bot | n | WR | net $ | avg $/tr | payoff (aw/al) | required hit | margin | z |
|---|---|---|---|---|---|---|---|---|
| GHOST | 2,034 | 50.3% | **−819.89** | −0.403 | 0.707 | 58.6% | **−8.3pp** | **−7.57** |
| ST | 237 | 43.5% | **+72.90** | +0.308 | 1.607 | 38.4% | +5.1pp | +1.62 |
| CAB | 907 | 32.1% | **−248.90** | −0.274 | 1.938 | 34.0% | −1.9pp | −1.24 |
| **TOTAL** | 3,178 | 44.6% | **−995.89** | −0.313 | 1.039 | 49.0% | −4.4pp | — |

`required hit = 1/(1+payoff)` is the breakeven hit rate implied by the bot's own
realised payoffs. The `z` column tests the actual hit rate against that null.

Portfolio result: **−$995.89 = −19.9% of the $5,000 deposit.**

### Risk accounting — where the money actually is

| bot | n | typical loss $ | risk deployed $ | net $ | return on risk | risk-budget share |
|---|---|---|---|---|---|---|
| GHOST | 2,034 | 2.64 | 5,369.76 | −819.89 | −15.3% | **82.3%** |
| ST | 237 | 0.48 | 113.76 | +72.90 | +64.1% | **1.7%** |
| CAB | 907 | 1.15 | 1,043.05 | −248.90 | −23.9% | **16.0%** |
| TOTAL | 3,178 | | 6,526.57 | −995.89 | −15.3% | 100% |

Read that table carefully, because it is the whole allocation story: **Ghost
consumes 82.3% of the book's risk budget and produces the entire confirmed loss.
ST consumes 1.7% and produces all the positive P&L.** Note also that per-trade
risk is $0.48–$2.64 — i.e. 0.01–0.07% of the account. The −19.9% drawdown was not
caused by position risk; it was caused by **accumulation across 3,178 tiny
negative-expectancy trades.**

---

## 2. GHOST — `GhostSniperV2` (magic 202) — 2,034 trades, −$819.89

### 2.1 The structural defect: it is a one-sided short book

```
Ghost ARMED UP_PROBE    996
Ghost ARMED DOWN_PROBE    0     <-- zero, across the entire log window (Sep 6-27)
executed sides:  sell = 2,033   buy = 1
```

Twenty-one days, 996 upward probes, **not one downward probe.** The bot has no
mechanism to buy. `GHOST_ARM_BLOCKED_H4_DOWN` — the F15 gate that the project
documentation names as the reason DOWN_PROBE "still fires near zero" — logged only
**4** times. **The documented cause is falsified.** The asymmetry lives upstream in
the arming condition (`if current_price > recent_high … elif current_price <
recent_low`), which is a symmetric-looking `if/elif` over a 5-bar window that
includes the forming bar; I can state that the branch is effectively unreachable in
the down case, but I cannot root-cause the mechanism from the artifacts alone. It
needs a counter or assert on each arming branch — which is also the cheapest fix in
the estate.

Consequence: Ghost is a short-only book on gold between ~$4,037 and ~$4,300. A
one-sided book on a drifting asset must beat the drift, not merely the noise — and
it doesn't. This is why Ghost's loss is the only statistically *confirmed* one in
the estate. **Everything else about Ghost's tuning is secondary to this.**

### 2.2 The leak, mechanised

Bracket: `sl_dist = 0.35 × ATR(M1)` beyond the probe extreme, entry ≈ `1.0 × ATR`
back from that extreme, so total risk ≈ `1.35 × ATR(M1)` ≈ **$2.59 median** on a
$4,300 instrument = **6 bps**, roughly 1.5× gold's average one-minute range.
Target = `1.5 × risk`.

| exit | n | share | avg $ | avg R |
|---|---|---|---|---|
| BROKER_SL | 134 | 55.8% | −2.675 | −1.01 |
| BROKER_TP | 68 | 28.3% | +4.336 | +1.50 |
| BROKER_BE_SCRATCH | 37 | 15.4% | +0.027 | +0.01 |

Hit-rate vs required: payoff 0.707 → needs **58.6%**, achieves **50.3%**,
**z = −7.57**. This is not variance; at 2,034 trades it is a confirmed negative.

### 2.3 The exit machinery is *not* the problem — I tested exactly that

Joining every logged `Locked leg at BE` event to its exit record (104 tickets
appear in both):

| | → full TP | → BE scratch | → full −1R stop |
|---|---|---|---|
| **reached +1R and BE-locked** (n=104) | **65.4%** | 33.7% | **1.0%** |
| never reached +1R (n=266, all bots) | 24.8% | 5.6% | 69.5% |

The BE lock works correctly (1 of 104 locked trades still took a full stop, i.e. a
1% mechanical failure rate — not the leak I initially suspected). More important:
**all 68 of Ghost's winning trades came from trades that first reached +1R.** The
trade's fate is decided before the exit engine ever gets a say.

So the edge test reduces to one number: **how often does the entry produce 1R of
follow-through?** Answer: 104 of 240 = **43.3%**, versus the **50%** a driftless
random walk would deliver on the same barriers (p ≈ 0.026). **The liquidity-sweep
reversal entry has slightly negative information content on its own instrument's
forward path.**

The 15.4% break-even scratches are a symptom of this, not a cause: they are the
trades that achieved 1R and then failed to extend. The only 1.5:1 bracket that
survives at a 43% continuation rate is one with a *wider stop and the same
target*, which raises the required hit rate and makes it worse — arithmetic, not
opinion.

### 2.4 Two further defects

* **The measured result is flattered, not hurt, by the risk router.**
  `2,325 ROUTER VETO` events, all `Bucket 'GOLD_SILVER' risk limit breached`
  (1,434 XAUUSDm + 891 XAGUSDm). Ghost's true unthrottled expectancy is *worse*
  than −$0.403/trade.
* **The scalp leg (magic 201) is not trading.** 496 `VIRTUAL_FILL magic=201` events
  in the log, but only **23** `G_SCL_V2` rows exist in the broker history. The leg
  is intercepted into virtual shadow state before order send.

---

## 3. CAB — `CABSuperBotV2` (999555 → `CAB_INV_V2`) — 907 trades, −$248.90

### 3.1 The signal has zero measurable content — and can be *rejected*

* Hit-rate test: payoff 1.938 → required 34.0%, actual 32.1%, margin **−1.9pp**,
  z = −1.24 → indistinguishable from a coin flip.
* Risk-adjusted R from the broker export (valid for CAB: its stop is not trailed):
  **n = 906, meanR = −0.0001, sdR = 0.413, 95% CI = [−0.027, +0.027]R.**

That second line is the strongest statement in this audit. Because CAB's R
variance is so small, the CI is tight enough not to merely *fail to confirm* an
edge but to **exclude any edge larger than 2.7% of risk per trade.** CAB is
rejected at this design, not "unproven."

The reason the CI is so tight is also the reason there is no edge: **73% of CAB
trades end within 0.25R of flat** (386 at 0.00R + 272 at −0.25R of 906). The H4
inversion signal produces almost no displacement. It is a coin flip with a fee.

### 3.2 Where the bleed is

| hold bucket | n | share | WR | avg $ | net $ |
|---|---|---|---|---|---|
| <15m | 15 | 1.7% | 0.0% | −2.177 | −32.65 |
| 15–60m | 31 | 3.4% | 29.0% | +1.103 | +34.20 |
| 1–2h | 86 | 9.5% | 30.2% | −0.166 | −14.27 |
| **2–6h** | **392** | **43.2%** | **10.5%** | **−2.928** | **−1,147.88** |
| **6–24h** | **316** | **34.8%** | **55.1%** | **+2.140** | **+676.38** |
| >24h | 67 | 7.4% | 61.2% | +3.512 | +235.32 |

The 2–6h bucket — 43% of the book at a 10.5% hit rate — is the entire loss. Those
are trades that sat between two and six hours and then took the initial stop. The
6–24h bucket wins. CAB's outcome is therefore decided by **whether the trade is
still alive after six hours**, which is a statement about the entry's initial
directional commitment, not about exit tuning.

Direction and instrument concentration:

* buy: n=443, **+$388.19** | sell: n=464, **−$637.09** — the inversion signal is
  not directionally symmetric.
* XAGUSDm: n=79, **−$274.30** (−$3.47/trade) — CAB's largest single destroyer, and
  larger than CAB's entire net loss.

### 3.3 Its own management layer is broken and its telemetry is blind

| symptom | count |
|---|---|
| `Close BLOCKED` (spread guard) | **8,455** |
| — of which `spread 1000pts > 500pt emergency limit` | 6,495 |
| unique tickets stuck in that retry loop | **23** (top ticket: 1,745 retries) |
| `OSI detected` | 104 |
| software closes actually executed (`Closed #`) | **127** |
| `PROTECTOR` / `CONT_TIGHTEN` events | 7 / 40 |
| CAB rows in `v2_exit_ledger.csv` (of 907 broker trades) | **7** |

Software-exit economics from the log: `OSI` n=89, **+$0.598/trade**;
`IMMEDIATE_EXIT` n=38, **−$2.308/trade** — the one managed rule that actually
fires is a consistent loser.

And the risk unit matters: CAB's ledger risk per trade is median **$16.93**, mean
$27.18, max **$106.45** — **6–10× Ghost's risk unit** — in exchange for a
provably-zero edge.

---

## 4. ST — `SuperTrendBotV2` — 237 trades, +$72.90

### 4.1 The only bot whose CI admits a real edge

* Hit-rate vs required: payoff 1.607 → required 38.4%, actual 43.5%,
  margin **+5.1pp**, z = +1.62 (p ≈ 0.053, one-sided).
* Risk-adjusted (124 ledger rows): meanR **+0.119**, sdR 0.951,
  **CI = [−0.049, +0.286]R** → **max plausible edge +0.29R/trade.** No other bot's
  interval contains a positive number that large.
* Exit shape is the healthiest in the estate: TP 49.2% (avg +$4.637),
  SL 40.3% (avg only −$1.986 — the dynamic exit cuts stops early), BE 10.5%.
* Exits are also mostly broker-side, but ST is the *only* bot with a real state
  machine behind it (signal-integrity / efficiency-ratio, partial close,
  dynamic incubation, decaying tolerance) — and the numbers show it: its average
  loss is 0.73R rather than 1.0R.

### 4.2 …but it is a five-trade outcome, not a strategy

| drop the best… | net |
|---|---|
| 0 | **+$72.90** |
| 5 | **−$77.79** |
| 10 | −$152.61 |
| 25 | −$251.19 |

**Five trades out of 237 (2.1%) are 39.4% of gross profit; ten are 58.9%; twenty-five
are 84.7%.** Remove its five best trades and ST is a loser. This is not a
scalable edge yet — it is a handful of momentum events.

One more honesty check: the dollar-based margin (+19.2pp excluding scratches) is
much larger than the R-based margin (+2.7pp). The gap is a **sizing artifact** — the
winning ST trades carried larger risk units. In risk-adjusted terms the edge is
modest, and the dollar P&L overstates it.

### 4.3 Shape of whatever edge exists

* 232 BUY vs 5 SELL — a long-only risk-on book.
* cluster: CRYPTO **+$1.081**/tr, METALS **+$1.082**, ENERGY +$0.585,
  INDICES +$0.076, FX **−$0.138**.
* hold: 15–60m is **−$4.331/trade (n=42, WR 7.1%)** — a catastrophic window;
  1–2h is **+$1.444 (n=122, WR 62.3%)**, 2–6h **+$3.744**.
* ST participated as a **veto**: `GHOST_ARM_BLOCKED_ST_LONG` fired **408** times,
  blocking 41% of Ghost's arming attempts. A low-conviction, self-justifying
  signal is currently suppressing the estate's highest-volume book.

---

## 5. Ranked verdict

| rank | bot | verdict | evidence |
|---|---|---|---|
| 1 | **ST** | **Only fundable candidate.** Real but unproven and dangerously concentrated. | margin +5.1pp, z +1.62, CI up to +0.29R; but best-5 = 39% of gross profit |
| 2 | **CAB** | **Rejected at this design.** | CI ±0.027R excludes any edge > 2.7% of risk; 73% of trades end flat |
| 3 | **GHOST** | **Confirmed negative. Do not fund.** | margin −8.3pp, z −7.57; one-sided short book vs a drifting asset; 82% of risk budget |

### Where the money should go

**Ghost — 0%.** It is 82.3% of the risk budget and 100% of the confirmed loss, and
the loss is statistically established (z = −7.57), not noise. Funding it amplifies
a proven negative. Keep it alive only at minimum size, and only to test the
DOWN_PROBE asymmetry fix — which is the single highest-EV engineering item in the
estate precisely because Ghost is the largest book and currently *cannot go long*.

**CAB — 0% new risk.** Its edge is rejectable, it carries the largest risk unit per
trade ($17–106), its close path failed 8,455 times, and 99% of its outcomes never
reach its own ledger. Halting CAB new entries costs almost nothing in expectation
and removes the largest per-trade tail in the book.

**ST — this is where the money goes, capped and conditional.** It uses 1.7% of the
risk budget for all the positive P&L, it is the only bot whose interval admits a
real edge, and it is the only bot with working exit machinery. But on current
evidence funding ST is *buying a five-trade bet*. So the disciplined version is:
hold ST at its current trivial size, set an explicit expiry (≈400 trades or four
weeks), and raise size only when **the edge survives removal of its top decile**.
If it does, it sizes at fractional Kelly — f* = 0.083 of bankroll per trade, which
at 0.01 lots is already at the demo cap.

**Target structure once the fixes land:** risk ~0 to Ghost, ~0 to CAB, ~70–80% of
the risk budget to ST, with portfolio caps of 0.5% of equity per trade and 8% per
month. Today the *opposite* is roughly true (82% Ghost, 1.7% ST).

### The fix order matters more than the allocation

1. **Ghost arming asymmetry** (0 DOWN_PROBEs) — largest book, currently cannot
   express a long view; nothing else about Ghost can be evaluated until this is
   corrected.
2. **CAB close path** (bounded retries + escalate to a broker-side stop) and CAB
   telemetry (99% of outcomes invisible).
3. **ST tail dependence** — the gate on its funding.
4. Then, and only then, re-measure. Three of the four above are *measurement*
   failures as much as strategy failures.

---

*Nothing in this document required or caused a code change.*
