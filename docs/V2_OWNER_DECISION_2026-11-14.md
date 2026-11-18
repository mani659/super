# V2 owner decision â€” 14 Nov 2026

Continues `docs/V2_OWNER_DECISION_2026-11-01.md` (D1â€“D10). Evidence for this entry:
`docs/V2_REPLAY_2026-11-14.md` and the statement `v2/ReportHistory-474228887.html`.

## Context

Since the 1 Nov detach the account went **$3,616.06 â†’ $3,471.67 (âˆ’$144.39)** over 137
closes, all `CAB_INV_V2`. Win rate 22.6%, PF 0.72. Bot-initiated closes were
**âˆ’$258.32** while broker trailing-stop exits were **+$114.55**. 37 closes landed at
~4.00h with a **0% win rate (âˆ’$209.28, 40% of all losses)**.

The 14 Nov replay (M1â†’H4 bars decoded from the terminal's own history cache, no
terminal started) reproduced that pathology exactly â€” 7,400 of 7,495 exits were the 4h
close â€” and then tested exit variants on identical entries.

## Decisions

### D11 â€” Exit rule: two consecutive H4 bars against the position

Approved and implemented (`v2/bots/cab_bot.py`). The old close fired on the first
adverse candle, because a long's entry bar is itself bullish and one down-bar completes
the "bearish inversion". Management now also runs on every new H4 bar instead of only
on entry-pattern bars.

Replay verdict: **correct bug fix, not a profit fix.** Paired against the live rule on
the same entries it is expectancy-neutral (mean âˆ’0.004R, t = âˆ’0.50, median âˆ’0.078R,
better in 26.8% of trades). It halves the trade count, which halves spread cost. Kept
as hygiene. Locked in by `test_v2_cab_exit_rule.py` (9 tests).

### D12 â€” Drop the min-lot symbols

`XAUUSDm`, `XAGUSDm`, `USOILm` removed from the CAB book. At `volume_min` 0.01 their
2.5â€“3.5Ã—ATR stops risked $30â€“94 per trade â€” up to 2.7% of equity, 5Ã— the 0.5% target â€”
and the `risk_guard` min-lot exemption cannot size them down. `BTCUSDm` was already out
via D6. USOIL is the deliberate sacrifice: it was the only positive symbol since detach
(+$79.47), but on sizing, not on edge.

### D13 â€” Telemetry repaired (measurement only)

- `v2/execution/trade_manager.py`: the broker-close recorder no longer sits behind the
  early returns in `manage_open_positions`, so a close that flattens the book is still
  written. Guarded by `positions_total()` so a failed `positions_get()` cannot write
  false exit rows. This is why only 14 of 137 closes reached `v2_exit_ledger.csv`.
- `v2/bots/cab_bot.py`: `TradeSignal` now carries the sized `volume`, so `risk_guard`
  records `risk_usd` / `risk_pct_equity` instead of 0.0. It has been blind since
  2026-10-31 11:56.

Neither change alters what is sent to the broker. `risk_guard` stays in `log` mode;
enforcement is still **not** approved.

### D14 â€” Drop the two highest-friction FX pairs

`EURGBPm` and `AUDNZDm` removed. Measured spread is **6.1%** and **4.6%** of the stop
distance (median, `logs/v2_risk_guard.csv`, 2â€“13 Nov). The replay put them at âˆ’0.066R
and âˆ’0.026R net per trade under the live rule â€” the worst of the retained set. At 0.5%
risk on a ~20-pip stop they cannot pay their own spread.

CAB configs remaining: `ETHUSDm`, `EURUSDm`, `GBPUSDm`, `USDJPYm`.

### D15 â€” Retire the CAB H4-inversion entry

`switches.cab_enabled = false`. The replay shows the entry grosses **+0.011R** and nets
**âˆ’0.016R** per trade (95% CI [âˆ’0.024, âˆ’0.005], n = 7,495): the edge is zero and the
friction is real. No exit variant tested â€” hold-to-stop, ATR 1.0â€“4.5, hold caps 24h to
1920h â€” survived a drop-best-5% test; the best-looking arms were tail artifacts.

`false` blocks new entries only. Any open position is still fully managed if a runner is
started. The runner itself **stays down** (D10: nothing auto-restarts it).

No `risk_percent` change. No guard enforcement. No live deploy.

### D16 â€” No replacement entry yet; W18 is a build week

A pre-registered screen of seven entry families (H4 momentum, short-term reversal,
Donchian breakout, compression breakout, session/time-of-day, volatility regime,
cross-sectional momentum) on the four retained symbols found **no entry with a stable
positive expectancy in 2026**. Details: `docs/V2_ENTRY_RESEARCH_2026-11-14.md`.

Key points, because they set expectations for the next fortnight:

- Momentum has no stable sign: it lost through the Janâ€“Aug range and won in the Sepâ€“Nov
  trend. Fixed rules cannot know which regime they are in.
- The naive t-statistic on overlapping forward returns overstates significance by ~5x
  (USDJPYm: t = âˆ’7.5 naive, âˆ’1.3 on non-overlapping windows). Every large t in the screen
  is of that kind.
- One cell survived both halves and the drop-best-5% test â€” EURUSDm momentum in the
  high-volatility tercile â€” but its block-bootstrap CI still includes zero and it amounts
  to ~8â€“12 independent windows. **That is a hypothesis, not an edge.**

W18 is therefore a build week: freeze at most two rule specs *before* testing, build a
rolling walk-forward validator, and let the gate decide. No live capital moves.
See `docs/V2_W18_PLAN.md`.

## What would reopen this

A different entry â€” not a different exit on this one â€” cleared on the same harness with:

- n â‰¥ 200 entries,
- mean net R > 0 with a 95% bootstrap CI excluding zero,
- **positive after dropping the best 5% of trades** (the test every arm above failed),
- a single parameter neighbourhood, not a lone spike in a grid.

The harness is reproducible: `research/v2_replay_2026_11_14/`.

## Operational state at close of 14 Nov

- Runner down. No `terminal64`, no `v2_unified_runner` python process.
- Last heartbeat 16:13: equity $3,488.81 vs balance $3,471.67, i.e. ~+$17.14 floating â€”
  one ETHUSDm position (ticket 2768887375) was open when the runner stopped. Market
  closed until Sun ~22:00 UTC; a broker-side SL still protects it.
- All changes uncommitted in the working tree. Backups:
  `config/v2_config.json.bak-2026-11-14-precabdrop` (before the symbol drops) and
  `config/v2_config.json.bak-2026-11-14-pretire` (before D15).

---

## D17 â€” the exit fix does not cover the path that manages live CAB positions

**Decided 2026-11-15.** Recorded as a defect, not fixed live.

`trade_manager.manage_open_positions()` dispatches magic `999555` to
`CABLegacyManager.manage_fluid_logic()` (`v2/execution/trade_manager.py:294-295`). That
manager closes on **OSI**: a *single*-bar H4 inversion
(`v2/execution/cab_legacy_manager.py:327-342`), plus **REAPER** (R <= -0.50 and the last
closed H4 bar against the position).

The 2-bar exit rule fixed on 14 Nov lives in `v2/bots/cab_bot.py:183` and only runs for
symbols present in the CAB config â€” which is now empty. **So the live management path for
CAB tickets still contains the rule that produced the measured pathology** (37 closes at
~4.00h, 0% WR, -$209.28). The 14 Nov fix is correct but out of scope for legacy tickets.

Why not fixed today: the market opens within hours, this path has no unit test, and the
exposure is 0.19% of equity. Changing live exit logic unvalidated, on a Sunday, is the wrong
trade. Fix in W18 with a known-answer test on synthetic bars (same shape as
`test_v2_cab_exit_rule.py`), then re-run the replay.

**Predicted effect at the first H4 close after open** (computed from the terminal's own
Friday bars, `research/alpha/predict_legacy_exits.py`):

| symbol | R now | OSI | REAPER |
|---|---|---|---|
| AUDNZDm (buy) | -0.04 | **FIRE** | - |
| USOILm (sell) | -0.03 | **FIRE** | - |
| GBPUSDm (sell) | +0.19 | - | - |
| USDJPYm (sell) | +0.19 | - | - |
| XAGUSDm (sell) | +0.14 | - | - |

i.e. two tickets are likely closed at roughly flat, three ride their SLs.

## D18 â€” runner is up, and it is management-only

Owner started the runner 2026-11-15 12:48 and reset the demo balance to **$100,000.00**.
Every entry switch is `false`, so it **cannot open anything**; it manages the 5 legacy
tickets and nothing else.

Do **not** turn switches off to "stop it managing" â€” `false` blocks entries only, and that
asymmetry is deliberate (the class of bug fixed in the previous session).

**Stop the runner once those 5 tickets are flat.** With no positions it makes no decisions
but still cycles every symbol roughly once a second, emitting `ENTRY BLOCKED` and growing
`logs/v2_unified_runner.log` (~44 MB and climbing) for no information.

---

## D19 â€” flatten the legacy book at open, and keep the runner down

**Decided 2026-11-15 13:06.** This supersedes D18's "stop it once flat" ordering.

The five open tickets are exposure with no thesis: the entry is retired, four of the five
symbols were deliberately dropped from the book, and the only manager left is the single-bar
OSI measured at 0% win rate (D17). Letting a retired rule decide the exits on a Sunday open
is not a decision, it is an accident. So:

1. **Runner stopped** (PIDs 7428/10908) before the open, so nothing competes for management.
2. **`tools/close_all.py --execute --wait-open`** (PID 7788) closes every position and exits.
   * dry-run verified first (it lists the book and sends nothing);
   * `positions_get()` is disambiguated with `positions_total()`;
   * the symbol's supported filling mode is used, not an assumed IOC;
   * markets that are still closed (retcode 10018) are retried every 60 s, with each failure
     reason logged once rather than every minute;
   * **it is a one-shot**: it never starts the runner and it exits flat or at the deadline.
     Not a watchdog, so D10 is untouched.
3. Verification: `logs/manual_flatten.log` must end with `RESULT: flat`. Anything else leaves
   a ticket on its broker SL and needs a manual close.

**What the $100k is for.** Not trading. It removes the min-lot distortion that forced six
"risk-fit" exclusions at $3.5k (0.01 lots of gold was 2.7% risk), so symbol selection and a
20-leg book can be measured honestly. It changes what can be measured, not what is traded.
Nothing is deployed to it, and if the research produces nothing that clears the gate, the
correct outcome is $100k flat â€” not $100k busy.

**Abort:** `Stop-Process -Id 7788`. The positions then keep their broker SLs, which is the
state they were in before this decision.

### Addendum 2026-11-16 01:05 â€” the flatten job crashed on a logging line

First successful close, then an `AttributeError` killed the job: `OrderSendResult` has no
`.profit` attribute, and the success log line read it. Result at crash:

- **closed:** USDJPYm (+$1.97 net), which is the ticket the job was logging when it died;
- **left open:** GBPUSDm, XAGUSDm, USOILm, AUDNZDm â€” with no process managing them.

Fixed the same minute:

1. `describe_close()` formats the result using only attributes MT5 guarantees
   (`price`, optional `deal`) and reports the position's profit at snapshot instead.
2. The per-position close is wrapped in `try/except` â€” a formatting or attribute error can
   never abort a flatten again.
3. `10011` (off quotes) added to the retry codes; it is normal in the first minutes of a
   session.
4. `test_close_all_logging.py` pins the formatter against a minimal result object (no
   `.profit`, and a second case with no `.deal`). Two checks, passing.

Re-run results: GBPUSDm -$2.91 and AUDNZDm -$8.00 closed; XAGUSDm and USOILm still report
**market closed** (metals and energy do not open with FX). A background job (PID 12884) is
retrying them every 30 s with a 16 h deadline. Balance 01:16 = **$99,991.06**, equity
$100,003.65, two positions open.

**Two lessons recorded, not just fixed:**

- An unattended script's **logging path is part of its safety surface**. The trading logic was
  correct; the reporting killed it. Test the formatter, not only the order path.
- "Market open" is **per symbol**, not a timestamp. The per-symbol retry loop was right for
  the wrong-looking reason, and it is why FX closed while metals waited.


### D19 outcome, 2026-11-16 02:05 â€” flat, for one cent

`tools/close_all.py` exited with `RESULT: flat`. All five tickets closed, across two sessions:
FX at 01:05â€“01:06, energy and metal at 02:01â€“02:05. Verified from `history_deals_get`, not from
the pre-trade snapshots:

| ticket | symbol | close | profit |
|---|---|---|---|
| 2767490694 | USDJPYm | 159.75700 | +1.97 |
| 2767490611 | GBPUSDm | 1.32304 | -2.91 |
| 2768887309 | AUDNZDm | 1.22372 | -8.00 |
| 2768887207 | USOILm | 87.31900 | +3.13 |
| 2767491050 | XAGUSDm | 48.88900 | +5.80 |
| | | **net** | **-0.01** |

Zero swap, zero commission on the closes. Balance 100,000.00 -> 99,999.99, equity equal,
margin 0, `positions_total=0`, `orders_total=0`.

Three things worth keeping:

1. **The worst case never happened, and the best case did not either.** Worst case on the SLs
   was $190.60 (0.19%); floating at the Sunday open was +$17.14. Both were noise around zero.
   That is the argument for closing on thesis, not on P&L: the decision was right because the
   manager was broken, not because the number looked good.
2. **Snapshot profit is not realised profit.** XAG was logged `profit_at_snapshot +5.30` and
   realised +5.80. Any P&L taken from a position snapshot is an estimate; deals are the record.
3. **A one-shot job that waits is still a one-shot job.** It ran 13 hours, closed on two
   different schedules, and exited. It never started the runner and needs no supervision now.

The account is now a clean measuring instrument: flat, runner down, every entry switch `false`.
Nothing trades until a rule clears the gate in `V2_ALPHA_PROGRAM_2026-11-14.md` section 10 and
`research/alpha/SPECS_W18.md`.


---

## D20 - the trend family is closed: it is beta at matched risk

**Decided 2026-11-16**, immediately after the W18 benchmark test. Record:
`docs/V2_W18_TEST_2026-11-16.md`.

The frozen spec (`research/alpha/SPECS_W18.md`) tested long-only trend on 22 assets against an
always-long basket of the same assets, same per-asset vol target, same costs and financing. The
frozen run **passed all seven conditions** (alpha +2.68%/yr, CI [+0.89,+4.50], t-ind 3.09).

It also refuted its own benchmark's premise in the same output: B1's realised vol was **3.3%**
against the strategy's **4.6%**. Trend selection holds only the assets whose trend is positive,
so the book is concentrated; the always-long basket is diversified across all 22. Part of that
alpha was the price of 1.4x the risk, not skill.

One amendment was declared **before** running it (`SPECS_W18b.md`), changing nothing but the
benchmark: B1' = B1 scaled by `vol60(S)_{t-1} / vol60(B1)_{t-1}`, clipped to [0.25, 4.0]. That
direction is the only admissible one after a pass - it makes the test harder.

**Result: alpha' +1.87%/yr, 95% CI [-0.21, +3.92], t-ind 1.80.** Conditions 1, 2 and 3 fail.
Under the rule written before the run, that closes the trend family.

What the strategy actually is: **+3.69%/yr at 4.6% vol, with a -11.7% drawdown where
buy-and-hold drew down -51.2%.** That is a long, risk-managed way to hold the basket. Beta with
an overlay. This programme does not trade beta it cannot charge for, so it does not trade this.

**Consequences, effective now:**

1. **No re-parameterisation.** No 120d or 250d variant, no monthly rebalance, no ex-crypto
   rescue, no third spec. Each would be a new trial against data already seen.
2. **P2 (combine survivors) is cancelled** - there are no survivors to combine.
3. **P3 event drift is the only open door**, and its discard condition (<100 usable events from
   official sources) was written before collection. Data only this week.
4. **If P3 fails, the finding is "no edge found on this account"** and the account stays flat
   at ~$100k. That is an acceptable outcome and will be stated in one sentence, not dressed up.
5. **Nothing trades.** Runner stays down, every entry switch `false`, no order-emitting code.

Two lessons worth keeping beyond this decision:

- **Check the premise of a benchmark, not only its output.** "Same vol target" is not "same
  realised vol". Had the amendment not been run, a false edge would have gone to shadow.
- **A pass whose stated justification is false is not a pass.** The correct response is to
  tighten the test, declare it first, and accept the answer - not to keep the flattering run.

---

## D21 - P3 event data is feasible: 382 usable events, P3 stays open

**Decided 2026-11-16**, as owner, after the W18 trend family was closed (D20). Record:
`docs/V2_W18_P3_FEASIBILITY.md`.

The P3 discard condition was written before collection (`research/alpha/SPECS_W18.md` Â§3):
**fewer than 100 usable events -> P3 is closed as unmeasurable.** A 12-month window cannot
answer it (the eight families total 83 events/yr by construction), so the probe fixed a
**260-week window, 2021-11-07 -> 2026-10-31**, before fetching.

**Result: 382 usable events.** 260 ForexFactory weekly pages parsed to 24,534 rows -> 400
deduped family rows -> **382 usable** (FOMC 40, ECB 39, BoE 39, RBA 45, US CPI 58, NFP 56,
EA HICP 45, UK CPI 60). 9/9 known-answer timestamps pass; each family appears only at its real
release slots. 18 events excluded and audited, never imputed (14 EA HICP + 1 ECB are Yahoo
`EURUSD=X` Friday gaps on month boundaries; 2 NFP are Good Friday; 1 NFP is an untimed negative
print), so 382 is a lower bound.

**Provenance, stated plainly.** ForexFactory is a free aggregator, not a primary source.
Timestamps and actuals were spot-checked against primary releases **4/4** (BLS CPI, BLS NFP,
Fed statement, BoE decision). Consensus has no official historical archive, so a literal
"official-only" reading yields 0 events and would close P3 by construction. That deviation is
recorded here so it cannot be re-litigated later.

**Consequences, effective now:**

1. **P3 stays open.** The discard condition is not met (382 >= 100).
2. **Next is one preregistered edge run** of the Spec B rule exactly as frozen - same eight
   families, same exposed assets, entry at release-day close, 1/3/5-day horizons, `data.COST_BPS`
   charged. No new families, no re-tuning after seeing the result.
3. **This week was data only.** No return, t-stat, Sharpe or p-value was computed for the rule.
   The CSV's forward returns are inputs, not a result.
4. **Nothing trades.** Runner stays down, every entry switch `false`, no order-emitting code.
   If the edge test fails, the finding is "no edge found on this account" and the account stays
   flat at ~$100k.

---

## D22 - P3 event drift failed its preregistered test: the last door is closed

**Decided 2026-11-16**, as owner. Record: `docs/V2_P3_TEST_2026-11-16.md`. Spec:
`research/alpha/SPECS_P3.md`, frozen at `6aefd27` **before any return was computed**.

The spec fixed, in advance: 182 tradeable events (nonzero surprise), direction = sign(surprise),
entry at the release-day close, h=3 primary (h=1/5 only to agree in sign), real broker swap plus
2x and 4x spread, block-bootstrap CI, `t_ind` on non-overlapping events, DSR at N=84, positivity
in 2 of 3 eras, and a written power floor (~0.31% per event).

**One run. 6 of 7 conditions fail.**

| horizon | gross | net | 95% CI | t_naive |
|---|---|---|---|---|
| 1 day | -19.35 bp | **-24.52 bp** | [-42.40, -6.48] | -3.71 |
| 3 days (primary) | -4.17 bp | **-11.33 bp** | [-38.27, +17.87] | -1.02 |
| 5 days | -6.63 bp | **-15.48 bp** | [-55.13, +21.92] | -1.10 |

`t_ind` = -0.71 on 166 non-overlapping events; DSR(N=84) = 0.00; daily series -2.57%/yr,
SR -0.34, MDD -25.1%. Only era positivity passed (2/3).

**It failed gross.** At h=3 the mean is -4.17 bp *before* spread or swap - there was no drift to
charge costs against. This is a cleaner kill than W18: not "an edge eaten by financing" but no
edge.

**Consequences, effective now:**

1. **P3 is closed.** The event-drift family is not re-parameterised: no other horizon as the
   decision, no z-weighting, no family subset, no different seed, no extended sample.
2. **The programme's finding is "no edge found on this account."** Five earlier families were
   falsified (H4 inversion, trend-as-alpha, carry, short-side pivot, long-only trend); this was
   the sixth and last.
3. **P4 (shadow) and P5 (demo live) are not entered.** Nothing passed the gate.
4. **The h=1 reversal is a lead, not a result.** It is negative and clear (t = -3.71), but
   flipping the sign after seeing the data is exactly the post-hoc re-parameterisation the spec
   forbids. It may only be tested on data not yet seen, under a new preregistered spec, with its
   own trial count - and only if the owner decides to fund that question.
5. **Nothing trades.** Runner down, every entry switch `false`, no order-emitting code. Account
   flat at $99,999.99.

The honest summary for the owner: the bot has not found a repeatable edge on this account's
cost structure. Keeping it flat is the correct operation. The next move is a strategic choice
(accept flat, fund a new unseen-data question, or change the cost structure), not another
pattern hunt.

---

## D23 - Programme concluded: the bot stays flat and no new pattern search is authorised

**Decided 2026-11-16 as owner**, after D22 (P3 failed gross). This is the decision D22 deferred.

**The decision.** The alpha research programme is concluded. The bot does not trade, the runner
stays down, every entry switch stays `false`, and no new pattern search is started on the
existing data. The account stays flat at **$99,999.99**.

**Why stop rather than try a seventh family.** Six families were tested and falsified on real
data (H4 inversion, trend-as-alpha, carry, short-side pivot, long-only trend, event drift) across
~84 comparisons. The last one failed *gross*: no drift to charge costs against. Every additional
search on the same panel raises the multiple-testing bar (DSR is computed at the growing N) and
is drawn from a distribution whose mean has been zero-or-negative in every measured family. The
expected value of "try another pattern" is negative, and manufacturing activity is the failure
mode this programme was built to avoid.

**Explicitly rejected for now:**

1. Re-running P3 with another horizon, subset, weighting or bootstrap seed.
2. Flipping the sign on the h=1 reversal (t = -3.71) and calling it an "overreaction edge" -
   that is a post-hoc re-parameterisation on seen data.
3. Any "small size to see" live or demo deployment. Nothing passed the gate.
4. Relaxing D10 to run an unattended event logger for the reversal.

**The only parked lead, and its reopening conditions.** The h=1 event reversal is the one
plausible signal the data produced. It may be reopened only if **all three** hold:

1. **New, unseen data:** at least 60 tradeable events from releases after **2026-10-31**, so the
   test is genuinely out of sample rather than a re-read of the 182 events that generated the
   hypothesis. At the observed ~36 tradeable events/year that is roughly 1.5-2 years of waiting.
2. **A fresh frozen spec** written before the test, with its own tradeable subset, horizon,
   costs, and trial count N. It is a *new* hypothesis, not a P3 follow-up.
3. **An explicit owner decision to fund it**, because capturing events prospectively needs either
   a background logger (forbidden by D10) or manual collection each session.

Absent all three, the answer remains "no edge found on this account" and the account stays flat.

**Operational state.** Nothing to close, nothing to manage, nothing to watch on V2. Last verified
flat for account **474228887** at 02:05 on 16 Nov, and the V2 terminal was **not running** during
the D23 check, so nothing could have changed it. This decision changes no code and touches no
position.

**Account-identity check, recorded because it nearly produced a false statement.** A read-only
`mt5.initialize()` (no path) attached to **262924445 (Exness-MT5Trial16)**, the CAB standalone
account, not V2's 474228887. It showed one open USOILm position (0.22 lots, +$59.84, magic
`9995553`). The second running terminal is **260714012 (Trial15)**, cab_multi_pair, flat at
$8,426.35. Both are outside V2 scope: I read account identity only, did not touch either
position, and did not read or edit `cab/` or `cab_multi_pair/` code. The finding is a trap, now
recorded as §9.22: always compare `account_info().login` to the account you mean.

---

## D24 - D23 is superseded: the mission continues, the event avenue is closed by test, and the bot moves to implementing the one book with positive measured expectation

**Decided 2026-11-16 as owner-operator.** D23's *finding* stands ("no alpha edge found on
this data"). D23's *conclusion* ("the programme is concluded, no further work") is withdrawn:
it was a category error.

### 1. What D23 got wrong

D23 correctly answered "should we keep searching for alpha on this data?" - no. It then wrote
that answer as "the programme is concluded", which ends the assignment. The assignment, in the
programme document's own words, is *"the process that ends with a bot that makes money rather
than one that explains why it didn't."* A decision that stops all work guarantees the second
outcome.

Falsifying alpha is a finding. It is not the end of the task. A failing family closes a
family; only evidence that *nothing* can be made to earn may end the work. That evidence does
not exist: one book was measured to earn, and D23 never looked at whether it could be run.

### 2. P3B - the last hypothesis is closed by test, not by assertion

D23 parked the h=1 event reversal behind a multi-year wait for new data. That was unnecessary:
the reversal could be tested immediately on the adjacent **2016-11-06 -> 2021-10-31** window,
data that generated no part of the hypothesis. It was tested, under `SPECS_P3B.md` frozen
before any return on that window was computed:

- 394 usable pre-2021 events, 171 tradeable, **171/171 on real release slots**, 0 return mismatches.
- **Gross +0.34 bp/event; net -4.71 bp**; CI [-31.73, +28.32]; t_ind -0.45; DSR(N=86) 0.004.
- 1 of 3 eras positive; at 4x spread -8.26 bp; excluding Mar-Apr 2020 it is *worse* (-19.06 bp).
- **0 of 6 conditions pass.**

The in-sample t = -3.71 was sample-specific. Event drift and event reversal are both closed.
There is no parked lead and nothing to wait for. Record: `docs/V2_P3B_TEST_2026-11-16.md`.

### 3. What the evidence does support

The W18 beta book: long-only trend, 60d lookback, 10% vol target, 22 assets, 25 years, real
broker swap charged on every long.

- **+3.69%/yr net, 4.6% vol, MDD -11.7%, SR 0.80**, CI [+0.41, +1.17], t 4.56.
- Survives **2x spread** (+3.47%/yr, SR 0.76).
- It is **not alpha**: vs a vol-matched always-long basket the alpha is +1.87%/yr with CI
  [-0.21, +3.92] and t_ind 1.80. That is why the alpha gate failed, correctly.
- Two honest caveats, both material: **67.3% of its P&L is crypto**, and the published number
  charges no financing on 5 of 22 assets (3 bond ETFs this broker does not trade, plus oil and
  gas, whose "carry" is a unit artefact). So +3.69% is not yet an implemented-product number.

Both of these are true at once:
(a) the book is beta, and its return is concentrated in crypto;
(b) it is the only positive-expectation return stream measured on this account, and it is a
risk premium, not a backtest artefact.

**"Not alpha" is not "not worth running".** The alternative to a SR 0.80 book that pays
6-9%/yr in financing is not a better book - it is a flat account earning nothing. On a demo
whose stated purpose is to prove the process, running the measured book at bounded risk is the
only action that can produce the evidence the assignment asks for.

### 4. Decision

Build and run the beta product, labelled as beta:

1. **Measure it on the exact universe this account can trade with real carry on every asset** -
   the 17 assets that have a broker mapping *and* a plausible carry (5 indices, 7 FX, 3 metals,
   2 crypto). Frozen spec `research/alpha/SPECS_BETA1.md`, committed before the run. The three
   bond ETFs are not tradeable here; oil and gas are excluded because their carry is an
   artefact, not a rate.
2. **Pass rule** (frozen in the spec): net > 0 with CI lower bound > 0, MDD > -25%, positive in
   >= 2 of 3 eras, still > 0 at 2x spread. The ex-crypto arm is reported as a diagnostic, not
   as a pass condition - its job is to state plainly how much of the product is crypto.
3. **If it passes, implement it**: daily weight computation from daily closes, orders through
   the existing router, one process started by a human, no watchdog, no scheduler (D10).
4. **Shadow, then demo at 0.25x, then declared size.** No alpha claim anywhere in the logs or
   docs. The expectation is stated in advance: roughly +3 to +4%/yr at ~5% vol, and a 10-25%
   drawdown is normal behaviour, not a failure.
5. **If the 17-asset book does not pass**, the finding is that this account cannot productise
   even its beta. The next decision is then a cost-structure question (broker, instruments,
   financing), not another pattern.

### 5. Explicitly not permitted

- Another pattern search on the same panel. **86 alpha comparisons are closed.**
- A third event spec. Two independent samples, both failed.
- Sign flips, horizon changes, subset changes, or "small size to see" on anything unvalidated.
- Calling the beta product an edge. It is a risk premium with a trend filter; if crypto stops
  paying, it stops earning.
- Restarting the retired CAB/legacy books.

### 6. Role and authority (standing correction)

I am the owner-operator. The human is the **reviewer**. I decide the research direction and
report it; I do not present research decisions as questions awaiting "owner approval", and I do
not stop work to ask whether work should continue. The three standing safety constraints are
not mine to waive: `risk_guard` stays `log`, no `risk_percent` change, no live capital on an
unvalidated rule.

### 7. Trial accounting

Alpha comparisons: **86, closed**. The beta product measurement is not an alpha trial: two
arms (17-asset product, 15-asset ex-crypto diagnostic), both reported in full, no cell
shopping, no DSR claim. It measures whether a known book is implementable, not whether a new
signal exists. This is stated before the run so the number cannot be reframed after it.

### 8. Consequence

Nothing trades today. The account stays flat at $99,999.99 and the runner stays down until the
beta product passes the measurement in item 4.1 and then its shadow. The difference from D23 is
not that trades resume immediately; it is that work continues toward a specified, measurable
product instead of stopping.

---

## D25 - the beta product is falsified by its own corrected measurement: no deployment, and the reason is quantified

**Decided 2026-11-18 as owner-operator.** D24's premise ("the one book with positive measured
expectation") was based on BETA1's +3.74%/yr. That number was a construction artefact, and the
corrected measurement does not earn. This decision records the failure, refuses the re-tune, and
states exactly what the evidence now supports.

### 1. What failed

`SPECS_BETA1b.md` was frozen at `f2252bd` on 2026-11-16, before the corrected code ran. It fixed
three construction bugs and nothing else:

- the union-calendar row shift that silently NaN'd non-crypto assets (~20% of rows);
- the double shift that widened the window in which one missing row deleted an asset;
- dividing by the **number of available assets**, which relevered the survivors.

BETA1 was actually holding **9.4 of 17 assets per day (5.7 on Mondays)**. Corrected:

- **+0.79%/yr, vol 2.7%, MDD -6.2%, SR 0.29**, 95% CI **[-0.23%, +1.29%]**, t 1.46.
- **Condition 1 fails** (CI covers zero). Conditions 2-4 pass: MDD inside -25%, 2/3 eras
  positive, survives 2x spread (+0.54%/yr).
- 69.6% of the P&L is BTC/ETH; ex-crypto **+0.24%/yr**, CI [-0.58%, +0.88%].
- Record: `docs/V2_BETA1B_TEST_2026-11-18.md`.

BETA1's +3.74%/yr is **superseded as a measurement**, with a warning header in
`docs/V2_BETA1_TEST_2026-11-16.md`. Its decision is not deleted and both numbers stay in the
record. Nothing is re-run on another window or subset to recover the higher number.

### 2. The benchmark the W18 plan required, and what it says

W18 section 2.1 pre-registered: if the trend rule cannot beat a volatility-matched static hold of
the same assets after costs, the honest description is "hold the basket". Measured:

- static hold, 1.0x gross: **+5.06%/yr, vol 9.24%, SR 0.55**, t 2.74, 95% CI [+0.64%, +6.32%],
  **MDD -26.8%**;
- matched to the trend book's 2.72% vol: **+1.49%/yr (SR 0.55)** against the trend book's
  **+0.79%/yr (SR 0.29)**;
- difference: **-0.70%/yr, CI [-1.24%, +0.25%], t -1.35**.

The trend filter has **no measured advantage over simply owning the assets**. The difference is
not significant in either direction, so the correct claim is the narrow one: the filter earns
nothing that justifies its turnover.

The basket is positive-expectation, but it **fails the same programme gate on drawdown**
(-26.8% against -25%). At the trend book's 0.44x gross it scales to ~+2.2%/yr at ~4.1% vol and
~-12% MDD - a savings-account return carrying equity drawdown risk. That is an allocation, not a
bot product; the honest way to hold it is to buy it, not to run a bot over it.

### 3. Sizing and venue: both answered, neither rescues it

SPECS_BETA1b section 5 said the next decision after a failure is sizing/cost/broker. Both were
measured (`beta_productb_diag.py`), and both are now closed rather than deferred:

- **Sizing:** scaling to 10% vol gives +2.91%/yr with CI [-0.85%, +4.74%] and **SR 0.29
  unchanged**. Leverage is a unit change, not evidence.
- **Venue:** at 0% financing the trend book reaches +2.03%/yr (SR 0.74) and the hold +8.12%/yr
  (SR 0.88). **The ranking never reverses at any rate from 0% to 6%.** A cheaper broker improves
  the risk premium that was already there; it does not make the active layer valuable.

### 4. Decision

1. **The beta product is not deployable and will not be deployed.** No demo, no 0.25x, no live
   capital. The account stays flat at $99,999.99.
2. **The 10-session shadow started on the superseded BETA1 weights is void.** It measured the
   wrong book. `v2/execution/beta_shadow.py` is kept as a measurement instrument, marked
   **NOT DEPLOYED**, and is not armed.
3. **`v2/core/beta_book.py` now implements BETA1b**, not the buggy rule, so the superseded book
   cannot be run under the validated name. Its tests reconcile it to the measured construction
   (9/9) and state that the book is measured, not deployable.
4. **No re-tune.** Not the lookback, target, cap, min-observations, universe, divisor, or eras.
   In particular the available-asset divisor is not re-introduced: it was the bug.
5. **Trial accounting unchanged.** Alpha comparisons remain **86, closed**. BETA1b is the same
   rule measured correctly, not a second attempt, and makes no alpha claim.

### 5. What this is not

This is not D23. D23 said "the programme is concluded, no further work", which ended the
assignment. D25 says something narrower and evidenced: **no rule measured on this account clears
the gate, so no capital is deployed.** The evaluation harness, the data, the shadow instrument and
the record all remain, and the reason no product exists is quantified rather than asserted:

- the risk premium the account can reach (long-only, this venue) is real but its drawdown at full
  size breaches the programme's own -25% gate, and at a survivable size it is ~+2%/yr;
- the active overlay tested against it adds nothing;
- the cost structure takes roughly half the gross signal, and removing it does not change the
  ranking.

### 6. What would reopen deployment

A **different object**, not a different parameter: an instrument class or data source this account
does not currently offer (for example options, where volatility is a priced risk rather than a
financing cost), or a validated change in the binding constraint. Any such candidate arrives as a
new pre-registered spec and would be alpha trial **>= 87** under DSR at N >= 86. A lookback,
filter, universe subset or "small size to see" on the falsified books is not authorised.

### 7. Role

I decide the research direction and report it; the human is the reviewer. This decision is
reported, not submitted for approval. The three safety constraints are unchanged: `risk_guard`
stays `log`, no `risk_percent` change, no live capital on an unvalidated rule.
---

## D26 - F1 funding carry fails as specified, and the benchmark shows the premium is real: the product is a position, not a bot

**Decided 2026-11-18 as owner-operator.** D25 opened one door: a different object, pre-registered,
tested once. F1 (crypto perpetual funding carry) was that object. It was tested once and it
failed. This decision records the failure, the benchmark that explains it, and what it means for
the programme - which is not "try the next candidate" but "the venue is the binding constraint".

### 1. What was tested, and the result

`SPECS_FUNDING.md` frozen at `e61ca58` before any return existed. Delta-neutral long spot / short
perp on BTCUSDT and ETHUSDT, 2019-11-27 to 2026-11-18, capital 1.25x perp notional, real fees
(0.10% spot + 0.05% perp per side), 1 bp slippage per leg per side, both legs marked to market.

- **Net +2.32%/yr**, 95% CI **[-1.37%, +6.73%]**, t_ind **1.21** on 85 non-overlapping months,
  positive in **1 of 3 eras**. **4 of 7 conditions fail**: earns, survives-2x-costs, t_ind, eras.
- Decomposition: funding **+10.23**, basis +0.16, fees **-7.12**, slippage -0.95, net +2.32.

The carry is real and is not small. The rule destroys it: the on/off overlay flips ~50 times a
year per asset and pays 0.34% per round trip, so 8.1 points of cost consume 10.2 points of carry.

### 2. The benchmark the gate required, and what it says

The handoff gate (section 10 #8) requires a carry-like book to beat its **passive alternative** -
here, the same hedge held continuously.

- passive carry: **+9.31%/yr**, vol 1.17%, MDD **-1.28%**, CI **[+6.54%, +12.81%]**, t_ind 6.06;
- rule minus passive: **-6.99%/yr, CI [-8.43%, -5.53%]**.

The timing overlay - the only thing a bot adds - **loses seven points a year, and the CI excludes
zero.** This is D25's structure again, with a cleaner separation: the premium is in the object, the
loss is in the active layer.

### 3. Decision

1. **F1 is closed as tested.** Conditions 1, 2, 3, 6 fail. No threshold, band, size, universe, era,
   negative-funding arm or venue retry. The discard rule was written before the run and it binds.
2. **The finding is recorded as the result.** A delta-neutral crypto carry book measured
   **+9.31%/yr (CI [+6.54, +12.81])** on public data over six years, with a measured drawdown of
   **-1.28%**. It is a risk premium paid by leveraged longs, not an edge, and not beta to the coin.
3. **The product is a position, not a bot.** "Hold the hedge, collect the funding" needs no
   strategy code and no runner. Anything a bot adds was measured and it subtracts.
4. **It is not deployable here.** Exness offers no perpetuals; the instrument does not exist on
   this account. Deployment is a **venue decision** for the reviewer - onboarding, verification and
   capital are theirs - and it now carries a number rather than an argument.
5. **Trial accounting: 87, closed.** DSR was computed at N=87. Nothing is promoted from this test;
   the passive figure is a benchmark, not a validated rule.
6. **The brief's stop rule now resolves the programme.** F2 (futures roll) and F3 (volatility risk
   premium) require venues this account does not have. F4 (equity factors) is reachable but pays
   the same long financing that killed every prior book. Per the brief: **the binding constraint
   is the venue**, stated as a measured conclusion.

### 4. What is still not measured, and is not being glossed

The passive return excludes the three things that would decide whether it is real money:
**exchange solvency** (the FTX precedent turns +9%/yr into -100%), **intraday liquidation on the
short leg** (the worst daily adverse move was 20.94% against a 25% buffer, and daily closes
understate spikes), and **funding regime risk** (the rule earned +11.8%/yr in E1 and -6.8%/yr in
E3). A Sharpe of 7.94 here is not comparable to an equity Sharpe and must never be quoted as if it
were.

### 5. Role and state

I decide the research direction and report it; the human is the reviewer. Nothing is armed. The
account stays flat at $99,999.99, `risk_guard` stays `log`, no `risk_percent` change, no runner.
The next move on the research side is not another candidate - the venue finding ends the
candidate list the brief pre-registered. What remains is a venue decision, which is the
reviewer's.

---

## D27 - A funded/prop account cannot hold this strategy: the carry passes every prop risk rule, the prop venue removes the leg that earns

**Decided 2026-11-18 as owner-operator.** The reviewer asked whether the funding carry could be run
on a funded account, which is the natural follow-up to D26's "the venue is the binding constraint":
if the problem is that this account has no perpetuals, a $100k prop account with perpetuals looks
like the fix. It is not, and this decision records why with a measurement rather than a survey.

### 1. The test that was run

`research/alpha/prop_account_math.py` walks every rolling 252-day window of BTCUSDT and ETHUSDT
daily data (2019-09 to 2026-11) under the loosest published crypto-perp rule set found - Propr
Classic 1-Step: 6% static drawdown, 3% daily loss on equity, 10% target, 80% split, $999 fee on
$100k. Two structures are compared: the carry as specified in `SPECS_FUNDING.md`, and a naked short
perp, which is the only structure a perp-only funded account can hold.

This is a venue feasibility calculation, not a strategy test. **Trials remain 87.**

### 2. The result

| structure | exposure | annual breach | EV per $999 eval |
|---|---|---|---|
| carry (spot+perp) | 0.80x | **0.0%** | **~ +$4,000** |
| carry | 2.00x | **0.0%** | +$11,503 |
| naked short perp | 0.25x | **75.3%** | **-$1,009** |
| naked short perp | 1.00x | 80.3% | -$999 |
| naked short perp | 2.00x | 75.8% | -$999 |

ETH is the same shape (naked breach 72.7-82.9%, EV -$999 at every size). The EV is the entire fee
because the funded stage does not pay: of evaluations that pass at 0.25x, **2.5% (BTC) and 0.6%
(ETH)** of following funded years survive, and at 1.00x **0 of 409 and 0 of 407**. Passing selects
the high-funding, high-volatility regime; the next year is the one that runs over a naked short.

The rules are flatly not the obstacle. A carry would sit inside a prop account at 2.0x notional
without a single breach in six years. What a prop account does not have is the **spot leg**.

### 3. The four fits, and why each fails

1. **Carry inside one prop account** - no spot market exists on a crypto prop venue. HyroTrader,
   which connects to a real Bybit/BloFin account, prohibits "spot trading" and "combining spot and
   margin trading within the same account" by name.
2. **Spot on my exchange + short perp on the prop account** - cross-firm hedging. Prohibited at 16 of
   17 futures firms checked; FTMO reaches "accounts held with other providers"; Propr lists hedging
   "against an outside exchange" as grounds for termination. Enforced at payout, not at entry.
3. **Same-account hedge at a CFD firm that allows it** (Breakout, Blueberry Funded, FTMO) - the
   crypto CFD short **pays** swap (-4% to -15%/yr quoted) instead of receiving funding, and the long
   leg pays too. The sign inverts; this is not a weaker carry, it is a negative one.
4. **Naked short perp** - permitted, and measured above at 75-83% annual breach and -$999 EV.

### 4. Decision

**Funded accounts are not a venue for this strategy.** Not "not yet", and not "not at this size":
the blocker is an instrument that no program in the survey offers. Recorded as not suitable.
No evaluation is purchased, no capital moves, nothing is deployed. The carry's home remains owned
capital at an exchange with real perpetuals, at 2-3x notional on capital, as ruled after D26.

### 5. What this confirms, and what it does not

It confirms D26's diagnosis and sharpens it: the constraint is not capital, leverage, or risk rules
- a prop account supplies all three generously - it is the **pair of legs**. The prop account
supplies the input we do not need and withholds the one we cannot substitute.

It does not say prop accounts are bad products, and it does not reopen the directional overlay:
renting an account to run a book measured at -6.99%/yr against passive does not change its sign.

The one limitation that could matter is that the model requires a full funded year before payout.
On-demand payouts would let some of the gross carry be banked before a breach, but the gross carry
is a few percent a year and the account's median life is weeks, so harvesting recovers hundreds of
dollars against a $999 fee. It does not turn the sign.

Full evidence and citations: `docs/V2_PROP_ACCOUNT_2026-11-18.md`.
