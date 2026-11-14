# V2 — W18 plan (2026-11-16 → 2026-11-20)

**Written:** 2026-11-14 (Sat). **Scope:** V2 only. CAB standalone and `cab_multi_pair/`
untouched. **Market:** reopens **Sun 2026-11-15 ~22:00 UTC**.

Companions: `docs/V2_ALPHA_PROGRAM_2026-11-14.md` (program and first results),
`docs/V2_OWNER_DECISION_2026-11-14.md` (D11–D16).

---

## 1. State going in

- CAB H4-inversion entry **retired** (`switches.cab_enabled = false`), runner **down**.
- Two families falsified with real data this week: H4 patterns (net −0.016R) and
  cross-asset trend as *alpha* (ex-crypto SR 0.25, CI spans zero; 67% of P&L is crypto;
  short leg −0.23).
- New infrastructure now exists: 25-year 22-asset daily panel, 4h crypto panel, and a judge
  (deflated Sharpe + PBO) that can say no.

**W18 is not a trading week. No live capital moves.**

## 2. Objective

Move from "find an entry" to "build an allocator", starting with the one premium that is
**missing from every test so far and is a first-order P&L term on CFDs: carry.**

Concretely, by Friday:

1. A carry dataset for the full broker universe (swap_long/swap_short per symbol), or, if
   the terminal start is not approved, a documented fallback using public yield differentials
   with its limitations stated.
2. A carry-sorted book tested alone and combined with slow trend, through the same judge.
3. A written pass/fail with the numbers, not a narrative.
4. Shadow-mode scaffolding designed (not enabled) for whatever passes.

## 3. Schedule

### Sun 15 Nov
- Resolve the ETHUSDm position (ticket 2768887375, long ~1950.76, SL 1829.44): close at the
  open or leave the broker SL. Nothing else manages it.
- Owner decisions needed (§7 of the alpha program): demo balance, symbol universe, one
  read-only terminal start. **No terminal start without an explicit yes.**
- Do not start the runner.

### Mon 16 Nov — freeze the carry spec
Write `research/alpha/CARRY_SPEC.md` before touching data:

- carry measure: annualised swap in % of notional per side, per symbol, at 1 lot;
- ranking rule: long top-k positive carry, short bottom-k negative carry, k fixed in advance;
- rebalance: monthly (cost tolerance is the whole point), vol-targeted to 10%;
- cost model: spread at 1× and 3×, plus a slippage assumption stated explicitly;
- test windows: 2016–2020 fit, 2021–2026 holdout, and a 3-era stability read;
- **the discard condition**: what result would close the idea.

If the terminal start is refused, freeze instead: trend + crypto CSMOM combination
(Phase 2), which needs no broker data.

### Tue 17 Nov — build
- `research/alpha/carry.py` (data pull + book construction) *or* `combo.py`.
- Wire both into `stats.summarise` + `pbo_cscv`; no bespoke reporting.
- Unit-test the ranking and vol-target code against a synthetic panel (a rule that cannot
  be tested on known-answer data is not ready).

### Wed 18 Nov — run, and record
Output verbatim into `docs/V2_W18_TEST_2026-11-18.md`: SR, CI, DSR, PBO, MDD, turnover,
per-era split, cost sensitivity. **Pass or fail, no third option.**

### Thu 19 Nov — shadow design (only if something passed)
- Signal emitter that writes `WOULD_ENTER` rows; **no `order_send` in the module**, enforced
  by a grep-based test, same shape as the gateway-port tests.
- Behind a new `switches.*` flag defaulting to `false`.

If nothing passed: document the closed idea and move to P2/P3 on Friday's sheet.

### Fri 20 Nov — week read
- Reconcile any manual ETH action against `v2/ReportHistory-474228887.html`.
- One page: what passed, what died, what (if anything) trades Monday, and the next phase.
- Update `docs/OWNER_CONTEXT.md` decision log (D17).

## 4. Deliverables

| artefact | exists after W18 |
|---|---|
| judge (DSR + PBO + bootstrap) | yes, reusable |
| 25-year 22-asset panel | yes, cached |
| carry book, tested | yes or a written reason it cannot be |
| trend/carry/combined comparison | yes, one table |
| shadow emitter | only if a rule passed |
| live capital deployed | **no** |

## 5. Gate (unchanged)

SR > 0 net of 2× costs, block-bootstrap CI excluding zero, **DSR > 0.9 with the true trial
count**, **PBO < 0.5**, positive in at least 2 of 3 eras, MDD inside the drawdown budget,
and a frozen spec written before the test. Then four weeks of shadow before demo live.

## 6. Not doing this week

- No live trading, no relaunch, no "small size to see".
- No H4 or intraday entries — that family is closed with evidence.
- No exit tuning, no ADX, no early flatten.
- No new symbols on the account without the owner's universe approval.
- No `risk_percent` change; `risk_guard` stays `log`.
- No watchdog or background service (D10).

## 7. Risks

1. **Carry data may be unavailable offline.** Then W18 delivers the trend/CSMOM combination
   instead, which is already fully measurable — the week still produces a result.
2. **Swap on demo may not match live.** Exness demo swaps are indicative; a carry backtest
   built on them is a statement about *this broker's demo*, not about FX carry in general.
   Say so in the write-up rather than hiding it.
3. **The temptation to tune.** Every phase has a pre-written discard condition for exactly
   this reason. A failed rule is a successful week.
4. **Config is outside git.** Any config edit must be mirrored into the decision doc.
