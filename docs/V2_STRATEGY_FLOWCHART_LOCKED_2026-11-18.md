# V2 — final locked strategy flowchart

**Frozen 2026-11-18.** This is the terminal state of the research programme, not a plan in progress.
It supersedes every earlier "next step" in `docs/DEEPSEEK_OWNERSHIP.md`. Any change to a box below
requires a **new dated decision** (D28+), not an edit to this page.

**The strategy, in one sentence:** hold a delta-neutral crypto position — long spot, short perp —
on owned capital at an exchange that has both legs, and do nothing else.

**The bot is not the strategy.** Every active layer measured in this programme subtracted value. The
only thing that earned was the position itself, held passively.

---

## 1. The flow

### 1.1 Mermaid (renders on GitHub)

```mermaid
flowchart TD
    A["CAPITAL + OBJECTIVE<br/>make money, not activity"] --> G{"DECISION GATE §10<br/>10 conditions — all must hold"}

    G -->|"any one fails"| X["CLOSED<br/>record the result, no re-tune:<br/>no band, seed, subset, era or venue retry"]
    G -->|"all 10 pass"| V{"VENUE<br/>spot AND perp on<br/>one underlier?"}

    V -->|"Exness MT5<br/>no perpetuals"| V1["NO — account stays flat<br/>this is the current state"]
    V -->|"Funded / prop<br/>no spot leg"| V2["NO — D27, measured<br/>carry breaches 0.0%,<br/>naked short −$999 / eval"]
    V -->|"Crypto exchange<br/>spot + perp"| D["DEMO — 30 DAYS<br/>Bybit unified, L=2"]

    D --> D6{"6 pre-registered<br/>reconciliation checks"}
    D6 -->|"any fails"| S1["STOP<br/>close the route"]
    D6 -->|"all 6 pass"| M["MICRO-LIVE<br/>$200–500, 2–4 weeks, L=2"]

    M -->|"funding dries up<br/>or drift > tolerance"| S2["STOP<br/>close the route"]
    M -->|"reconciles"| P["SCALE TO L=3<br/>owned capital"]

    P --> H["HOLD THE HEDGE<br/>rebalance EACH LEG to<br/>target notional — never net delta"]
    H --> K{"KILL TEST<br/>funding regime / ADL /<br/>solvency / liquidation"}
    K -->|"not triggered"| H
    K -->|"triggered"| Z["EXIT AND RECORD<br/>no re-entry without<br/>a new dated decision"]
```

### 1.2 Plain text (no renderer needed)

```
START
└─ GATE §10 (10 conditions, frozen, applies to every rule)
   ├─ any fail ──────────────────────────────► CLOSED (record, no re-tune)
   └─ all pass
      └─ VENUE CHECK: spot AND perp on one underlier?
         ├─ Exness MT5 ......... no perpetuals ──► FLAT  ← current state
         ├─ Funded / prop ...... no spot leg ─────► NO (D27, measured)
         └─ Crypto exchange .... yes
            └─ DEMO 30 DAYS (Bybit unified, L=2)
               ├─ any of 6 checks fail ─────────► STOP, close the route
               └─ all 6 pass
                  └─ MICRO-LIVE $200–500, 2–4 weeks, L=2
                     ├─ funding dries / drift ──► STOP, close the route
                     └─ reconciles
                        └─ SCALE TO L=3 (owned capital)
                           └─ HOLD THE HEDGE ◄──────────────┐
                              │ rebalance EACH LEG to        │
                              │ target notional              │
                              └─ KILL TEST ──────────────────┘
                                 funding regime / ADL /
                                 exchange solvency / liquidation
                                 └─ triggered ──► EXIT, no re-entry
```

### 1.3 What is already dead, and stays dead

```
TESTED AND CLOSED — 87 trials
├─ H4 inversion pattern
├─ broad cross-asset trend as alpha
├─ carry-by-harvesting (the on/off overlay)
├─ short-side pivot
├─ long-only trend (W18)
├─ event drift (P3)
├─ event reversal (P3B)
├─ beta book (BETA1b)
├─ funding carry AS A BOT (F1: −6.99%/yr vs passive)
└─ funded/prop account as a venue (D27)
   └─ survives only as: the PASSIVE POSITION
```

---

## 2. The gate, spelled out

A rule may advance only if **all ten** hold (`DEEPSEEK_OWNERSHIP.md` §10):

1. net R > 0 after **real financing and 2× spread**;
2. `t_ind` > 2 on non-overlapping windows, bootstrap CI excludes zero;
3. **DSR > 0.9** at the true trial count;
4. **PBO < 0.5**;
5. positive after dropping the best 5% of trades;
6. positive in **≥ 2 of 3 eras**;
7. a **frozen spec written before the test**, with a stated discard condition;
8. **if long-biased: alpha > 0 vs a volatility-matched static hold**;
9. **4 weeks of shadow**, no orders;
10. demo live at 0.25× for 40+ trades.

The carry does not run this gate, because **it is not a rule** — it is a position. The gate governs
rules. What it passed instead is the only test that matters for a position: a measured premium with a
CI that excludes zero and a drawdown the account can survive.

---

## 3. The one thing that survived

| Quantity | Value | Source |
|---|---|---|
| Passive carry, net | **+9.31%/yr** | D26, `SPECS_FUNDING` §5.8 |
| 95% CI | **[+6.54, +12.81]** | block bootstrap, 85 months |
| `t_ind` | 6.06 | non-overlapping |
| Max drawdown | **−1.28%** | daily marks, both legs |
| Realised vol | 1.17% | — |
| Funding received | +10.23%/yr | decomposition |
| Basis | +0.16%/yr | — |
| Fees + slippage | −1.08%/yr | 2 legs, both sides |
| Sizing | **C = 1.25 × N** per leg | measured |
| Positive-funding days | 86–88% | BTC / ETH |

**It is a risk premium, not an edge.** It is paid by leveraged longs. It is not beta to the coin.
It must never be called alpha, and a Sharpe of ~7.9 here is not comparable to an equity Sharpe.

### Sizing ladder (locked)

| L | Return on capital | Liquidation distance | Role |
|---|---|---|---|
| 2× | ~7.7%/yr | ~+50% | **first month** |
| 3× | ~8.7%/yr | ~+33% | **steady state** |
| 4× | ~9.3%/yr | ~+25% | measured, not recommended |
| 5× | ~9.7%/yr | ~+20% | refused — worst ETH day was 20.94% |

---

## 4. Locked invariants

These are the boxes that must not drift. A future agent that changes one without a new dated
decision has broken the programme, not improved it.

| Invariant | Locked value | Change requires |
|---|---|---|
| V2 account state | **474228887, flat, $99,999.99** | it has no venue; nothing to change |
| runner | **down** | a rule clearing §10 **and** 4 weeks shadow |
| `risk_guard` | **`log`** | owner approval |
| `risk_percent` | **unchanged** | owner approval |
| alpha trials | **87, closed** | a new pre-registered object |
| deployment on V2 | **none** | — |
| carry instrument | spot + perp, **one underlier, one capital pool** | — |
| carry leverage | **2× month one, 3× after** | measured reconciliation |
| rebalance rule | **each leg to target notional** | never net delta (trap 29) |
| active overlay | **none** | it measured −6.99%/yr |
| prop accounts | **not a venue** | D27 reopening condition only |
| scheduler / watchdog | **does not exist** | — |

---

## 5. The demo protocol, in the flow

30 days on Bybit demo (unified spot + perp), or Binance/OKX testnet. Six checks, all pre-registered,
all pass/fail before any real money:

| # | Check | Pass threshold |
|---|---|---|
| 1 | Funding credited vs published history | ≥ 95% of settlements within 1 USDT |
| 2 | Fees paid vs schedule | within 5% |
| 3 | Margin buffer | never below 50% of posted margin |
| 4 | Delta drift | rebalanced at < 5% |
| 5 | Basis | within ±1% of notional |
| 6 | Monthly funding | error < 10% |

Fail any one → **STOP and close the route.** Do not lower a threshold after seeing the failure.
Pass all six → micro-live $200–500 for 2–4 weeks at L=2, then scale to L=3.

---

## 6. Kill tests (the only exits that are allowed)

| Trigger | Why it ends the position |
|---|---|
| Funding regime turns | BTC earned 5.94 bp/day in 2019–21 and 1.80 in 2022+; ETH 8.60 → 1.62. The rule earned **−6.8%/yr in E3**. |
| ADL / liquidation on the short leg | worst daily adverse move: BTC 16.37%, ETH 20.94%, against a ~25–50% buffer. Daily closes understate spikes. |
| Exchange solvency | the FTX precedent turns +9%/yr into −100%. This is the largest unmeasured risk and it is not diversifiable by sizing. |
| Reconciliation breaks | if funding credited stops matching published rates, the premium you measured is not the premium you are being paid. |

No re-entry after a kill without a **new dated decision** and a **new measurement**. A kill is not an
invitation to re-parameterise.

---

## 7. Why the flow has no "the bot trades" box

Because that box was built, measured, and removed:

- F1's timing overlay: **−6.99%/yr** against simply holding the same hedge (CI [−8.43, −5.53]).
- BETA1b's trend filter: **+0.79%/yr** vs a static hold at **+1.49%/yr** matched to the same vol.
- Both losses are in the active layer, not the object. The object is the premium; the active layer is
  the cost.

The final strategy is therefore a **position with a checklist**, not a rule with a runner. If a future
request is "make the bot trade this", the answer is the two numbers above.

---

## 8. Decision provenance

| ID | Ruling | Commit |
|---|---|---|
| D25 | beta product falsified; nothing deployed | `8fec50d` |
| D26 | F1 carry fails as a bot; the passive position earns; **venue is the constraint** | `4e81a80` |
| D27 | funded/prop accounts cannot hold it — no spot leg; **not a venue** | `81691d9` |
| — | this flowchart, frozen | this commit |

Supporting records: `docs/V2_F1_FUNDING_TEST_2026-11-18.md`,
`docs/V2_PROP_ACCOUNT_2026-11-18.md`, `docs/V2_OWNER_DECISION_2026-11-14.md`,
`docs/DEEPSEEK_OWNERSHIP.md`.
