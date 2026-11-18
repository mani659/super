# DeepSeek ownership — V2 trading bot

**Last updated:** 2026-11-18 (Wed) — **D26: F1 funding carry failed as specified (+2.32%/yr, CI
[−1.37, +6.73], 1/3 eras). The premium is real (+9.31%/yr passive, CI [+6.54, +12.81]) but the
timing overlay loses 6.99%/yr, and the instrument does not exist on this account.** Before that,
**D25: the beta product was falsified by its own corrected measurement.** Nothing is armed; the
account is flat. **The programme's binding constraint is the venue, not the search.**
**Role:** owner-operator of the V2 bot; the human is the **reviewer**. This document is the
handoff: if the session ends, the next agent resumes from here without re-deriving anything.
It is deliberately blunt about what has failed.

**Read §0 and §7 first.** Everything else is evidence.

---

## 0. The 60-second version

- **V2 is not trading, and the book is flat.** The runner is **down** (stopped 2026-11-15
  13:06) and every entry switch is `false`. The 5 legacy CAB tickets were flattened on
  16 Nov for a net **−$0.01** (see §3.1); worst case had been 0.19% of equity. No strategy
  is live, and none will be until a rule clears §10.

- **D25's one open door has now been walked through and it is closed by test.** F1 — crypto
  perpetual funding carry, long spot / short perp — was pre-registered and run once:
  **+2.32%/yr, CI [−1.37%, +6.73%], 1 of 3 eras positive → 4 of 7 conditions fail.** But the
  decomposition is the finding: **funding is +10.23%/yr and the on/off timing rule spends
  8.07%/yr flipping in and out.** The gate-mandated passive benchmark — the same hedge held
  continuously — earns **+9.31%/yr (CI [+6.54, +12.81], t_ind 6.06, MDD −1.28%)**, so the timing
  overlay **loses 6.99%/yr (CI [−8.43, −5.53])**. The premium is real; the bot adds nothing; and
  **Exness offers no perpetuals**, so the object does not exist on this account. Records:
  `docs/V2_F1_FUNDING_TEST_2026-11-18.md`, D26.

- **Funded accounts are not the missing venue (D27, 2026-11-18).** The natural follow-up to "the
  venue is the constraint" is "rent a funded account that has perps". Measured, not surveyed:
  a prop account has **no spot leg**, so the carry cannot be held there. Every join fails — carry
  inside one account (spot trading banned by name at HyroTrader, the one firm wired to a real
  exchange), spot elsewhere + short perp on the prop (cross-firm hedging: 16 of 17 futures firms,
  FTMO "accounts held with other providers", Propr "against an outside exchange"), same-account CFD
  hedge (the short **pays** swap, −4% to −15%/yr, so the sign inverts), or naked short perp (the only
  permitted structure) which breaches a 6% static drawdown in **75–83% of years at every exposure
  from 0.25x to 2.00x** and returns **−$999 per $999 evaluation**. The rules were never the obstacle:
  the **carry itself breaches 0.0% of the time at 2.0x notional**. The prop account supplies the
  input we do not need and withholds the one we cannot substitute. Record:
  `docs/V2_PROP_ACCOUNT_2026-11-18.md`, D27.

- **The 60-second conclusion, as of D26.** Every rule measured on this account has failed, and the
  reason has moved from "no alpha" to a single named constraint: **the venue**. The account cannot
  reach the one premium that measured positive and it cannot carry longs without paying 4–9%/yr.
  No capital is deployed, and **no further candidate search is authorised** — the brief's five
  objects are exhausted by the venue finding.

- **The $100k is a measuring instrument, not capital at work.** It exists so min-lot size
  stops distorting symbol selection (at $3.5k, 0.01 lots of gold was 2.7% risk and forced six
  "risk-fit" exclusions that were artefacts of balance). It changes what can be *measured*,
  not what is *traded*. If research produces no rule that clears the gate, the correct
  outcome is $100k sitting flat.
- **Six families have been tested and falsified** on real data: H4 inversion patterns,
  broad cross-asset trend as *alpha*, carry-by-harvesting, the short-side pivot that was
  supposed to replace carry, long-only trend as alpha (W18), and — as of today — **P3 event
  drift**. Numbers in §4. Three of them were killed *before* being built, which is the gate
  doing its job. **The beta product then failed too (BETA1b, D25): the corrected book earns
  +0.79%/yr with a CI covering zero, and a volatility-matched static hold beats it.**
- **The cost structure of this account is the binding constraint, not signal quality.**
  Long positions pay 4–9%/yr financing; shorts pay zero; positive carry is never passed
  through. High-frequency trading pays spread instead. Both sides of that trade-off are
  now measured.
- **The programme's finding, stated plainly: no alpha edge found on this account.** P3 was the
  last alpha door and it failed **gross of costs** (mean −4.17 bp/event at h=3 before spread or
  swap), so this is not "an edge eaten by financing". Its one apparent lead, the h=1 reversal
  (t = −3.71), was then tested **out of sample** on 2016-11-06 → 2021-10-31 under
  `SPECS_P3B.md` and **failed 0/6** (gross +0.34 bp, net −4.71 bp, CI [−31.73,+28.32],
  t_ind −0.45, DSR(N=86) 0.004). The lead was sample-specific. Event drift *and* event
  reversal are closed. Records: `docs/V2_P3_TEST_2026-11-16.md`,
  `docs/V2_P3B_TEST_2026-11-16.md`.
- **D24 (2026-11-16) supersedes D23. D23 was wrong in kind, not in arithmetic.** D23 correctly
  stopped the *alpha search* and then wrote that as "the programme is concluded" — which ends
  the assignment ("a bot that makes money, not one that explains why it didn't"). The work
  continues: the one book with positive measured expectation is the W18 beta book
  (+3.69%/yr net of real swap, 4.6% vol, MDD −11.7%), and it is now to be measured on the
  **17 instruments this account can actually trade with real carry on every one**, then
  implemented as an explicitly labelled **beta product** (§6 P6). No new pattern search.
  **That premise was then falsified by BETA1b (below): the W18 number does not survive the
  corrected construction.**
- **What that means in one line:** no alpha exists on this data, and the risk premium this
  account can reach does not clear the programme's own drawdown gate at a size that pays. So the
  account stays flat rather than paying costs for a measurement that does not earn.
- **BETA1b result (2026-11-18): the beta product is FALSIFIED. Nothing is deployed.**
  The corrected construction (`SPECS_BETA1b.md`, frozen at `f2252bd` before the run, code
  `beta_productb.py`) fixes three bugs in BETA1: union-calendar row shifts dropped ~40–60% of
  asset-days, a double shift widened the window, and dividing by the *available* asset count
  relevered the survivors. BETA1 was really holding **9.4 of 17 assets per day (5.7 on
  Mondays)**. Corrected: **+0.79%/yr, 2.7% vol, MDD −6.2%, SR 0.29, CI [−0.23%, +1.29%] →
  condition 1 FAILS**; 69.6% of P&L is BTC/ETH, ex-crypto +0.24%/yr (CI [−0.58, +0.88]).
  BETA1's +3.74%/yr is **superseded as a measurement** (warning header in its record; not
  deleted). Record: `docs/V2_BETA1B_TEST_2026-11-18.md`; decision D25.
- **The benchmark killed it, not just the CI.** W18 §2.1 required comparison with a
  volatility-matched static hold of the same 17. That hold earns **+5.06%/yr (SR 0.55, t 2.74,
  CI [+0.64, +6.32]) at 1.0× gross, but MDD −26.8%** — it fails the programme's own −25% gate;
  at the trend book's 0.44× it is ~+2.2%/yr at 4.1% vol, which is allocation, not a bot product.
  Matched to the book's vol: hold +1.49%/yr vs trend +0.79%/yr (difference −0.70%/yr, CI
  [−1.24, +0.25]). **The trend filter adds nothing measurable.**
- **Sizing and venue are answered, not deferred.** Leverage to 10% vol gives +2.91%/yr, CI
  [−0.85, +4.74], SR 0.29 unchanged. At 0% financing the trend book reaches SR 0.74 and the hold
  SR 0.88 — **the ranking never reverses** at any financing rate from 0% to 6%. A different
  broker improves the risk premium, not the active layer.
- **The terminal artifact is `docs/V2_STRATEGY_FLOWCHART_LOCKED_2026-11-18.md`.** One page: the gate,
  the venue fork, the demo protocol, the kill tests, and the invariants that cannot move without a
  new dated decision. If a future agent needs the current strategy in one screen, read that page
  first and this document second. It is frozen, not a work in progress.
- **Owner actions pending:** none operational. The $100k balance is set and ETHUSDm is gone
  (closed via its SL on 14 Nov). The next decisions are research decisions, not broker ones.

---

## 1. Role and authority

I act as owner-operator with standing authority to add/delete strategies, change code and
config on V2, and to decide *not* to trade. The goal is a bot that compounds real capital,
not one that produces activity.

**Owner has explicitly approved:**
- demolishing and rebuilding the strategy set — the old books are not sacred;
- a demo balance of $100k (removes the min-lot distortion that forced 6 symbols out);
- the full broker universe instead of the 10-symbol whitelist;
- one read-only terminal start to read `symbol_info()` (done 2026-11-15, §4.5).

**Owner has explicitly not approved:**
- enforcement in `risk_guard` (stays `log`);
- any change to `risk_percent`;
- live capital on an unvalidated rule.

---

## 2. Non-negotiable constraints

1. **Scope is V2 only.** `v2_unified_runner.py`, `v2/`, `config/v2_config.json`.
   `cab/` (standalone) and `cab_multi_pair/` are untouched — not read, not edited.
2. **Honesty rules.** The broker statement is authoritative over any ledger. No edge claim
   from an outlier week. A green week is not a deploy signal. If something fails, it is
   written down and closed, not re-tuned.
3. **Nothing auto-restarts** (D10). No watchdog, scheduler or background service. The
   runner starts only when a human starts it.
4. **Config is outside git** (`.gitignore:79`, it holds credentials). Every config edit must
   be mirrored into a dated decision doc or it is lost.
5. **Terminal start safety.** This terminal has no saved chart profiles, so no EA can
   auto-load. `mt5.initialize()` is safe here; it is still only done on explicit approval.

---

## 3. Exact current state

| item | value |
|---|---|
| runner | **DOWN** — stopped 2026-11-15 13:06 (owner started it 12:48; stopped so the retired single-bar OSI could not act at open) |
| flatten job | **finished 2026-11-16 02:05** — `logs/manual_flatten.log` ends `RESULT: flat`; `positions_total=0`, `orders_total=0`, margin 0 |
| book | **flat** — all 5 legacy tickets closed. Realised net **−$0.01** from the deals, not from snapshots: +1.97, −2.91, −8.00, +3.13, +5.80 |
| what it can trade | **nothing** — every entry switch is `false`; log shows `ENTRY BLOCKED ... supertrend_enabled=false` per symbol |
| what it does do | **nothing** — the runner is down, so nothing manages anything. While it *was* up it managed the legacy CAB tickets as `[CABLegacy]`, whose live OSI is still the single-bar rule (D17), one more reason it was stopped |
| `switches.cab_enabled` | `false` (retired 2026-11-14, D15) |
| `switches.supertrend_enabled` | `false` |
| ghosts 201/202/204 | all `false` |
| `risk_guard.mode` | `log` |
| CAB symbol configs remaining | none — `symbols` list is empty in config; entries retired |
| dropped from book | `XAUUSDm`, `XAGUSDm`, `USOILm` (risk-fit), `EURGBPm`, `AUDNZDm` (friction), `BTCUSDm` (D6) |
| account | 474228887, Exness-MT5Trial15, **demo**, balance **$99,999.99**, equity $99,999.99, margin $0.00, leverage 1:1000 (as measured by `account_info()` on 16 Nov — the 1:2000 figure in earlier notes was wrong) |
| open positions | **none** — flat since 2026-11-16 02:05, and nothing can open (`ENTRY BLOCKED` on every symbol) |
| ETHUSDm 2768887375 | **closed/absent** as of 2026-11-15; reconcile the fill from the statement before drawing any conclusion |
| config backups | `.bak-2026-11-14-precabdrop`, `.bak-2026-11-14-pretire` |

### 3.1 The five legacy positions (measured, `research/alpha/legacy_exposure.py`)

| ticket | symbol | side | lots | entry | SL | SL distance | loss if SL fills | outcome |
|---|---|---|---|---|---|---|---|---|
| 2768887309 | AUDNZDm | buy | 0.05 | 1.22661 | 1.22107 | 0.45% | $15.30 | **closed −$8.00** (OSI, 01:06 16 Nov) |
| 2767490611 | GBPUSDm | sell | 0.03 | 1.32207 | 1.32817 | 0.46% | $18.30 | **closed −$2.91** (flatten, 01:05) |
| 2767490694 | USDJPYm | sell | 0.03 | 159.862 | 160.736 | 0.55% | $16.42 | **closed +$1.97** (flatten, 01:05) |
| 2768887207 | USOILm | sell | 0.01 | 87.632 | 91.041 | 3.89% | $34.09 | **closed +$3.13** (flatten, 02:01) |
| 2767491050 | XAGUSDm | sell | 0.01 | 49.005 | 51.135 | 4.35% | $106.50 | **closed +$5.80** (flatten, 02:05) |

Gross notional **$13,587** (13.6% of balance). Worst case if every SL fills:
**$190.60 = 0.191% of $100k.** Floating at the owner's screenshot: **+$17.14**.
So the position is bounded and small; the decision is about *who* closes it, not *whether*
it is dangerous.

Predicted at the first H4 close after open (`research/alpha/predict_legacy_exits.py`, from the
terminal's Friday bars): OSI would close AUDNZDm and USOILm at roughly flat; GBPUSDm,
USDJPYm and XAGUSDm would not trigger and would stay on their SLs.

**Scored 2026-11-16: half right.** AUDNZDm did close on the first OSI print — at **−$8.00**,
not "roughly flat", so the magnitude was wrong. USOILm did **not** trigger, also wrong. The
two "no trigger" calls (GBPUSDm, USDJPYm) held until the flatten closed them by hand. A
0-of-1 rule does not become evidence by predicting half its own outcome; this stays a
prediction, not a finding.

**Decision (2026-11-15 13:06): flatten them all instead, and stop the runner.** The strategy
is retired, four of the five symbols were deliberately dropped from the book, and the only
thing that would have managed them is the exit rule that measured 0% win rate. Leaving them
open is exposure with no thesis. `tools/close_all.py --execute --wait-open` is doing it; the
runner is stopped so nothing else competes.

**Outcome (2026-11-16 02:05): flat, for −$0.01.** All five closed; the realised total from the
deal history is +1.97 −2.91 −8.00 +3.13 +5.80 = **−$0.01**. The worst case never happened, the
floating +$17 at the Sunday open did not survive to the metals session, and the cost of
removing a book managed by a broken rule was one cent. Note the snapshot profits printed during
the flatten are *pre-trade* floats (XAG was logged +5.30 and realised +5.80); deals are the
authority, always.

Two of these (AUDNZDm, USOILm) are on symbols dropped for friction — they exist only
because they were opened on Fri 13 Nov, before the retirement decision. Nothing re-opens
them.

### 3.2 Verified closes (from `history_deals_get`, not from snapshots)

| 16 Nov time | ticket | symbol | lots | close price | profit |
|---|---|---|---|---|---|
| 01:05:12 | 2767490694 | USDJPYm | 0.03 | 159.75700 | **+1.97** |
| 01:05:41 | 2767490611 | GBPUSDm | 0.03 | 1.32304 | **−2.91** |
| 01:06:31 | 2768887309 | AUDNZDm | 0.05 | 1.22372 | **−8.00** |
| 02:01:26 | 2768887207 | USOILm | 0.01 | 87.31900 | **+3.13** |
| 02:05:27 | 2767491050 | XAGUSDm | 0.01 | 48.88900 | **+5.80** |
| | | | | **net** | **−0.01** |

Zero swap and zero commission on every closing deal. Balance 100,000.00 → **99,999.99**. The
whole exercise cost one cent, which is the correct price for removing exposure that a retired
rule was managing.

**Balance discontinuity:** the $100k reset is a broker balance adjustment, not profit. The
statement will show a large credit. Every historical dollar figure in §4 (−$144.39, −$209.28,
−$258.32) was earned on a **$3,471.67** balance and must not be compared to post-reset
dollars. From here, measure in R and in % of equity.

**Commits (V2 work, newest first):**
- `2113a28` — financing measured on 241 symbols; carry dead, short-side pivot falsified
  before build; W18 rewritten around a benchmark test; this document created
- `13d4615` — alpha program: 25-year data, DSR/PBO judge, trend falsified as alpha
- `b7ff024` — entry screen: no edge in 7 families; W18 build week (D16)
- `1815766` — retire CAB entry; exit guillotine, ledger, guard telemetry fixes

---

## 4. Evidence ledger

Everything below is measured on this account's data. This is the state of knowledge.

### 4.1 The live book lost money for structural reasons (D11–D15)
- 137 closes since 1 Nov: **−$144.39**, WR 22.6%, PF 0.72, all `CAB_INV_V2`.
- Bot-initiated **−$258.32**; the 12 broker trailing stops were **+$114.55**.
- **37 closes at ~4.00h, 0% WR, −$209.28 = 40% of all losses.** The exit fired on the
  first adverse bar because a long's entry bar is itself bullish. Attributed on 2026-11-15 to
  `CABLegacyManager`'s single-bar OSI, which is the path that actually owns magic 999555 —
  the 2-bar rule patched in `cab_bot.py` covers a different path (see D17 and trap 11).
- Ledger covered **14 of 137** closes; guard logged `volume=0.0` since 31 Oct 11:56.

### 4.2 The H4 inversion entry has no edge (replay, 7,495 entries, full-year bars)
| arm | gross | net | 95% CI | WR | PF |
|---|---|---|---|---|---|
| OLD (live rule) | +0.011R | **−0.016R** | [−0.024, −0.005] | 31.6% | 0.89 |
| NEW (2-bar exit fix) | +0.007R | −0.019R | [−0.038, −0.001] | 36.3% | 0.92 |
| SL-only | +0.319R | +0.292R | [+0.215, +0.356] | 22.1% | 1.37 |

Paired NEW−OLD = **−0.004R (t = −0.50)**; the fix is correct but expectancy-neutral.
The SL-only arm collapses to −0.094R after dropping the best 5% of trades.

### 4.3 Seven entry families, no edge (D16)
Momentum, reversal, Donchian breakout, compression breakout, session, volatility regime,
cross-sectional momentum — on the 4 retained symbols, 2026. Best cell (EURUSD high-vol
momentum) has a bootstrap CI including zero and ~8–12 independent windows. **Nothing
passed.** The naive t overstated significance ~5× (USDJPY t = −7.5 vs `t_ind` = −1.3).

### 4.4 Cross-asset trend: real, but it is crypto beta — and financing removes it
25 years, 22 assets, daily, 60d lookback, 10% vol target, costs on turnover:

| variant | SR | 95% CI | DSR | MDD |
|---|---|---|---|---|
| spread only | +0.65 | [+0.25, +1.01] | 0.98 | −16.5% |
| **+ real broker swap** | **+0.48** | [+0.09, +0.85] | 0.85 | −21.7% |
| + swap, 2× costs | +0.41 | [+0.01, +0.77] | 0.74 | −23.9% |
| ex-crypto, spread only | +0.25 | [−0.15, +0.64] | 0.35 | −16.5% |
| **ex-crypto, + swap** | **+0.01** | [−0.39, +0.40] | 0.05 | −21.7% |

Decomposition: crypto = **67.3%** of P&L, long leg SR **+0.98**, short leg SR **−0.23**,
crypto-only SR 1.01 versus **0.79 for buy-and-hold BTC**. Alpha vs SPX +4.21%/yr (t 3.90),
beta −0.03 — real but describing history, not a mechanism.

Financing drag = **1.02%/yr = 26% of gross**. Ex-crypto, the edge is exactly zero.

### 4.5 The account's cost structure (measured 2026-11-15 from `symbol_info()`)

Swap as annual % of notional, long / short, 241 tradable symbols pulled:

| symbol | long | short |
|---|---|---|
| BTCUSDm | **−9.11%** | 0.00% |
| ETHUSDm | −9.13% | 0.00% |
| USTECm | −8.32% | 0.00% |
| US500m | −7.83% | 0.00% |
| DE30m | −6.19% | 0.00% |
| XAUUSDm | −4.43% | 0.00% |
| XAGUSDm | −4.57% | 0.00% |
| EURUSDm | −1.85% | 0.00% |
| USDJPYm | 0.00% | −3.18% |
| GBPUSDm | −0.36% | −0.39% |

**The pattern is one-sided: positive carry is zeroed out, negative carry is charged in
full.** EURUSD long −1.85%/yr matches the EUR/USD rate differential exactly — the broker
passes through the *cost* and keeps the *credit*. This is normal market-maker behaviour
and it means **carry is not harvestable on this account**. The planned "carry phase" is
therefore dead before it starts; see §6.

### 4.5b The replacement pivot is falsified too — the legs, separated

"Shorts pay no financing, so build short-side/market-neutral" was the next plan. Measured
on the same book before spending a week building it:

| leg | spread only | + real swap | 95% CI | DSR |
|---|---|---|---|---|
| long-only, 22 assets | +0.96 | **+0.80** | [+0.41, +1.17] | 1.00 |
| long-only, ex-crypto | +0.52 | **+0.27** | [−0.10, +0.66] | 0.38 |
| short-only, 22 assets | — | **−0.19** | [−0.60, +0.15] | 0.00 |
| short-only, ex-crypto | — | **−0.25** | [−0.68, +0.17] | 0.00 |

Shorts are untaxed **and unprofitable**. Longs are profitable **and taxed**, and ex-crypto
the tax is exactly the edge. The only survivor is long-only including crypto — SR 0.80,
+3.69%/yr, MDD −11.7% — which is crypto beta with a trend filter, not alpha.

Spread as % of R at 2.5–3.5×ATR stops: XAU 8.8%, EURGBP 6.1%, AUDNZD 4.6%, EUR/USD/JPY
1.7%, XAG 1.4%, ETH 0.9%, USOIL 0.7%, BTC 0.3%.

### 4.6 Frequency: high-frequency loses, certainly
Crypto 4h TSMOM with a 1-day lookback: **SR −1.44 (t = −4.36)**. 30-day lookback: +0.86.
Costs, not signal, decide this. Independent confirmation of the −$144 fortnight.

### 4.7 The last survivor is beta at matched risk (W18, closed)

Full record: `docs/V2_W18_TEST_2026-11-16.md`. Two runs, both pre-declared.

| run | benchmark | alpha | 95% CI | t-ind |
|---|---|---|---|---|
| frozen `SPECS_W18` | B1 always-long, same 10% target | +2.68%/yr | [+0.89, +4.50] | +3.09 |
| amendment `SPECS_W18b` | B1' = B1 scaled to S's trailing vol | **+1.87%/yr** | **[−0.21, +3.92]** | **+1.80** |

The frozen run passed all seven conditions — and refuted its own premise in the same output:
B1's realised vol is **3.3%** against S's **4.6%**, because trend selection concentrates the
book. Same per-asset vol target ≠ same portfolio vol. The amendment scaled the benchmark to
equal risk, causally (lagged 60d ratio, clip binds on 1.7% of days), and the alpha became
indistinguishable from zero: 3 of 7 conditions failed.

What S actually is: **+3.69%/yr at 4.6% vol, with a −11.7% drawdown where buy-and-hold drew
down −51.2%.** A risk-managed way to hold the basket. Beta with an overlay. Not alpha, and this
programme does not trade beta it cannot charge for. The trend family is closed; the spec's fail
condition was written before the run and is not reopened.

### 4.8 P3 event data: feasible, 382 events — and no edge claimed

Full record: `docs/V2_W18_P3_FEASIBILITY.md`. Code: `research/alpha/p3_probe.py`.
Deliverables: `research/alpha/events_p3.csv` (382 usable rows) + `events_p3_excluded.csv`
(18 audited exclusions).

The frozen discard condition was **<100 usable events → close P3**. A 12-month window cannot
answer it (83 events/yr by construction), so the probe uses **260 weeks, 2021-11-07 →
2026-10-31**, fixed before fetching:

| family | raw | usable | exclusions |
|---|---|---|---|
| FOMC | 40 | 40 | — |
| ECB | 40 | 39 | `no_price_date`=1 |
| BoE | 39 | 39 | — |
| RBA | 45 | 45 | — |
| US CPI | 58 | 58 | — |
| NFP | 59 | 56 | `no_price_date`=2 (Good Friday), `no_timestamp`=1 |
| EA HICP | 59 | 45 | `no_price_date`=14 |
| UK CPI | 60 | 60 | — |
| **total** | **400** | **382** | 18 |

- **Timestamps are verified, not assumed.** 9/9 known releases land on their exact UTC slot
  (FOMC 18:00, ECB 12:15, BoE 11:00/12:00, RBA 03:30, US CPI/NFP 12:30/13:30, EA HICP 10:00,
  UK CPI 06:00), and each family's time-of-day histogram is only its real release slots plus the
  expected DST pairs. FF renders in the viewer's timezone; `event_utc = data-day-dateline +
  displayed clock` is timezone/DST-agnostic.
- **Source caveat, stated plainly.** FF is a free aggregator, not a primary source. Timestamps
  and actuals were spot-checked against primary releases **4/4** (BLS CPI +0.4% 2025-09-11
  12:30Z; BLS NFP +143K 2025-02-07 13:30Z; Fed 4–4¼% 2025-09-17 18:00Z; BoE 4% 2025-11-06
  12:00Z). **Consensus has no official archive** — no free official historical consensus series
  exists. A literal "official-only" reading yields 0 events and closes P3 by construction; that
  deviation is recorded, not silent.
- **The 18 exclusions are price-data artefacts, not wrong dates.** 14 EA HICP + 1 ECB are
  Yahoo `EURUSD=X` gaps on month-boundary Fridays (Thursday/Sunday bars exist, Friday is NaN);
  2 NFP are Good Friday (`^GSPC` closed); 1 NFP is a negative print with no clock time. Excluded,
  never imputed, so **382 is a lower bound** (~396 with complete FX data).
- **This is not an edge.** The forward returns in the CSV are *inputs* to next week's test. No
  return, t-stat, Sharpe or p-value was computed for the rule. Nothing trades.

### 4.9 P3 event drift failed its preregistered test — the last door is closed

Full record: `docs/V2_P3_TEST_2026-11-16.md`. Spec: `research/alpha/SPECS_P3.md` (frozen
`6aefd27`, before any return). Code: `research/alpha/p3_test.py`. **One run; 6 of 7 conditions
fail.**

| horizon | gross | cost | net | 95% CI | t_naive |
|---|---|---|---|---|---|
| 1 day | −19.35 bp | 5.17 | **−24.52** | [−42.40, −6.48] | −3.71 |
| 3 days (primary) | −4.17 bp | 7.16 | **−11.33** | [−38.27, +17.87] | −1.02 |
| 5 days | −6.63 bp | 8.85 | **−15.48** | [−55.13, +21.92] | −1.10 |

- **It failed gross.** At h=3 the mean is −4.17 bp *before* spread or swap, so costs did not
  kill it — there was nothing there. This is a cleaner kill than W18.
- **182 tradeable** of 382 (zero surprise = no signal). The rate families are almost entirely
  fully priced: FOMC 2, ECB 2, BoE 3, RBA 7. The sample is CPI/NFP/HICP prints.
- `t_ind` on 166 non-overlapping events = **−0.71**; DSR(N=84) = **0.00**; daily series
  −2.57%/yr, SR −0.34, MDD −25.1%. Only era positivity passed (2/3), and that cannot carry
  conditions 1–5 and 7.
- **The h=1 reversal was a lead, not a result.** It was tested exactly once, out of sample,
  under `SPECS_P3B.md` — see §4.10. It failed. Do not re-litigate it.
- **Consequence: alpha finding is "no edge found on this account."** P4/P5 are not entered.
  What *is* entered is the beta product (§4.10b, §6 P6).

### 4.10 P3B — the h=1 reversal, tested out of sample: failed 0/6, avenue closed

Full record: `docs/V2_P3B_TEST_2026-11-16.md`. Spec: `research/alpha/SPECS_P3B.md` (frozen
before any return on the window was computed). Data: `events_p3_pre2021.csv`, 394 usable /
171 tradeable events, **2016-11-06 → 2021-10-31**, which generated no part of the hypothesis.
Code: `p3b_test.py` (collector: `p3b_collect.py`).

| number | value |
|---|---|
| gross | **+0.34 bp/event** |
| net (spread + real financing) | **−4.71 bp** |
| 95% CI (block bootstrap, 4000 draws) | [−31.73, +28.32] |
| t_ind (non-overlapping) | **−0.45** |
| eras positive | 1/3 (E1 −10.4, E2 −9.4, E3 +4.9) |
| 4× spread | −8.26 bp |
| excl. Mar–Apr 2020 | **−19.06 bp** (worse) |
| DSR(N=86) | 0.004 |
| conditions passed | **0 of 6** |

- **Gross is +0.34 bp — zero.** There is no reversal to charge costs against; the net is the
  cost of trading it. Not a COVID artefact: dropping Mar–Apr 2020 makes it worse.
- **Validation passed**: 171/171 tradeable events on real release slots (UK CPI legitimately
  spans 08:30/09:30 → 06:00/07:00 after the ONS time change), 0 return mismatches against the
  panel. This is a true negative, not a parsing failure.
- **Rate decisions are fully priced pre-2021 too** (1 tradeable RBA event, 0 FOMC/ECB/BoE), so
  this is a CPI/NFP/HICP test, same composition as in-sample. Two independent samples, same
  answer.
- **Lesson recorded, not just the number:** the only statistically clear signal in ~86 alpha
  comparisons did not survive out-of-sample. That is what multiple testing predicts, and it is
  why no sub-cell of a backtest may ever be traded as a discovery.

### 4.10b The book that was supposed to be the product — and why it is not

**VERDICT 2026-11-18 (D25): this book does not earn. It is recorded here as the path that was
taken, not as a candidate.** BETA1b, the corrected construction with real carry on all 17
tradeable instruments, returns **+0.79%/yr at 2.7% vol (SR 0.29), CI [−0.23%, +1.29%]**, and
**fails condition 1**. A volatility-matched static hold of the same 17 earns +1.49%/yr (SR 0.55);
the trend filter adds nothing measurable. The basket itself, at full size, earns +5.06%/yr but
draws down −26.8%, outside the programme's −25% gate. Full numbers:
`docs/V2_BETA1B_TEST_2026-11-18.md`.

The W18 number below is kept because it was the hypothesis; it is **superseded as a
measurement** (union-calendar row shifts held 9.4 of 17 assets per day, and the divisor relevered
the survivors).

W18 beta book (long-only trend, 60d lookback, 10% vol target, 22 assets, real swap):

| number | value |
|---|---|
| net return | **+3.69%/yr** at 4.6% vol |
| SR / t | 0.80, CI [+0.41, +1.17], t 4.56 |
| MDD | −11.7% |
| 2× spread | +3.47%/yr, SR 0.76 |
| alpha vs vol-matched basket | +1.87%/yr, CI [−0.21, +3.92], t_ind 1.80 → **fails the alpha gate** |
| crypto share of P&L | **67.3%** (crypto-only SR 1.01 vs 0.79 buy-and-hold BTC) |

Caveats that must travel with the number, because they decide whether it is a product:

1. **5 of the 22 assets carried no financing in that run** — 3 bond ETFs this broker does not
   trade, plus oil and gas (carry is a unit artefact). A product must charge real carry on every
   asset; that is what `SPECS_BETA1.md` measures.
2. **Ex-crypto the book is not a product**: long-only ex-crypto SR 0.27, CI [−0.10, +0.66]
   (§4.5b). If the 17-instrument product cannot earn, the honest conclusion is that this account
   cannot productise even its beta — not that a different filter should be tried.
3. It is **not alpha**, and no document or log line may call it an edge.

### 4.11 A funded account is not the venue the carry needs (D27)

The follow-up to D26 was the obvious one: if the venue is the constraint, rent a venue. A prop
account offers $100k, leverage and perps for a $999 fee. It does not offer the **spot leg**, and
that is the whole position.

`research/alpha/prop_account_math.py` (cached daily data, no new fetch, trials unchanged at 87)
walks every rolling 252-day window on BTCUSDT and ETHUSDT under Propr Classic 1-Step — 6% static
drawdown, 3% daily loss on equity, 10% target, 80% split, $999 fee:

| structure | exposure | annual breach | eval pass | **EV per $999** |
|---|---|---|---|---|
| carry (spot+perp) | 0.80× | **0.0%** | 16–23% | **≈ +$4,000** |
| carry (spot+perp) | 2.00× | **0.0%** | 54% | +$11,503 |
| naked short perp | 0.25× | **75.3%** | 21.6% | **−$1,009** |
| naked short perp | 1.00× | 80.3% | 19.7% | −$999 |

Of the evaluations that pass, **2.5% (BTC) / 0.6% (ETH)** of funded years survive at 0.25×, and
**0 of 409 / 0 of 407** at 1.00×. Passing selects the high-funding regime; the year after it is the
one that runs over a naked short.

Four joins were tried and each fails for a different reason: **carry in one prop account** (no spot
market; HyroTrader prohibits "spot trading" and "combining spot and margin trading within the same
account"), **spot elsewhere + perp on the prop** (cross-firm hedging: 16/17 futures firms, FTMO
"accounts held with other providers", Propr "against an outside exchange"), **same-account CFD
hedge** (the short **pays** swap, −4%/yr at IG to −15%/yr in survey — the sign inverts), **naked
short perp** (permitted; measured above). The conclusion is not "firms are too strict". The carry
passes every risk rule at 2.0× notional without a breach. The account simply cannot hold the
instrument.

Record: `docs/V2_PROP_ACCOUNT_2026-11-18.md`.

---

## 5. Why the direction changed (trader → allocator)

Three measurements led here, and each is documented above:

1. **Power.** 10 months × 4 symbols gives ~150 independent 4-day observations. Nothing can
   be concluded at that size. The 25-year panel gives 5,000–8,000.
2. **Cost ratio.** At H4, spread is 1–9% of the gross edge. At monthly rebalance it is
   immaterial. The account's only structural advantage is patience.
3. **Financing asymmetry.** Any long-biased book pays 4–9%/yr. It must be charged in every
   backtest from now on, not bolted on later.

So: slow, broad, volatility-targeted, and **financing-aware**. Not four symbols and a
4-hour candle.

---

## 6. Plan

| phase | work | gate |
|---|---|---|
| **P0** ✅ | data + judge (DSR/PBO); H4 patterns and broad trend falsified | done |
| **P0.5** ✅ | broker spec pull: 241 symbols, real swaps, spreads, min lots | done |
| **P1** W18 | **benchmark test** — DONE, FAILED: long-only trend beat an unlevered basket (+2.68%/yr) but not a risk-matched one (+1.87%/yr, CI [−0.21,+3.92], t-ind 1.80). Family closed. `financing.py` + test shipped. | alpha > 0 vs risk-matched benchmark — **not met** |
| **P2** W19 | ~~combine survivors~~ **cancelled** — there are no survivors to combine | n/a |
| **P3** W20 | text/event drift (the only place an LLM adds information, not code). **The last open door.** | **FAILED — closed.** −11.3 bp/event net, −4.2 bp gross; 6/7 conditions fail |
| **P4** W21 | 4-week shadow, log-only — **only if a rule passes** | not entered |
| **P5** W22+ | demo live 0.25× size — **only if a rule passes** | not entered |
| **P6** | **beta product** (D24 → falsified by D25): long-only trend on the 17 tradeable instruments. **BETA1b, the corrected construction: +0.79%/yr, 2.7% vol, SR 0.29, CI [−0.23, +1.29] → condition 1 FAILS.** Static hold beats it (+1.49%/yr matched, SR 0.55) but breaches the −25% MDD gate at full size. Sizing and venue answered: neither rescues it. | **failed — no deployment** |
| **P7** | **reopening (D25 §6).** `docs/V2_REOPENING_BRIEF_2026-11-18.md`: five candidates, one frozen test each, stop rule fixed, no carousel. F5 rejected (same event object as P3B). | in progress |
| **P8** | **F1 — crypto perp funding carry.** Feasibility passed; frozen spec `SPECS_FUNDING.md` (`e61ca58`); one run. **FAILS 4/7:** +2.32%/yr, CI [−1.37, +6.73], t_ind 1.21, 1/3 eras. Funding +10.23 vs costs −8.07: the timing overlay is the destroyer. **Passive benchmark +9.31%/yr (CI [+6.54, +12.81])** → the product is a position, not a bot, and the venue does not exist here. | **failed / closed as tested** |
| **P9** | **Conclusion of the brief (venue).** F2/F3 need futures/options venues this account lacks; F4 pays the same long financing that killed every prior book. **The binding constraint is the venue.** No further candidate search authorised. Remaining decision is the reviewer's: fund a perp venue or accept the account flat. | **programme endpoint reached, reported** |
| **P10** | **Funded/prop account as a venue for F1** (D27). `prop_account_math.py` on cached daily data, Propr Classic 1-Step rules. Carry: **0.0% breach** at 0.25x–2.0x, EV +$4,000 to +$11,503. Naked short perp (the only structure a prop account can hold): **75–83% annual breach**, EV **−$999** at every size; 2.5%/0.6% of funded years survive at 0.25x, 0 at 1.0x. **Not suitable** — no spot leg anywhere; every join is banned or inverts the swap sign. | **rejected — structural, not fixable by firm choice** |
| ~~**C**~~ | ~~programme concluded (D23)~~ **superseded by D24**: the alpha programme is concluded, the *work* is not | n/a |

**Carry is removed from the plan** — §4.5 shows the broker keeps the positive side.

---

## 7. Where we left off — ordered next actions

1. **Flatten — done, verified.** `logs/manual_flatten.log` ends `RESULT: flat`; the deals for
   all five tickets are in the audit below; `positions_total=0`, `orders_total=0`. Nothing is
   left to close and nothing needs watching overnight. Do not re-run `tools/close_all.py`
   "to be sure" — the account is flat and a re-run only proves the script starts.
2. **Owner:** $100k balance is **done** (2026-11-15). From here, `volume_min` no longer
   distorts symbol selection — the earlier "risk-fit" exclusions were an artefact of $3.5k.
   **Runner stays down** (D18/D19); do not restart it to "manage" anything, because there
   will be nothing to manage.
3. **Mon 16 Nov — done:** `research/alpha/SPECS_W18.md` is **frozen** (committed before any
   run). It fixes: the exact candidate (long-only trend, 22 assets, 60d, 10% target, real
   swap), the causal vol-matched benchmark B1 (always-long, same sizing), the endpoint
   (`alpha_t = S − B1` daily, block-bootstrap CI + t-ind on non-overlapping 5-day sums), the
   pass rule (alpha > 0 with CI excluding zero at 1× **and** 2× spread, t-ind > 2, positive in
   2 of 3 eras, DSR > 0.90 at **N=80**, PBO < 0.50 on the 12-cell grid, MDD within −25%), the
   fail rule (close the trend family, no re-parameterisation), and the P3 preregistration with
   its ≥100-event discard condition.
4. **Tue — partly done (2026-11-16):** `research/alpha/financing.py` exists with
   `test_financing.py` (16 checks, passing), written *before* any arm uses it. Known answers:
   EURUSDm −5.6 pts/day at 1.1021 = **−1.8546%/yr = $2,044/yr per lot** (hand-computable);
   zero-swap is exactly zero; a charged short costs the same formula; unmapped symbols cost
   zero (documented optimistic bias); nat gas is dropped as a unit artefact. `swap_impact.py`
   now delegates to it and reproduces its recorded output **identically** — verified, not
   assumed.
5. **Tue — D17 done (2026-11-16):** `CABLegacyManager`'s OSI requires **two consecutive H4
   bars against the position**, matching `cab_bot.py`. `opposite_signal_2bar()` is a pure
   function (so it can be tested without MT5), and `test_cab_legacy_osi.py` pins the exact
   losing case (one down bar after a bullish bar must **not** close a long), the corrected
   rule, the once-per-bar guard, the short mirror, and doji handling. 17 checks, passing. The
   old rule is kept in the test *only* to prove the test is pinning the right thing.
6. **Wed — done early (2026-11-16), and it failed.** The frozen test passed 7/7, but its own
   output showed B1 ran 3.3% vol against S's 4.6%, so the alpha priced a risk difference. The
   pre-declared amendment (`SPECS_W18b.md`) risk-matched the benchmark causally and the alpha
   fell to +1.87%/yr, CI [−0.21,+3.92], t-ind 1.80 — 3 of 7 conditions failed. **Trend family
   closed. No W18c.** Record: `docs/V2_W18_TEST_2026-11-16.md`.
7. **Thu — done (2026-11-16): P3 event table assembled, and it cleared the discard condition.**
   **382 usable events ≥ 100**, so the edge test became admissible — it then failed (item 8).
   (`docs/V2_W18_P3_FEASIBILITY.md`.) 260 weeks
   (2021-11-07 → 2026-10-31) from ForexFactory weekly pages; 24,534 rows parsed, 400 family
   rows deduped, 18 excluded with reasons (price gaps / Good Friday / one untimed print), 9/9
   known-answer timestamps pass. Table: `research/alpha/events_p3.csv`.
8. **P3 edge test — done (2026-11-16), and it FAILED.** `SPECS_P3.md` (`6aefd27`) was frozen
   before any return; the single run gave **−11.33 bp/event net at h=3, −4.17 bp gross**,
   `t_ind` −0.71, DSR 0.00, 6 of 7 conditions failed. **Event-drift family closed.** The h=1
   reversal (t = −3.71) is recorded as a lead only and must not be traded. Record:
   `docs/V2_P3_TEST_2026-11-16.md`.
9. **State now: the alpha finding is "no edge found on this account."** Nothing trades; the
   runner stays down; the book is flat at $99,999.99. Do **not** start another pattern search,
   and do not re-run P3/P3B with a different horizon, subset or seed. The alpha programme is
   closed at **86 comparisons**.
10. **D24 (2026-11-16) supersedes D23 — the work continues.** D23 said "programme concluded";
    that was wrong in kind, because it ended the assignment rather than a family. The event
    avenue is now closed **by test** (P3B, 0/6, §4.10), so there is no parked lead and nothing
    to wait for. D24 then moved to the beta product, which **BETA1b falsified on 2026-11-18**
    (item 13). D24's direction was right; its premise was wrong. D25 supersedes it on the
    product, not on the mission.
11. **Never stop to ask whether to continue.** The user is the reviewer; this document's author
    is the owner-operator. Research decisions are made and reported, not deferred. If a future
    agent is unsure what to do: read D25, then §6 P6/P7.
12. **BETA1's result was a construction artefact — do not resurrect it.** `beta_product.py`
    reproduced W18 on the full panel and "passed" 4/4 on 17 instruments, but its book held 9.4 of
    17 assets per day. The shadow exposed it; BETA1b measured the corrected rule and it failed
    condition 1 (+0.79%/yr, CI covering zero). `v2/core/beta_book.py` **now implements BETA1b**
    and is marked NOT DEPLOYABLE; `beta_product.py` is kept only as the record of the bug.
13. **D25 (2026-11-18) — the beta product is not deployed, and the reason is quantified.** Static
    hold beats the trend book at matched vol (+1.49 vs +0.79%/yr, SR 0.55 vs 0.29) but fails the
    −25% MDD gate at full size (−26.8%). Leverage is SR-invariant; venue cost never reverses the
    ranking (0% financing: trend SR 0.74, hold SR 0.88). Nothing is armed; the shadow module is
    kept as an instrument, not started. Any reopening is a **different object** (new instrument
    class or data source), pre-registered, alpha trial ≥87 at DSR N≥86 — never a re-tune of the
    falsified books.
14. **The reopening is closed by test (2026-11-18).** F1 was **crypto perpetual funding carry** —
    the mirror of the constraint that killed every prior book. It **failed as specified**
    (+2.32%/yr, CI [−1.37, +6.73], 1/3 eras), and the reason is isolated: funding is +10.23%/yr but
    the on/off timing rule spends 8.07%/yr, while the gate-mandated **passive** hedge earns
    +9.31%/yr. **The timing overlay — the only thing a bot adds — loses 6.99%/yr (CI [−8.43,
    −5.53]).** Do not re-run it with a band, a threshold, one asset, a negative-funding arm or
    another venue: SPECS_FUNDING §5 forbids it and D26 records the ban. **The venue is the binding
    constraint**, and F2/F3/F4 do not escape it. If a future agent is asked to "make the bot trade
    anyway", the answer is D25 + D26.
15. **The prop-account question is answered and closed (D27, 2026-11-18).** A funded account cannot
    hold the carry because it has no spot leg, and the only structure it *can* hold (naked short
    perp) is measured at 75–83% annual breach and −$999 EV at every size. Do **not** buy an
    evaluation to "test it in the market" — the historical test already resolves it, and the money
    would buy a data point we already have. If a future agent is asked to look at prop firms again,
    the condition for reopening is in `docs/V2_PROP_ACCOUNT_2026-11-18.md` §5: spot **and** perp on
    the same underlier inside one funded account, with exchange-rate funding passthrough. No firm in
    the survey offers it.
16. **The flowchart is frozen (2026-11-18).** `docs/V2_STRATEGY_FLOWCHART_LOCKED_2026-11-18.md` is
    the terminal artifact: gate → venue fork → demo → micro-live → scale → kill tests, plus the
    invariants table. It is the answer to "what is the strategy now" and it does not need
    re-deriving. Change a box only with a new dated decision.

**Do not relaunch the runner** unless a rule clears §10 *and* has 4 weeks of shadow.

---

## 8. Reproduce

```powershell
# terminal-cache replay (H4 bars, .hcc decode) — offline, no terminal
.\venv\Scripts\python.exe research\v2_replay_2026_11_14\hcc.py
.\venv\Scripts\python.exe research\v2_replay_2026_11_14\paired.py
.\venv\Scripts\python.exe research\v2_replay_2026_11_14\robust.py
.\venv\Scripts\python.exe research\v2_replay_2026_11_14\tailcheck.py

# cross-asset research (free data, cached under research/alpha/cache/)
.\venv\Scripts\python.exe research\alpha\data.py
.\venv\Scripts\python.exe research\alpha\screen_tsmom.py
.\venv\Scripts\python.exe research\alpha\robust_tsmom.py

# broker specs + financing (starts the terminal read-only, shuts it down)
.\venv\Scripts\python.exe research\alpha\broker_pull.py
.\venv\Scripts\python.exe research\alpha\swap_impact.py

# BETA1b: the corrected measurement, and the diagnostics that closed it (D25)
.\venv\Scripts\python.exe research\alpha\beta_productb.py
.\venv\Scripts\python.exe research\alpha\beta_productb_diag.py
.\venv\Scripts\python.exe test_beta_book.py
.\venv\Scripts\python.exe test_beta_shadow.py

# F1 funding carry + the prop-account venue probe (D26, D27) - uses the cached CSVs only
.\venv\Scripts\python.exe research\alpha\funding_feasibility.py
.\venv\Scripts\python.exe research\alpha\funding_product.py
.\venv\Scripts\python.exe research\alpha\prop_account_math.py

# tests
foreach ($t in Get-ChildItem test_*.py) { .\venv\Scripts\python.exe $t.Name }
```

---

## 9. Traps — hard-won, do not rediscover

1. **`.hcc` is not a flat record stream.** 60-byte `MqlRates` records, but daily sections
   start at arbitrary byte offsets (last EURUSDm section ≡ 9 mod 60). A flat walk sees ~4%.
   Use the section-aware extractor in `research/v2_replay_2026_11_14/hcc.py`.
2. **`positions_get()` returns `()` for both "flat" and "failed".** Always disambiguate with
   `positions_total()` before writing exit records.
3. **The ledger is not P&L truth.** It covered 14/137 closes. Use the statement
   (`v2/ReportHistory-474228887.html`).
4. **Overlapping forward returns overstate t by ~5×.** Always report `t_ind` on
   non-overlapping windows alongside the naive t.
5. **Deflated Sharpe must be computed on the per-period scale.** Putting the expected-max
   benchmark on the annualised scale returns 0.00 for every long sample (bug fixed; see
   `stats.deflated_sharpe`).
6. **Swap is quoted in points/day and is easy to get 1000× wrong.** Correct conversion is
   `swap_points × point × 365 / price`. Sanity check: EURUSDm ≈ −1.85%/yr.
7. **Two symbols return implausible swaps** (nat gas −206%/yr, oil short −72%/yr). Treat
   >30%/yr as a unit artefact and exclude, with a printed warning.
8. **Demo swaps are indicative.** These are Exness demo rates; a live account may differ.
   Every financing statement is about *this broker's demo*.
9. **A green week is not evidence.** Two XAU tickets were 307% of W17's net.
10. **~80 comparisons means expect max |t| ≈ 3.4 under the null.** A lone standout is noise.
11. **There were two exit paths, and only one was fixed — for two days.** `v2/bots/cab_bot.py`
    got the 2-bar rule on 14 Nov; `CABLegacyManager` (which owns magic 999555, i.e. every live
    CAB ticket) kept the **single-bar** OSI until 16 Nov. Patching one does not patch the other.
    Fixed and pinned by `test_cab_legacy_osi.py` (17 checks). The trap remains: when a rule is
    fixed, find every copy of it, and write the test against the copy that actually runs.
12. **A balance reset is not profit.** The $100k demo balance is a broker adjustment; the
    statement shows it as a credit. Historical dollar P&L was on $3,471.67 and is not
    comparable. Measure in R and % of equity.
13. **`ENTRY BLOCKED` in the log is not an error.** It is the switch working. The runner
    cycling with no positions is pure log churn (D18).
14. **An unattended script's logging path is part of its safety surface.** On 2026-11-16
    01:05 the flatten job closed a ticket, then died formatting the result: `OrderSendResult`
    has no `.profit`. The trading logic was correct; the reporting killed it, leaving 4 of 5
    tickets open with no job running. Read only guaranteed attributes (`price`, optional
    `deal`), wrap per-item work in `try/except`, and pin the formatter with a test
    (`test_close_all_logging.py`).
15. **"Market open" is per symbol, not a timestamp.** FX opened ~01:00 on 16 Nov; XAGUSDm and
    USOILm still reported `10018 market closed` 15 minutes later. Any "close at open" logic
    must loop per symbol, and `10011 off quotes` is normal in the first minutes of a session.
16. **The same vol target is not the same portfolio vol.** Both arms of the W18 test used a 10%
    per-asset target; realised portfolio vol was 4.6% (trend, concentrated in the trending
    assets) vs 3.3% (always-long, diversified across 22). A "vol-matched benchmark" is a claim
    about *realised* vol and must be checked against it, then matched causally (lagged ratio),
    never by an in-sample scalar. This single fact turned a 7/7 pass into a fail. Check the
    premise of your benchmark, not just its output.
17. **ForexFactory `month=` silently ignores the year.** `?month=oct2025` serves **October 2026**
    (day-breaker "Thu Oct 1"; Oct 1 2026 is a Thursday). `?month=sep2025` serves September 2026.
    Only `?week=mmmDD.YYYY` (e.g. `week=oct5.2025`) respects history. Always decode a returned
    page's `data-day-dateline` and assert it is the requested week before trusting a row.
18. **FF timestamps are rendered in the *viewer's* timezone, but each row carries a UTC epoch
    of local midnight.** Use `event_utc = data-day-dateline + displayed_clock_time`; never
    apply a fixed UTC offset. Blank time cells are same-timestamp siblings (BoE's time sits on
    "BOE Monetary Policy Report", US CPI's on "Core CPI m/m"), so carry the last seen time
    forward *within a day* and reset at a day-breaker. Verify with known releases (9/9 here).
19. **Yahoo `EURUSD=X` has NaN bars on some month-boundary Fridays** (first/last trading day),
    where the Thursday and Sunday values exist. This silently drops 14 EA HICP events if you
    require the release-day close. Detect it, exclude and count it — do not forward-fill a
    release-day price, which would manufacture a return.
20. **A negative result with one significant sub-cell is the most tempting trap yet.** The P3
    test failed overall (net −11.3 bp) but the next-day return was clearly *negative*
    (t = −3.71), so a sign flip would show a "profitable reversal". That is a post-hoc
    re-parameterisation on the same 182 events, at 1 of 3 horizons — the exact multiple-testing
    failure `trap 10` warns about. Record it as a lead and require **new, unseen data** plus a
    new preregistered spec before it is ever tested. Never promote a cell from a failed test.
21. **A gross-negative result cannot be rescued by cost assumptions.** P3 lost 4.17 bp/event
    before spread or swap. When the gross mean is ≤ 0, stop: cheaper execution, better fills or
    a longer horizon cannot create an edge that is not there. Check gross first in every future
    event study.
22. **`mt5.initialize()` attaches to a *running terminal*, not to "the account".** On
    2026-11-16 a no-path `initialize()` landed on **262924445 (Trial16, CAB standalone)**, not
    V2's **474228887 (Trial15)** — and showed a live USOILm position with magic `9995553`. A
    careless read would have reported "V2 is short oil". There are at least three demo accounts
    on this machine (`474228887` V2, `262924445` CAB, `260714012` cab_multi_pair, the latter two
    on different installs under `...\MetaTrader 5 EXNESS - Copy*`). **Always print
    `account_info().login` and compare it to the account you mean before writing any state
    sentence.** To target a terminal, pass `path=`; to target an account, `login=`, `server=`.
    The V2 terminal was not running during the D23 check, which is itself the strongest form of
   "nothing can trade 474228887".
23. **A union-calendar panel silently changes what a backtest holds.** `panel.shift(k)` moves a
    column by *row*, but the frame's index is the union of all assets' dates (crypto trades
    weekends, FX does not). A non-crypto asset is then `NaN` at the shifted row and its weight is
    dropped; dividing the survivors by "available assets" relevers them. BETA1's "17-asset" book
    held **9.4 of 17 per day (5.7 on Mondays)** and reported +3.74%/yr instead of +0.79%/yr. Use
    each asset's **own** session series, and a **fixed** divisor. Always print
    `mean assets long per day` next to the return.
24. **`pd.DataFrame(list_of_series)` stacks the series as ROWS, not columns.** `sum(axis=1)` then
    returns one number per asset, and a cost decomposition reports +1227%/yr gross. Use
    `pd.concat(list, axis=1).sum(axis=1)` or a dict. The bug is silent; reconcile the decomposition
    to the portfolio return (`max |diff| < 1e-15`) every time.
25. **A "vol-matched" benchmark can win the comparison and still be undeployable.** The static
    hold beats the trend book at matched vol (SR 0.55 vs 0.29) but draws down −26.8% at full size,
    outside the −25% gate; scaled to the trend book's size it earns ~+2%/yr. Always state the
    benchmark's own MDD and the size it is measured at, not just its return.
26. **Binance funding timestamps carry sub-second jitter; Bybit rejects `startTime` without
    `endTime`.** 3,420/7,879 BTC funding rows arrive at `00:00:00.001` / `.002` — an exchange
    quirk (≤2 ms), not a paging artefact, so check the 8-hour **slot** (floor to the second), never
    exact equality, and floor before joining funding to daily bars. Bybit's
    `/v5/market/funding/history` returns `retCode 10001 "Time Is Invalid"` for a bare `startTime`;
    page explicit `startTime`+`endTime` windows of 200×8h and sort afterwards (the list comes back
    newest-first). Cache CSVs must be re-parsed with `format="ISO8601"` or the microseconds break
    `to_datetime`.
27. **A cross-venue "sign agreement" test is noise-dominated near zero.** F1's original check
    demanded sign agreement on ≥90% of all days and got 84.9%/86.6%, while the two venues agreed
    on *magnitude* to 1.9/1.7 bp/day. Agreement rose to 92/94% once one venue's daily |sum|
    exceeded 2 bp and 96/99% above 10 bp. If a sign statistic fails while magnitudes agree, it is
    testing the noise floor: condition on magnitude and add correlation, and record the original
    failure rather than deleting it. Never relax a threshold after seeing the failure without
    stating both.
28. **A cost stress that IMPROVES the result is always a sign error.** F1's first correct-looking
    run reported +18.46%/yr and, with fees and slippage doubled, **+26.53%/yr**. That is
    arithmetically impossible for a cost-paying book and it exposed `net = funding + basis + fees +
    slip`. Always include one stress in the opposite direction and require it to move the result
    the right way; a strategy whose costs help it is a bug, not a discovery.
29. **A delta-neutral book can still creep in size.** Rebalancing on the **net delta** between the
    legs is useless: net delta is ~0 even when both legs have grown 4×. F1's exposure reached
    **8.16× notional** against a 1.25× capital base, overstating funding ~2×. Rebalance **each leg
    to its target notional**, and divide P&L by the capital actually deployed that day. Check
    `max gross exposure` in the construction block, not just the mean.
30. **A funded account's rules are not what stops a carry — the missing leg is.** The carry breaches
    a 6% static drawdown and a 3% daily limit **0.0%** of the time at 2.0× notional (D27), so no
    amount of "prop firms are too strict" explains its absence there. Do not survey firms for
    friendlier drawdown terms. Check the **instrument list** first: if the venue has no spot market,
    the position cannot exist and the rule set is irrelevant.
31. **A funded account's short leg pays swap; an exchange perp short receives funding.** Same word,
    opposite sign. Crypto CFD shorts are quoted at −4%/yr (IG) to −15%/yr (broker survey) while a
    Binance perp short *received* +11.6%/yr on notional. Never carry a funding number across venues
    without checking the direction of the payment; a "delta-neutral carry" on a CFD account is a
    delta-neutral **cost**.
32. **A prop evaluation is not a test of the strategy — it is a purchase of a correlated bet.**
    Measured on Propr's own rule shape, the only structure a perp-only account can hold (naked short
    perp) returned **−$999 per $999 fee** on both BTC and ETH, because the evaluations that pass are
    selected for the regime that kills the funded year (2.5% / 0.6% survival at 0.25×, 0/409 and
    0/407 at 1.0×). Paying a fee to "see if it works live" buys a data point the history already
    contains, and it is the wrong sign.

---

## 10. Decision gate (applies to every future rule)

A rule may go live only if **all** hold:

1. mean net R > 0 **after real financing and 2× spread**;
2. `t_ind` > 2 on non-overlapping windows, and block-bootstrap CI excludes zero;
3. **DSR > 0.9** with the true trial count;
4. **PBO < 0.5**;
5. positive after dropping the best 5% of trades;
6. positive in ≥ 2 of 3 eras (2002–2010, 2011–2018, 2019–2026);
7. a frozen spec written before the test, with a stated discard condition;
8. **if the book is long-biased: alpha > 0 versus a volatility-matched static buy-and-hold
   basket** — otherwise the rule is beta and should be replaced by owning the asset;
9. 4 weeks of shadow (no orders) tracking the backtest;
10. demo live at 0.25× size for 40+ trades.

---

## 11. Session log

**2026-11-13/14 — review and repair**
- Decoded `.hcc`, recovered 2026 M1 for 10 symbols, built the H4 replay.
- Found and fixed: exit guillotine, ledger coverage, guard volume.
- Retired CAB entry (D15), dropped 6 symbols (D12/D14), wrote D11–D16.
- Commits `1815766`, `b7ff024`.

**2026-11-15 — alpha program started**
- Built free-data layer (22 assets daily 2001→2026; 10 pairs 4h 2017→2026) and the judge
  (deflated Sharpe + PBO).
- TSMOM replicates at SR 0.65, then decomposes to crypto-only; ex-crypto 0.25.
- Pulled all 241 broker symbols read-only. **Found the one-sided swap structure**, which
  removes carry as a strategy and takes 26% of the trend book's gross (ex-crypto → zero).
- Commit `13d4615`.
- **Then tested the replacement pivot before building it** (`swap_impact.py --side`):
  short-only −0.19/−0.25 (free but unprofitable), long-only ex-crypto 0.27 (CI spans zero,
  DSR 0.38), long-only with crypto 0.80. So W18 was rewritten again — no carry book, no
  neutral build, one benchmark test instead.
- Docs: alpha program §9 (financing), W18 plan rewritten, this document created.

**2026-11-15 (later) — owner changed the account state**
- Owner set the demo balance to **$100,000.00** (broker adjustment, not profit) and **started
  the runner**; `terminal64` + `python` up since 12:48, `v2_unified_runner.log` active.
- Verified the runner **cannot enter**: `cab_enabled=false`, `supertrend_enabled=false`,
  ghosts all false, CAB symbol list empty. Log shows `ENTRY BLOCKED` per symbol.
- Found **5 legacy CAB tickets** still open (opened Fri 13 Nov, before retirement). All have
  broker SLs and are managed by `[CABLegacy]`. Measured with
  `research/alpha/legacy_exposure.py`: gross notional $13,587, worst case **$190.60
  (0.191% of equity)**, floating +$17.14.
- ETHUSDm ticket 2768887375 is **gone** (closed); reconcile from statement.
- Recorded the balance discontinuity in §3.1: historical dollar P&L was on $3,471.67 and is
  not comparable to post-reset dollars. Measure in R and % of equity from here.

**2026-11-15 13:06 — flattening, and the runner stopped**
- Stopped the runner (PIDs 7428/10908) so the retired single-bar OSI could not act at open.
- `tools/close_all.py --execute --wait-open` (PID 7788) is closing all 5 legacy tickets at the
  next open, then exiting. Dry-run path and the `--magic 999555` filter both verified first.
- Reason for closing rather than managing: the strategy is retired, four of the five symbols
  were dropped from the book, and the surviving manager is the rule measured at 0% win rate.
- `tools/close_all.py` is a one-shot: it never starts the runner and exits when flat or at the
  deadline, so it is not a watchdog (D10 unaffected).

**2026-11-16 01:05 — the flatten job crashed on its own log line; fixed and resumed**
- First close succeeded (USDJPYm +$1.97), then `AttributeError: 'OrderSendResult' object has
  no attribute 'profit'` killed the job with 4 tickets still open and nothing watching them.
  The trading path was fine; the *logging* path killed it.
- Fix: `describe_close()` uses only guaranteed attributes; per-position `try/except`, so no
  single ticket can abort the flatten; `10011 off quotes` added to the retry set; and
  `test_close_all_logging.py` pins the formatter (2 checks, passing).
- Resumed: GBPUSDm −$2.91, AUDNZDm −$8.00 (AUDNZDm closed by the legacy OSI at the open,
  before the job reached it — the rule did close something, at −$8 not "flat" as predicted).
- XAGUSDm and USOILm still `10018 market closed`. Job PID 12884 retries every 30 s, 16 h
  deadline. Balance 01:16 = $99,991.06, equity $100,003.65, 2 open.
- Recorded two traps (§9.14, §9.15) rather than only patching the symptom.
- Committed with the D19 addendum in `docs/V2_OWNER_DECISION_2026-11-14.md`.

**2026-11-16 02:05 — flatten complete: flat for one cent**
- `RESULT: flat`. All five tickets closed across two sessions (FX 01:05–01:06, energy/metal
  02:01–02:05), which is the per-symbol "market open" fact again.
- Realised from deal history: +1.97 −2.91 −8.00 +3.13 +5.80 = **−$0.01**. Zero swap, zero
  commission on the closes. Balance 100,000.00 → 99,999.99, equity equal, margin 0.
- Snapshot profits are pre-trade floats and must be ignored for the record: XAG printed
  +5.30 on the close line and realised +5.80. The deals table in §3.2 is the authority.
- Account is now a clean measuring instrument: **flat, runner down, nothing can open.**
- Corrected a long-standing note error: leverage is **1:1000**, not 1:2000, per
  `account_info()`.
- Monday's research work is committed and frozen (`SPECS_W18.md` at `acf6028`); Tuesday's
  `financing.py` + 16 known-answer checks landed early (`ac53786`).

**2026-11-16 02:40 — D17 fixed: the live exit path now needs two bars**
- `CABLegacyManager._detect_opposite_signal` required an *inversion* (bar2 bullish → bar1
  bearish), i.e. one down bar closed a long. That is the rule measured at 37 closes / 0
  winners / −$209.28 in `cab_bot.py`; the 14 Nov fix never reached this copy.
- Extracted `opposite_signal_2bar()` as a pure function so the rule is testable without MT5;
  it is deliberately identical to `cab_bot.py`, including doji handling (explicit bullish /
  bearish comparisons, so a doji is neither).
- `test_cab_legacy_osi.py`: 17 checks, passing. It keeps the *old* rule in the test to prove
  the test pins the right case, then asserts the new rule rejects it.
- Module docstring now lists this as a **deliberate deviation from V1**, so a future
  "restore parity" pass cannot quietly reintroduce the guillotine.

**2026-11-16 03:00 — W18 beta test: the last survivor is beta, trend family closed**
- Froze `SPECS_W18.md` (acf6028) and ran it: **all 7 conditions passed**, alpha +2.68%/yr vs
  an always-long basket, CI [+0.89,+4.50], t-ind 3.09.
- The same output refuted the benchmark's premise: B1 realised **3.3%** vol vs S's **4.6%**,
  because trend selection concentrates the book. The alpha was partly the price of risk.
- Declared `SPECS_W18b.md` *before* running it — a single, stricter change: scale B1 to S's
  trailing vol, causally, lagged, clipped, on 1.7% of days. Same seven conditions.
- Result: alpha **+1.87%/yr, CI [−0.21,+3.92], t-ind 1.80** → conditions 1, 2, 3 fail.
  **Trend family closed.** No re-parameterisation; no W18c.
- What it is instead: +3.69%/yr at 4.6% vol with a −11.7% drawdown vs buy-and-hold's −51.2%.
  Beta with a risk overlay. Recorded in `docs/V2_W18_TEST_2026-11-16.md`.
- P2 (combine survivors) is cancelled: there are no survivors. P3 event drift is the last
  open door, and if it fails the answer is "no edge found on this account".

**2026-11-16 — P3 feasibility: 382 usable events, P3 stays open**
- Built `research/alpha/p3_probe.py` against the frozen `SPECS_W18.md` §3 definitions. First
  had to establish the source: FF `month=` drops the year (serves 2026), so history is only
  reachable via `?week=mmmDD.YYYY`; timestamps are `data-day-dateline + displayed clock`
  (timezone/DST-agnostic); blank time cells are same-timestamp siblings and carry forward
  within a day.
- Validated the parser with **9/9 known releases** before spending 260 fetches, then ran the
  full window **2021-11-07 → 2026-10-31** (260 weeks): 24,534 rows parsed, **400 family rows,
  382 usable**, 0 failed weeks, 182/382 nonzero surprises, 318/382 causal z.
- Per family: FOMC 40, ECB 39, BoE 39, RBA 45, US CPI 58, NFP 56, EA HICP 45, UK CPI 60.
- 18 exclusions audited, not imputed: 14 EA HICP + 1 ECB = Yahoo `EURUSD=X` Friday gaps on
  month boundaries; 2 NFP = Good Friday (`^GSPC` closed); 1 NFP = untimed negative print.
- Provenance spot-check **4/4** against primary releases (BLS CPI +0.4%, BLS NFP +143K, Fed
  4–4¼%, BoE 4%). Consensus has no official archive; that deviation is recorded so it cannot
  be re-litigated. **This is data only — no edge was tested, nothing trades.**
- Deliverables: `research/alpha/events_p3.csv` (382 rows, frozen 9-col schema) and
  `events_p3_excluded.csv` (18 rows). Record: `docs/V2_W18_P3_FEASIBILITY.md`. Next: one
  preregistered edge run of Spec B; if it fails, "no edge found on this account".

**2026-11-16 — P3 edge test failed; event family closed; "no edge found on this account"**
- Froze `SPECS_P3.md` at `6aefd27` **before** any return existed: 182 tradeable (nonzero
  surprise), sign surprise, release-day close, h=3 primary with h=1/5 sign-agreement only,
  real swap + 2× spread (4× stressed), block-bootstrap CI, `t_ind` on non-overlapping events,
  DSR at N=84, 3 eras, and a power statement (~0.31%/event floor).
- One run. Integrity check: recomputed 1/3/5d returns from the panel, **0 mismatches**.
- Result: **net −24.5 / −11.3 / −15.5 bp** at h=1/3/5; **gross −4.17 bp at h=3**, so it fails
  before costs. `t_ind` −0.71 on 166 events; DSR 0.00; daily series −2.57%/yr, SR −0.34,
  MDD −25.1%. Conditions 1–5 and 7 fail; only era positivity passes (2/3).
- Rate families are almost fully priced (FOMC 2, ECB 2, BoE 3, RBA 7 tradeable events); the
  sample is CPI/NFP/HICP prints. US CPI (−51.8 bp) and NFP (−11.2 bp) drive the negative mean.
- The h=1 *reversal* (t = −3.71) is recorded as a **lead, not a result** — post-hoc sign flip on
  seen data, forbidden by the spec. Requires new data + a new preregistered spec, or an explicit
  owner decision.
- **P3 closed, 6/7 fail. P4/P5 not entered. Programme finding: no edge found on this account.**
  Nothing trades; runner down; flat at $99,999.99. Two traps added (§9.20–21). Record:
  `docs/V2_P3_TEST_2026-11-16.md`; decision D22.

**2026-11-16 — owner decision D23: programme concluded, bot stays flat**
- Six families, ~84 comparisons, no edge; the last test failed gross. The rational move is not a
  seventh pattern on the same data: each search raises the multiple-testing bar, and the honest
  prior is that nothing here clears it.
- **Decided:** conclude the alpha programme. Bot flat, runner down, all switches `false`, no
  order-emitting code, no watchdog. No re-run of P3, no sign flip, no "small size to see".
- **Parked, not started:** the h=1 reversal. Reopen only if (i) ≥60 tradeable events exist from
  data after 2026-10-31 (genuinely out of sample); (ii) a fresh spec is frozen first with its own
  N; (iii) the owner explicitly funds it, since a prospective logger conflicts with D10.
- No account action taken. Last verified flat for **474228887** at 02:05 on 16 Nov; the V2
  terminal was **not running** during the D23 check, so nothing could have changed it. A no-path
  `mt5.initialize()` attached instead to CAB's **262924445** (1 USOILm long, magic `9995553`) and
  the other running terminal is cab_multi_pair's **260714012** (flat). Identities read only; no
  `cab/` code read or edited; neither position touched. Trap recorded (§9.22).

**2026-11-16 — D24: D23 withdrawn in part; P3B killed the last lead out of sample; beta product is next**
- The reviewer challenged D23 correctly: it answered "stop searching for alpha" but wrote
  "the programme is concluded", which ends the assignment. The assignment is a bot that makes
  money. Falsifying alpha is a finding, not a finish line.
- Tested the one remaining lead instead of parking it for years: `SPECS_P3B.md` frozen first,
  then the h=1 reversal on **2016-11-06 → 2021-10-31** (394 usable / 171 tradeable, 171/171
  real release slots, 0 return mismatches). Result **0/6**: gross +0.34 bp, net −4.71 bp,
  CI [−31.73,+28.32], t_ind −0.45, DSR(N=86) 0.004, 1/3 eras, 4× spread −8.26 bp, and worse
  (−19.06 bp) excluding Mar–Apr 2020. The in-sample t = −3.71 was sample-specific. Event drift
  **and** event reversal closed by test. Record: `docs/V2_P3B_TEST_2026-11-16.md`.
- **D24 decision:** the alpha programme stays closed at 86 comparisons; the *work* continues on
  the only book with positive measured expectation — the W18 long-only trend book (+3.69%/yr
  net, 4.6% vol, MDD −11.7%). It is now measured on the **17 instruments this account can
  trade with real carry on every one** (5 indices, 7 FX, 3 metals, 2 crypto; bond ETFs are not
  tradeable, oil/gas carry is a unit artefact), under `SPECS_BETA1.md` frozen before the run.
  Then shadow, then demo at 0.25×. Labelled beta everywhere; never called an edge.
- Stated in advance, so it cannot be reframed: 67.3% of that book's P&L is crypto, and ex-crypto
  long-only is SR 0.27 with a CI spanning zero. If the 17-instrument product cannot earn, the
  finding is that this account cannot productise even its beta — a cost-structure question, not
  a reason to try a seventh pattern.
- No account action. Book flat at $99,999.99, runner down, all switches `false`.

**2026-11-16 — BETA1: 4/4 pass, and the label is CRYPTO-BETA (81.5% of P&L)**
- Froze `SPECS_BETA1.md` at `39f7fd1` before computing anything: 17 instruments that have a
  broker symbol *and* a carry that is a rate (5 indices, 7 FX, 3 metals, 2 crypto). Excluded the
  3 bond ETFs (no symbol) and oil/gas (unit-artefact carry), with reasons in the spec.
- Baseline check first: the same code on the full 22-asset panel reproduced W18 exactly
  (**SR +0.80, +3.69%/yr**), so the restriction is the only difference.
- Result: **+3.74%/yr, 4.8% vol, MDD −11.9%, SR 0.78, CI [+1.86,+5.68], 3/3 eras positive,
  2× spread +3.54%** — conditions 1–4 all pass. Gross +4.86, spread −0.20, financing −0.92.
- **The decomposition bug is the story of the day, in a small way.** The first table divided each
  asset by its own history length and reported crypto at 47.4% (a "diversified" label). Fixed to
  a common time denominator and reconciled to the portfolio return (**diff 0.000**): **crypto is
  81.5% of net P&L on 7.6% of notional**, and **ex-crypto E3 is +0.04%/yr**. The label rule fired:
  product name is **CRYPTO-BETA**. Record: `docs/V2_BETA1_TEST_2026-11-16.md`.
- Next: pure weights module + test reproducing the backtest on known dates, then 10-day shadow
  (log-only, 2× slippage abort), then demo 0.25×. Nothing trades today.

**2026-11-16 → 18 — the shadow caught BETA1's construction bug; BETA1b failed; D25: no deployment**
- Built the shadow logger first (`v2/execution/beta_shadow.py`, 20/20 checks, log-only) and ran it
  against the live terminal (login 474228887, equity $99,999.99). It exposed that the "17-asset"
  book held **9.4 of 17 assets per day (5.7 on Mondays)**: union-calendar row shifts NaN'd
  non-crypto assets, a double shift widened the window, and `/available` relevered the survivors.
- Froze `SPECS_BETA1b.md` at `f2252bd` **before** the corrected run: own-session 60d lookback,
  60-return vol with min 45 observations, **fixed ÷17**, financing every calendar day.
- Result: **+0.79%/yr, 2.7% vol, MDD −6.2%, SR 0.29, CI [−0.23, +1.29] → condition 1 FAILS.**
  69.6% of P&L is crypto; ex-crypto +0.24%/yr (CI [−0.58, +0.88]). BETA1's +3.74%/yr is marked
  superseded as a measurement; both numbers stay. Record: `docs/V2_BETA1B_TEST_2026-11-18.md`.
- Ran the two diagnostics the frozen documents required (`beta_productb_diag.py`):
  - **benchmark (W18 §2.1):** static hold of the same 17 = +5.06%/yr (SR 0.55, CI [+0.64,+6.32])
    but **MDD −26.8%** → fails the −25% gate; at matched vol +1.49%/yr beats trend's +0.79.
  - **sizing:** ×3.67 to 10% vol gives +2.91%/yr, CI [−0.85,+4.74], SR 0.29 unchanged.
  - **venue:** at 0% financing trend SR 0.74 vs hold SR 0.88 — the ranking never reverses.
- Code corrected so the superseded rule cannot run under the validated name: `beta_book.py` now
  implements BETA1b (9/9 checks, reconciles to `beta_productb` at 5e-14, fixed-/17 check proves
  8 missing assets are not relevered); the shadow is marked **NOT DEPLOYED**. The first shadow
  session was on void BETA1 weights and is not evidence of anything.
- Decision **D25**: no deployment, account flat, no re-tune, trial count still 86. Reopening needs
  a different object, not a different parameter.

**2026-11-18 (later) — reopening brief written; F1 funding-carry feasibility PASSES**
- `docs/V2_REOPENING_BRIEF_2026-11-18.md`: five candidate objects (F1 perp funding carry, F2
  futures roll, F3 vol risk premium, F4 cross-sectional equity factors, F5 dividend/earnings drift
  — **rejected**, same event object as P3/P3B). Ranked; gate restated (DSR at N ≥ 87 for anything
  tested now); stop rule fixed so this cannot become a carousel. F1 first because it is the mirror
  of the binding financing constraint, needs no price forecast, and is measurable with public data.
- Probed data reachability: Binance funding/klines and Bybit funding all HTTP 200; **CBOE is
  blocked from this machine** (expired TLS cert), which is one concrete reason F3 is not first.
- `research/alpha/funding_data.py` + `funding_feasibility.py` written; feasibility is **data only,
  no strategy return**.
- **F1 feasibility: PASSES 9/9 per symbol.** BTC 7,879 funding intervals from 2019-09-10, ETH 7,645
  from 2019-11-27; 100% 8h regularity; max |rate| 0.30%/0.375%; spot/perp overlap 2,629/2,549 days
  (100% of perp days); cross-venue correlation 0.850/0.890; mean daily funding **+2.92/+3.09 bp**
  (Binance), positive on 88.2%/86.1% of days.
- **One check failed first and was amended on the record.** All-days cross-venue sign agreement was
  84.9%/86.6%. Diagnosis (run before changing anything) showed it was noise near zero: 92%/94%
  above a 2 bp daily sum, 96%/99% above 10 bp, with magnitudes agreeing to under 2 bp/day. Check 5
  became sign agreement ≥90% **conditional on |sum| > 2 bp** + correlation ≥0.80 + unchanged 5 bp
  difference — **before any return existed**. Both the failure and the amendment are in the doc.
- Record: `docs/V2_FUNDING_FEASIBILITY_2026-11-18.md`. Next artifact is a frozen
  `SPECS_FUNDING.md`; no number is known yet and none is claimed.

**2026-11-18 (later still) — F1 tested once: FAILS, and the benchmark locates the loss in the bot**
- Froze `SPECS_FUNDING.md` at `e61ca58`; two dated amendments before the recorded run (§1.1 daily
  discretisation of the 8h rule; §5.8 the gate's passive-carry benchmark, which the first draft
  had wrongly set to "cash").
- **Two implementation defects caught before any number was recorded**, both disclosed in the doc
  and the spec: leverage creep (net-delta band let gross reach 8.16× against a 1.25× capital base),
  and a sign error that made *doubling* costs *raise* the return. Fixed, then run once.
- **Result: +2.32%/yr, CI [−1.37, +6.73], SR 1.60, MDD −18.77%, t_ind 1.21, 1/3 eras → 4/7
  conditions fail.** Decomposition: funding **+10.23**, basis +0.16, fees **−7.12**, slippage
  −0.95. The rule flips ~50×/yr per asset at 0.34% a round trip.
- **Benchmark: passive carry (always on) +9.31%/yr, CI [+6.54, +12.81], t_ind 6.06, MDD −1.28%.**
  Rule − passive = **−6.99%/yr, CI [−8.43, −5.53]**. The premium is real; the timing overlay is
  what loses. Alpha trials now **87, closed**.
- Decision **D26**: F1 closed as tested, no retry; the product is a **position, not a bot**; the
  instrument does not exist on Exness, so deployment is a **venue decision** for the reviewer with
  a number attached (+9.31%/yr before exchange, liquidation and regime risk, which are named).
  F2/F3 need venues this account lacks; F4 pays the same 4–9%/yr long financing. **The venue is
  the binding constraint.**
- Record: `docs/V2_F1_FUNDING_TEST_2026-11-18.md`.

**2026-11-18 (latest) — the funded-account question: measured, and rejected**

- Reviewer asked whether the carry can run on a funded/prop account, which is the obvious next
  probe after "the venue is the constraint". Researched the current rule landscape (hedging,
  arbitrage, spot-in-futures clauses, swap direction) and then **measured** the one structure that
  is actually permitted instead of arguing it.
- `research/alpha/prop_account_math.py`: every rolling 252-day window, BTC+ETH, under Propr
  Classic 1-Step (6% static DD, 3% daily, 10% target, 80% split, $999/$100k). **Carry: 0.0% breach
  at 0.25x–2.00x, EV +$4,000 to +$11,503. Naked short perp: 75–83% annual breach, EV −$999 at every
  size;** of passing evaluations 2.5%/0.6% of funded years survive at 0.25x, **0/409 and 0/407** at
  1.0x. The evaluations that pass are selected for the regime that kills the funded year.
- The four joins and why each fails: carry in one prop account (no spot market; HyroTrader bans
  spot trading and "combining spot and margin" by name), spot elsewhere + perp on the prop
  (cross-firm hedging — 16/17 futures firms, FTMO across other providers, Propr "against an outside
  exchange"), same-account CFD hedge (short **pays** swap −4% to −15%/yr → sign inverts), naked
  short perp (permitted, measured above).
- Decision **D27**: funded accounts are **not a venue** for this strategy — rejected for a
  structural reason, not a rule threshold. No evaluation purchased, no capital moved, nothing
  deployed. Trials remain **87**. Rule citations are dated snapshots; the reopening condition is
  written down (spot **and** perp on one underlier inside one funded account, exchange-rate funding
  passthrough).
- Record: `docs/V2_PROP_ACCOUNT_2026-11-18.md`.

---

## 12. Open questions for the owner (reviewer)

**Standing note (D24):** I do not hold decisions open awaiting approval. The items below are
either answered by evidence or declared by me; they are listed so the reviewer can object, not
as a queue the work waits on.

1. **Legacy tickets — resolved, do not re-litigate.** The five were flattened deliberately
   (D19): all closed, net **−$0.01** from the deals. Worst case was $191 (0.19% of equity).
   Nothing re-opens them.
2. **Balance discontinuity acknowledged?** The $100k reset writes off the −$144 fortnight as
   a measurement regime, not as a loss to recover. Confirm that is understood, because the
   alternative — "trade until the old number is back" — is how accounts die.
3. **Risk appetite — moot (D25).** The beta product is not deployed, so no sizing question is
   live. For the record: at the measured sizing it was 4.6% realised vol and −11.7% MDD; the
   *basket* it was compared against runs −26.8% MDD at full size, which is why it fails the gate.
4. **Time budget — no longer a question.** The alpha programme (4–8 weeks, no trades) is
   finished; there is no open-ended research phase left to fund.
5. **Crypto concentration — was 67–82% of the book's P&L, now moot (D25).** Nothing is deployed.
   If a future object is brought forward, its crypto share is printed every cycle as before.
6. **The h=1 event reversal is dead, not parked (P3B, D24).** It was tested out of sample and
   failed 0/6. D23's three reopening conditions are void — there is nothing to reopen. A future
   agent must not cite them.
7. **What is left to decide (D25) — not asked, reported.** No rule measured on this account
   clears the gate. The next candidate must be a *different object* (an instrument class or data
   source this account does not currently offer), pre-registered, and would be alpha trial ≥87 at
   DSR N≥86. A lookback, filter, universe subset or "small size to see" on the falsified books
   is not authorised.
8. **The funded-account route is answered, not parked (D27).** It was the natural escape from
   "the venue is the constraint", and it is closed on measurement: the carry breaches a prop risk
   rule **0.0%** of the time, and the only structure a prop account can hold loses the fee with
   near-certainty. **Do not buy an evaluation to test it.** The listed reopening condition
   (`docs/V2_PROP_ACCOUNT_2026-11-18.md` §5) is the only thing that would change the answer, and
   no programme in the survey meets it.
9. **One decision genuinely remains, and it is the reviewer's.** The carry is the only object in
   the programme with a positive measured expectation (**+9.31%/yr, CI [+6.54, +12.81], MDD
   −1.28%**). It needs an exchange account with perpetuals and owned capital — not this MT5
   account, and not a prop account. Whether to open that account is a venue decision, with the
   unmeasured risks named in D26 §4 (exchange solvency, intraday liquidation, funding regime).
   Until then the correct state is $100k flat and no runner.
