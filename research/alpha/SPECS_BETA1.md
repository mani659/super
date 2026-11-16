# Spec BETA1 — is the measured beta book implementable as a product on THIS account?

**Frozen:** 2026-11-16, **before** any return on the restricted universe below has been
computed. Decision: D24. Supersedes nothing in the alpha record: this is **not an alpha test**
and makes no DSR claim.

**Why this exists.** The alpha programme is closed at 86 comparisons. The W18 book is still the
only measured positive-expectation return stream on this account: **+3.69%/yr net, 4.6% vol,
MDD −11.7%, SR 0.80**, over 25 years, with real broker swap on every long. But that number is
not yet an *implemented-product* number, for two reasons stated in the W18 record:

1. **5 of its 22 assets carried no financing.** Three bond ETFs (TLT, IEF, HYG) have no Exness
   symbol, so `financing.daily_drag` charged them zero — an optimism, not a measurement. Oil
   (CL=F) and gas (NG=F) were dropped as unit artefacts, so they too were free.
2. **Its P&L is 67.3% crypto**, and crypto longs pay **−9.1%/yr** financing on this account.
   The product's label has to say so.

Neither issue was allowed to stop the work. This spec re-measures the *same* rule on only the
instruments this account can actually trade, with real financing on **every** position, and
reports the crypto concentration rather than hiding it.

---

## 1. Universe (17 assets — the tradeable, honestly-costable set)

Requirement: the asset must (a) have an Exness symbol in `financing.MAP`, **and** (b) have a
carry that survives `MAX_ABS_ANNUAL = 0.30` (i.e. is a rate, not a unit artefact).

| class | panel symbols (broker symbol) |
|---|---|
| index (5) | `^GSPC` (US500m), `^NDX` (USTECm), `^GDAXI` (DE30m), `^FTSE` (UK100m), `^N225` (JP225m) |
| fx (7) | `EURUSD=X` (EURUSDm), `GBPUSD=X` (GBPUSDm), `USDJPY=X` (USDJPYm), `AUDUSD=X` (AUDUSDm), `USDCAD=X` (USDCADm), `USDCHF=X` (USDCHFm), `DX-Y.NYB` (DXYm) |
| metal (3) | `GC=F` (XAUUSDm), `SI=F` (XAGUSDm), `HG=F` (XCUUSDm) |
| crypto (2) | `BTC-USD` (BTCUSDm), `ETH-USD` (ETHUSDm) |

**Excluded, with reasons (not silently dropped):**

- `TLT`, `IEF`, `HYG` — no broker symbol. Charging them zero financing flatters the book, and
  inventing a proxy would be a different book.
- `CL=F`, `NG=F` — carry under this broker's point convention is −72%/yr (oil short) and
  −206%/yr (gas long): a unit artefact, not a financing rate. They cannot be costed honestly,
  so they are not in the product.

## 2. Rule (identical to the W18 arm S — no re-parameterisation)

- Signal: `sig = sign(close[t-1] / close[t-1-60] - 1)`, clipped at 0 → **long-only**.
- Size: `size = min(0.10 / vol60, 2.0)`, where `vol60` is trailing 60-day realised vol,
  annualised by `sqrt(252)`.
- Weight: `w[t] = sig * size`, **shifted one day** (decision at close t-1, position for day t).
- Portfolio return each day = equal-weighted mean across the 17 assets of `w_i * r_i` (each
  asset is a 1/17 sub-book, exactly as in `beta_test.py`).
- Costs: `data.COST_BPS[class]` per side on `|Δw|` (index 2, fx 1.5, metal 4, crypto 10 bp).
- Financing: real `carry_map()` for both sides on **every** asset; `net = gross − cost − drag`.

**Fixed parameters: lookback 60, target 0.10, cap 2.0, vol window 60, long-only.** No grid.
No alternative lookback or target is computed, because that would be the search this spec
exists to avoid.

## 3. Arms (two, both reported in full — neither can be dropped)

- **P** — product: the 17 assets above.
- **P-ex** — diagnostic: the same rule with crypto removed (15 assets). Its purpose is to
  **state how much of the product is crypto**, not to be a fallback product.

## 4. Endpoints (condition 1–4 decide; 5 labels; 6 is reported only)

1. **P earns**: annualised mean net return > 0 **and** the 95% block-bootstrap CI on the
   annualised mean excludes zero (block 21, 4000 draws, seed 7).
2. **P drawdown is survivable**: MDD > −25%.
3. **P is not one era**: net > 0 in ≥ 2 of 3 eras — E1 2001-11-13→2008-12-31,
   E2 2009-01-01→2016-12-31, E3 2017-01-01→2026-11-14. (Frozen before the run.)
4. **P survives 2× spread**: net > 0 with all spread assumptions doubled.
5. **Label rule**: if crypto contributes > 50% of P's net P&L, the product is named
   **crypto-beta** in every document and log line, and the crypto share of gross exposure is
   printed every rebalance. This is not a pass/fail; it is a disclosure requirement.
6. **P-ex is reported** (net, CI, MDD, eras) with no threshold attached.

## 5. Fail rule

If **any** of conditions 1–4 fails, the beta product is **not implementable on this account**.
The next decision is then a **cost-structure question** — a different broker, instruments or
financing — not another pattern, filter, lookback, target, or universe tweak. Re-running this
spec on a different subset to rescue it is forbidden.

## 6. If it passes — the operational path (declared now, not later)

1. **Implementation**: a beta-book module in the runner computes weights from daily closes once
   per day, and sends orders through the existing router. One process, started by a human, no
   watchdog, no scheduler (D10).
2. **Shadow, 10 trading days**: log intended orders only. Measure realised reference-price
   slippage against the assumed spread. **Abort** if median slippage > 2× the assumed spread —
   the book would then be mispriced, and that is a finding, not a reason to ignore it.
3. **Demo at 0.25× declared size, 20 trading days**: same orders, quarter risk.
4. **Declared size** after 3 and 4 pass. Expected behaviour, stated in advance:
   **+3 to +4%/yr at ~5% vol, drawdowns of 10–25% are normal**. A −12% drawdown is the book
   working, not a failure; a drawdown beyond −25% is the spec's stop condition and triggers a
   review, not a re-tune.
5. **No alpha claim, ever.** Log lines say `BETA BOOK`. Docs say beta. If crypto stops paying,
   the product stops earning; that is disclosed in condition 5, not discovered later.

## 7. Trial accounting

**Not an alpha trial.** Alpha comparisons remain **86, closed**; no DSR claim is made here and
none may be inferred. Two arms (P, P-ex) are computed and both reported. The only choice this
spec permits is the label in condition 5, and that choice is mechanical.

## 8. Forbidden

- Changing lookback, target, cap, vol window, universe or era split after seeing the result.
- Adding shorts, or a volatility regime filter, or a drawdown brake — each would be a new book
  with a new spec and a new trial count.
- Dropping crypto to make the numbers "cleaner". P-ex exists to *report* the concentration.
- Any order-emitting code before the shadow in §6.
