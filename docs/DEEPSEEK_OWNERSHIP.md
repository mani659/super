# DeepSeek ownership — V2 trading bot

**Last updated:** 2026-11-16 (Mon) 01:30 — after the Sunday open, mid-flatten.
**Role:** delegated owner-operator of the V2 bot. This document is the handoff: if the
session ends, the next agent (or the human owner) resumes from here without re-deriving
anything. It is deliberately blunt about what has failed.

**Read §0 and §7 first.** Everything else is evidence.

---

## 0. The 60-second version

- **V2 is not trading, and the book is flat.** The runner is **down** (stopped 2026-11-15
  13:06) and every entry switch is `false`. The 5 legacy CAB tickets were flattened on
  16 Nov for a net **−$0.01** (see §3.1); worst case had been 0.19% of equity. No strategy
  is live, and none will be until a rule clears §10.

- **The $100k is a measuring instrument, not capital at work.** It exists so min-lot size
  stops distorting symbol selection (at $3.5k, 0.01 lots of gold was 2.7% risk and forced six
  "risk-fit" exclusions that were artefacts of balance). It changes what can be *measured*,
  not what is *traded*. If research produces no rule that clears the gate, the correct
  outcome is $100k sitting flat.
- **Five families have been tested and falsified** on real data: H4 inversion patterns,
  broad cross-asset trend as *alpha*, carry-by-harvesting, the short-side pivot that was
  supposed to replace carry, and — as of W18 — **long-only trend as alpha**. Numbers in §4.
  Three of the five were killed *before* being built, which is the gate doing its job.
- **The cost structure of this account is the binding constraint, not signal quality.**
  Long positions pay 4–9%/yr financing; shorts pay zero; positive carry is never passed
  through. High-frequency trading pays spread instead. Both sides of that trade-off are
  now measured.
- **Next action: P3, event drift — the last open door.** The W18 benchmark test failed
  (`docs/V2_W18_TEST_2026-11-16.md`): long-only trend beats an unlevered basket
  (+2.68%/yr, CI [+0.89,+4.50]) but **not an equally-risky one** (+1.87%/yr, CI
  [−0.21,+3.92], t-ind 1.80). It is beta with a risk overlay; the family is closed. What
  remains is whether scheduled macro events produce 1–5 day drift that survives costs —
  data collection only, with a `<100 usable events` discard condition written before
  collection. If that fails, the finding is "no edge found on this account".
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
| **P3** W20 | text/event drift (the only place an LLM adds information, not code). **The last open door.** | n ≥ 100 events, survives costs |
| **P4** W21 | 4-week shadow, log-only — **only if P3 passes** | tracks backtest |
| **P5** W22+ | demo live 0.25× size — **only if P3 passes** | 40+ trades within shadow CI |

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
7. **Thu:** P3 event table, count against the ≥100 discard condition. No test yet. This is
   now the **only** open door; if it fails, write "no edge found on this account" and stop.
8. **Fri:** week read; update the decision log; state plainly whether anything trades.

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

---

## 12. Open questions for the owner

1. **Legacy tickets — resolved, do not re-litigate.** The five were flattened deliberately
   (D19): all closed, net **−$0.01** from the deals. Worst case was $191 (0.19% of equity).
   Nothing re-opens them.
2. **Balance discontinuity acknowledged?** The $100k reset writes off the −$144 fortnight as
   a measurement regime, not as a loss to recover. Confirm that is understood, because the
   alternative — "trade until the old number is back" — is how accounts die.
3. **Risk appetite for the first live rule.** The gate implies a strategy with
   SR 0.5–0.8 and drawdowns of 15–25%. Is that acceptable, or do you want a lower-vol,
   lower-return profile? (Nothing has passed the gate, so this is still hypothetical.)
4. **Time budget.** The programme is 4–8 weeks to a shadow-tested rule. Confirm that a
   month of "no trades, only research" is acceptable — the alternative is trading noise.
5. **"Hold crypto, sized by volatility" — answered by the data, not by preference.** W18
   showed the whole long-only trend book is beta at matched risk, and crypto is the majority
   of its P&L. The bot should not trade it. If you want BTC exposure, own BTC; the question
   that remains is P3, not W19 (which is cancelled).
