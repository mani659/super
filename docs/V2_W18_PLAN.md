# V2 — W18 plan (2026-11-16 → 2026-11-20)

**Written:** 2026-11-14 (Sat). **Scope:** V2 only (`v2_unified_runner.py`, `v2/`,
account 474228887, `config/v2_config.json`). CAB standalone and `cab_multi_pair/` untouched.
**Market:** closed. Reopens **Sun 2026-11-15 ~22:00 UTC**.

Companions: `docs/V2_OWNER_DECISION_2026-11-14.md` (D11–D16),
`docs/V2_ENTRY_RESEARCH_2026-11-14.md` (why nothing is live).

---

## 1. Where the bot stands

The CAB H4-inversion entry is **retired** (`switches.cab_enabled = false`). The runner is
**down**. The book is down because the entry has no measurable edge, not because of a bug:

- entry: +0.011R gross, **−0.016R** net per trade, 95% CI [−0.024, −0.005], n = 7,495;
- the 2-bar exit fix is a real bug fix and expectancy-neutral (−0.004R paired, t = −0.50);
- 80 comparisons across momentum / reversal / breakout / session / volatility / cross-section
  found **no** entry with a stable positive expectancy in 2026.

**W18 is therefore a build week, not a trading week. No live capital moves this week.**

## 2. The one thing W18 has to produce

A **frozen, pre-registered rule** that either passes the gate in §5 on data nobody has
looked at, or is discarded — plus the machinery to judge it. Not a parameter search. Not
a green week. A decision that survives honest testing.

The candidate to freeze first comes from the only surviving clue in the research:
**EURUSDm H4 momentum gated on high volatility** (+0.491R IS / +1.252R OOS, drop-5% positive
both halves, but `t_ind` = 1.0 and ~12 independent windows — a lead, not a result).

W18 freezes it as a spec *before* testing, then tests it on the slice that was not used to
formulate it.

## 3. Schedule

### Sun 15 Nov (market open)
1. **Resolve the ETHUSDm position** (ticket 2768887375, long ~1950.76, SL 1829.44). Owner
   chooses: close at the open, or let the broker SL stand. Nothing else manages it.
2. Do **not** start the runner. `switches.cab_enabled = false` makes a start harmless but
   pointless; the point of staying down is that no unvalidated rule touches the account.

### Mon 16 Nov — freeze the spec
Write `docs/V2_RULE_SPEC_2026-11-16.md` with, before any test:

- exact signal (EMA lengths, volatility measure, percentile window, gate threshold),
- exact entry/exit mechanics (fill, stop multiple, hold cap, one position per symbol),
- exact symbol set and cost assumption (guard `cost_pct_of_stop` median per symbol),
- the acceptance gate (§5) copied verbatim,
- the test window, chosen in advance and disjoint from the formulation window,
- what result would make us **discard** the rule (not just what would make us keep it).

Register **at most two** candidate rules. A third is how the last 25-config grid happened.

### Tue 17 Nov — build the validator
`research/v2_replay_2026_11_14/walkforward.py`:

- rolling fit (6 months) → test (next 1–2 months), stepped monthly across 2026;
- reports mean net R, **`t_ind` on non-overlapping windows**, weekly-block bootstrap CI,
  drop-best-5% mean, per-symbol and per-regime breakdown, and the trade count;
- refuses to print a "pass" unless every gate in §5 clears;
- reads only the cached bars; no terminal, no broker, no account.

### Wed 18 Nov — run the frozen rules
Run both candidates through the validator. Record the output verbatim in
`docs/V2_W18_TEST_2026-11-18.md`, pass or fail. **A fail is a finished result** — it is
written down and the rule is closed, not re-tuned.

### Thu 19 Nov — shadow wiring (only if a rule passed)
If, and only if, a candidate cleared the gate on Wednesday:

- add it as a **log-only** shadow (`signal` + `WOULD_ENTER` rows, no orders), behind a new
  `switches.*` flag defaulting to `false`;
- unit-test that the shadow path cannot call `order_send` (same shape as the existing
  gateway-port tests);
- no config change to `risk_percent`, no guard enforcement.

If nothing passed: skip to Friday. The deliverable then is the write-up and the closed
rules, which is a legitimate week's work.

### Fri 20 Nov — week close
- Reconcile `v2/ReportHistory-474228887.html` for any manual action taken on the ETH
  position; state the balance delta.
- Update `docs/OWNER_CONTEXT.md` decision log with D16/D17.
- Friday read answers one question: **does anything trade Monday, yes or no, and on what
  evidence.** If the answer is no, say no.

## 4. What this buys even if nothing passes

| item | status after W18 |
|---|---|
| Honest P&L attribution | ledger now covers broker closes; guard now measures size |
| Cost-aware book | 6 high-friction / min-lot symbols out; 4 remain, each ≤ 1.7% of R in spread |
| A repeatable judge | walk-forward validator with an anti-overfit gate, reusable for any idea |
| Exit-tuning dead end | closed with evidence (paired A/B, tail tests) |
| Regime question | stated as a testable hypothesis instead of a hunch |

## 5. Acceptance gate (unchanged, now enforced by code)

A rule may go live only if **all** of these hold:

1. `t_ind` on **non-overlapping** windows > 2, and weekly-block bootstrap CI excludes zero;
2. mean net R > 0 after friction, in **both** the last two walk-forward test folds;
3. still positive after dropping the best 5% of trades;
4. ≥ 100 independent observations;
5. one frozen parameter set — no neighbourhood search after the fact;
6. a shadow-forward week with the live feed, logged, no orders.

## 6. Not doing this week

- No live trading, no relaunch, no "small size just to see".
- No exit changes. Exits are closed as a research direction.
- No new symbols. `EURGBPm`/`AUDNZDm` stay out; the six dropped stay out.
- No `risk_percent` change; `risk_guard` stays `log`; enforcement still not approved.
- No watchdog/scheduler/background service (D10). Nothing auto-restarts the runner.
- No ADX filter (closed as non-monotone), no early flatten (closed by counterfactual).

## 7. Risks carried in

1. **The EURUSDm lead is probably noise.** It cleared the tail test but not the independence
   test. Expect it to fail; the week is designed to survive that.
2. **One split is not validation.** The Sep–Nov window has already been seen in the
   research pass. The validator's rolling folds are the defence, and if the rule only works
   in Sep–Nov, that is the answer.
3. **The account is idle.** No exposure also means no learning from live fills; that is
   accepted for one week and is cheap compared with −$144 per fortnight.
4. **Config is outside git.** Any config edit must be mirrored into the decision doc, or it
   is lost. Backups: `.bak-2026-11-14-precabdrop`, `.bak-2026-11-14-pretire`.
