# NP-1 — Diversified Volatility-Targeted Trend Portfolio (New Probe Plan)

**Status:** DESIGN / PROPOSAL — awaiting owner authorization. Places **no orders**, reads **no live state**.
**Created:** Oct 17 2026 · **Allocates:** new magic block `710001–710010` (reserved) · **Touches:** nothing currently running.
**Author basis:** internal W13 probes + Monte-Carlo (research/w13_st_*), APEX A009 (direction FAILED), external evidence (AQR/Winton/CME, dev.to SuperTrend tick study, MQL5 overfitting, risk-of-ruin).

---

## 0. Hard constraints of this plan

1. **Freeze the current setup.** `config/config.json`, the ST/CAB/Ghost code, switches, open positions and
   every existing magic number (10×ST symbol magics, CAB `999555/999666`, Ghost `201/202/204`, shadow `0`)
   are **read-only** for this plan. Nothing in them is edited, restarted or redeployed.
2. **New magics only.** NP-1 trades (when it ever places orders) exclusively under the reserved block
   `710001–710010` (see §5). Collision-checked against the live map.
3. **Shadow first (ADR-003).** Phase 0 = measure-only, no orders. Live-demo orders are a *later*, owner-gated phase.
4. **One variable at a time.** This plan is a *new stack*, not a tweak to ST. It is not a flip, fade, grid or new parameter on any existing bot.

---

## 1. Why a new plan (evidence)

| Evidence | Source | Implication |
|---|---|---|
| ST entry has **no directional edge** (mean R −0.075; flip AND fade both fail MC null; p 0.08–0.87) | research/w13_st_mc, w13_st_probe3 | Stop hunting direction on a single fast indicator |
| **A009: directional translation FAILED** (already validated) | research/branches/REGISTRY.md | The programme already concluded direction is not predictable — do not contradict it |
| SuperTrend on XAUUSD M15: **PF 1.03**, costs took **96%** of profit; higher-TF "edge" was riding a bull market | dev.to tick study, Sep 2026 | Cost-first design; no fast flip systems |
| Trend-following persists **only as a diversified, slow portfolio** across many uncorrelated markets | AQR, Winton, CME, Baltas–Kosowski | Edge source = breadth + risk control, not a smarter entry |
| Retail bots lose **~77× more/user** than humans; #1 cause = overfitting | UC Berkeley/AnChain via Ventureburn | Mandatory costed OOS + MC gate |
| Without positive expectancy, **risk of ruin = 100%**; σ² drives ruin | futuresmag/GMU risk-of-ruin | Risk policy is non-negotiable and independent of the signal |

**Thesis of NP-1:** harvest the *trend risk premium* as a **portfolio**, sized by volatility, with a hard
risk budget — and treat the directional signal as a **weak prior, not a claimed edge**. Profit comes from
breadth, positive skew and risk control; validation is what decides if it is real.

---

## 2. Strategy spec (NP-1)

**Universe (10):** XAUUSDm, XAGUSDm, USOILm, BTCUSDm, ETHUSDm, EURUSDm, GBPUSDm, USDJPYm, EURGBPm, AUDNZDm.
Correlation clusters noted: Metals / Energy / Crypto / FX-majors / FX-crosses.

**Signal (slow, drift-based — no fast indicator flips):**
- Time-series momentum on **H4 or D1 close**: sign of return over lookbacks L ∈ {20, 60, 120} bars.
- Raw position score = mean of the three signs ∈ {−1, −⅓, 0, +⅓, +1}.
- **Rebalance weekly.** Target turnover ≤ 1 trade/instrument/week → costs negligible.

**Sizing (volatility-targeted, risk-parity):**
- Standalone vol target per instrument; portfolio annualized vol target **≈ 10%**.
- Weight ∝ 1/σᵢ (inverse realized vol, floor at symbol min-lot), renormalized to the vol target.
- Convert to lots; **round down to 0.01 min-lot**; if 0.01 lot already exceeds the per-trade risk budget,
  **skip the instrument** (this is the min-lot quantization guard, §8).

**Risk controls (hard, independent of signal):**
- Per-trade risk cap **0.25–0.5%** equity; per-symbol cap 1.0%.
- **Portfolio heat cap:** sum of open risk ≤ 3.0% equity.
- **Daily loss stop** −3% → flatten + no new entries; **weekly kill-switch** −8% → halt for the week.
- Max concurrent positions = 10; no single cluster > 40% of heat.
- **Cost gate (reuse risk_guard logic):** skip entry if stop distance < spread / 0.025, or if *expected swap over planned hold* exceeds the modelled edge.

> ⚠ **Swap/overnight funding is a first-class risk for any slow strategy on CFDs.** NP-1 must **measure real
> swap** for each symbol across a hold before Phase 1. If swap + spread ≥ modelled edge, the instrument is
> dropped (this is the single most likely killer of the slow-trend thesis — measure it, do not assume).

---

## 3. Isolation guarantee (the "do not touch" contract)

| Component | Action |
|---|---|
| `config/config.json` | **Not edited.** NP-1 reads its own `config/new_plan_np1.json` (to be created in Phase 0). |
| ST / CAB / Ghost modules | **Not imported, not modified.** NP-1 is a standalone module (`np1/`). |
| Existing magic numbers | Never written by NP-1. |
| Switches / positions | Untouched. NP-1 has its own enable flag in its own config. |
| Logs | NP-1 writes only `logs/np1_shadow.csv` (+ its own log). |

NP-1 can be **disabled by deleting its own config/flag** with zero effect on the running suite.

---

## 4. Probe protocol (ADR-003)

**Phase 0 — SHADOW (no orders), recommended 3–4 weeks:**
- Compute all signals/weights; log intended orders + **M1 counterfactual P&L** + modelled spread & swap to `logs/np1_shadow.csv`.
- Gate to advance: shadow net expectancy > 0 **and** weekly-block MC bootstrap **5th-pct LB > 0** **and** ≥ 200 logged trades (or ≥ 30/instrument).

**Phase 1 — DEMO LIVE (new magics), owner-gated, min-lot:**
- Real orders under `710001–710010` at minimum size. Gate: costed OOS positive + DD within budget for 4+ weeks.

**Phase 2 — scale:** only after Phase 1 passes the full validation gate below.

**Validation gate (must pass to advance — no exceptions):**
1. Costed (spread + swap + commission) on data never used in design.
2. Walk-forward / purged OOS; report **deflated** Sharpe (López de Prado / Harvey trial-count adjustment).
3. Monte-Carlo: weekly-block bootstrap **and** signal-shuffle null (reuse `research/w13_st_mc/mc_st.py` pattern).
4. ≥ 200 trades across ≥ 2 regimes; concentration check (ex-top-3 sign stable).

**Kill criteria (pre-registered, automatic):**
- Phase 0 or 1 net expectancy ≤ 0 after costs, or MC LB ≤ 0, or DD breaches the risk budget at any point.
- Swap measurement shows funding ≥ edge on the traded subset.

---

## 5. New magic-number registry (proposal)

Reserved block, **collision-checked** against the live map (ST `301890/401213/402213/403213/405213/406213/407213/408213/101234/201567`, CAB `999555/999666`, Ghost `201/202/204`, shadow `0`).

| Symbol | NP-1 magic (reserved, not yet used) |
|---|---|
| XAUUSDm | 710001 |
| XAGUSDm | 710002 |
| USOILm | 710003 |
| BTCUSDm | 710004 |
| ETHUSDm | 710005 |
| EURUSDm | 710006 |
| GBPUSDm | 710007 |
| USDJPYm | 710008 |
| EURGBPm | 710009 |
| AUDNZDm | 710010 |

- `710099` = reserved for an NP-1 "aggregate/portfolio" marker if needed.
- Phase 0 shadow places no orders → uses no magic.
- Block is disjoint from every existing prefix; safe to reserve now, introduce later.

---

## 6. Files this plan will create (in Phase 0 — none exist yet)

- `config/new_plan_np1.json` — NP-1 config (own switches, own magic table).
- `np1/` — standalone module (signal, sizing, risk, shadow logger).
- `logs/np1_shadow.csv` — Phase-0 output.
- `research/prereg/PREREG_NP1.md` — frozen thresholds + freeze hash before any live phase.
- `research/branches/RB005_*.md` + REGISTRY row — if the owner wants it folded into the APEX branch programme.

Until the owner authorises Phase 0, **none of these are created.**

---

## 7. Sizing feasibility (must be resolved before Phase 1)

On a ~$6.4k account with 0.01 min-lot, several instruments already breach small risk budgets at minimum size
(e.g., XAG at 0.01 lot ≈ 1.24% equity per the config's own note). Therefore:
- Phase 0 must compute the **minimum-lot risk per instrument** and list which are tradeable at ≤0.5%.
- Instruments that cannot be sized ≤ per-trade cap are **excluded from Phase 1**, not force-traded.

---

## 8. Open decisions for the owner

1. **Strategy family** — accept the diversified vol-targeted trend thesis (NP-1), or pick an alternative
   (mean-reversion portfolio; carry; pure risk overlay) — all to be probed the same way with new magics.
2. **Horizon** — H4 (more signals, more swap) vs D1 (fewer, cheaper, slower). Recommendation: **D1**.
3. **Swap policy** — measure first; if funding ≥ edge, either drop long-hold instruments or restrict to
   positive-swap pairs only.
4. **Scope of Phase 0** — 10 symbols, or a smaller low-correlation core (e.g., XAU, USDJPY, AUDNZD, BTC).
5. **Where the plan lives** — standalone (`docs/NEW_PLAN_NP1_*`) vs folded into the APEX `RB005` programme.

---

## 9. Sources

- dev.to — *TradingView SuperTrend: 6 Years of Ticks* (Sep 2026): M15 PF 1.03; costs 96% of profit.
- MQL5 — *Why Most Trading Bots Fail in Live Markets* / *Overfitting: The Invisible Killer* (2026).
- Ventureburn — *AI Trading Bots vs Human Traders 2026* (UC Berkeley/AnChain: 77× loss).
- lunefi — *Top Backtested TradingView Strategies 2026* (overfitting; 200+ trades; live = 60–70%).
- AQR — *Trend Following Strategies*; Winton — *Historical Performance of Trend Following*; CME — *A Comparison of CTA Indexes*.
- futuresmag/GMU — *Risk of Ruin*; bettersystemtrader — *Risk of Ruin simulator*.
- Internal: research/w13_st_mc/mc_report.md, research/w13_st_probe3/SUMMARY.md, research/branches/REGISTRY.md (A009).

---
*End of NP-1 plan. Nothing here has been implemented or activated.*
