# Session Handoff Document: CAB Multi-Pair Master

---

**Date of Handoff:** 19 Dec 2026
**Current Phase:** **Competition W6 retained + NEWS_BLOCK live** (measurement week
to next weekend close). GBPUSDm + XAUUSDm stay paused; USOILm + USTECm +
EURGBPm stay at ×0.5; NEWS_BLOCK entry-only live with operator-maintained UTC
windows.

- **Week Dec 14–19 CLOSED** (ledger-authoritative, account 260714012,
  CloseTime ∈ [2026-12-14, 2026-12-20)): **n=38, net +$423.04, 22W/16L**.
  Detail: `cab_multi_pair/docs/week_Dec14_19_multipair_summary.md`.
- **Next week:** `cab_multi_pair/docs/next_week_plan_multipair.md` — W6 retained +
  NEWS_BLOCK live; kill/pause at week close only, operator after case review.
- **Week result:** BE True **+$932.52** (20) / BE False **−$509.48** (18).
  Exits: H1_STRUCT_BREACH 12 / BROKER_TP 11 / BROKER_SL 9 (**−$401.82**) /
  OPP_H4_SIGNAL 6. Pause held: GBPUSDm **0** closes, XAUUSDm **0** closes.
  Half-risk cohort: USOILm n=7 **+$81.68**, USTECm n=5 **+$8.69**, EURGBPm n=3
  **−$18.22**. Green week driven by management + one strong day (17 Dec, +$362) —
  edge not claimed; BE_False + BROKER_SL remains the bleed.
- **Live constants (unchanged):** `PAUSED_SYMBOLS = ["GBPUSDm", "XAUUSDm"]`;
  `RISK_MULTIPLIER = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`. Startup
  proof includes the news block:
  `[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5 | NEWS_BLOCK=on`
- **P0 this pass — news entry block (entries only, no flatten):** added
  `NEWS_BLOCK_ENABLED = True`, `NEWS_BLOCK_PAD_MIN = 45`, and operator-maintained
  `NEWS_BLOCK_WINDOWS_UTC` (empty seed list = never blocks) in `config.py`;
  `execution.execute_entries()` short-circuits new entries inside a padded UTC
  window with a throttled `[NEWS_BLOCK] {sym} skip` and does **not** flatten or
  close open trades. `trade_manager.py` untouched — open tickets still managed.
  `start_bot.bat` already loops (`:loop`/`goto loop`); left unchanged.
- **Operator restart checklist:** fill/verify `NEWS_BLOCK_WINDOWS_UTC` against
  the official calendar; restart once; confirm one POLICY line with `NEWS_BLOCK=on`;
  first blocked window shows `[NEWS_BLOCK]`; open tickets still managed.
- W6 risk / pause policy otherwise unchanged; no CAB airbag / D1 / Smart
  Recovery copy, no auto calendar fetch. Signal, SL distance, BE/LOCK manage,
  spread gate, RISK_OFF filter, loss caps, magic and order shape untouched. No
  pause/risk mid-week change.
- **End-of-week kill candidate only:** if a half-risk name or AUDNZDm still
  dominates BE_False (worse than −$150, or top-2 BE_False drag in a red week) →
  **named full pause next cycle**, not another re-size this week; no mid-week
  change.
- Week summary: `docs/week_Dec14_19_multipair_summary.md`. Week plan:
  `docs/next_week_plan_multipair.md`. History: `docs/feature_history.md` v18.15.
- **Dual book:** CAB standalone same window n=12 / **+$1,907.97** / 12W0L under its
  own book. multi_pair has **no D1**, no CAB Smart Recovery and no CHOP_LOSS;
  books stay separate, no cross-copy. Win criteria for this book: contain
  BE_False bleed, hold pause discipline, improve symbol-level drag — not weekly $
  vs CAB.

### Dual scoreboard — same calendar

| Book | Window | Note |
|---|---|---|
| multi_pair (this) | 14–19 Dec, 38 closes, **+$423.04** | BE_False 18 / −$509.48; pause held; NEWS_BLOCK live |
| CAB standalone | same week | n=12 / +$1,907.97 / 12W0L; D1 live; separate book |

Both books: edge not claimed; the standing outlier rule applies.

---

## Prior handoff (29 Nov 2026)

**Date of Handoff:** 29 Nov 2026
**Current Phase:** **Competition W6 policy retained — measurement week to ~Dec 5 /
next weekend close.** No code change this pass. GBPUSDm + XAUUSDm stay paused;
USOILm + USTECm + EURGBPm stay at ×0.5; everything else frozen.

- **W6 result (22–28 Nov, ledger): n=38, net −$257.02, WR 52.6%** (20W/18L),
  BE True **+$398.77** / BE False **−$655.79**. Exits: BROKER_SL 9 (**−$483.05**,
  7 at −1.00R), BROKER_TP 14 (+$223.78), H1_STRUCT 8 (+$106.74), OPP_H4 7
  (−$104.49). GBP/XAU **0 closes (6th week)**; USTEC ×0.5 **+$60.49** with
  **0 BE_False**; EURGBP ×0.5 −$39.46 (4 BE_False −$121.10); USOIL ×0.5 −$8.83.
  Ledger export ends **27 Nov**; statement stamp 2026.11.28 12:43 cross-checks
  **−$257.40** ($0.38 commission/swap gap). Broad red week: 6/9 symbols negative,
  worst AUDNZDm −$133.61; best EURUSDm +$99.00. Post-gate n=414 **+$926.25**.
- **Retain decision (owner/architect, 29 Nov):** one week of half-risk evidence is
  not a verdict (USTEC improved, EURGBP contained not cured); the GBP/XAU pause
  still holds; two soft-red weeks (W5 −$329.79, W6 −$257.02) do not justify
  mid-sample churn while CAB runs D1 separately. Kill/pause is **end-of-week
  only**.
- **Live constants (unchanged):** `PAUSED_SYMBOLS = ["GBPUSDm", "XAUUSDm"]`;
  `RISK_MULTIPLIER = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`. Startup
  proof unchanged:
  `[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5`
- **No code / config / test change this pass.** Docs only; zero `.py` mtime or
  hash changes. Signal, SL distance, BE/LOCK manage, spread gate, RISK_OFF
  filter, loss caps, magic and order shape untouched.
- **End-of-week kill candidate only:** if a half-risk name still dominates
  BE_False (worse than −$150, or top-2 BE_False drag in a red week) → **named
  full pause next cycle**, not another re-size this week; no mid-week change.
- Week summary: `docs/week_Nov22_28_multipair_summary.md`. Week plan:
  `docs/next_week_plan_multipair.md`. History: `docs/feature_history.md` v18.14.
- **Dual book:** CAB ran v1.1 in the same calendar (oil `USOILm` ADX kill
  **−$1,128 / −1.69R** was the tail, `GRID_BE_RECOVERY` 0) and **D1 (−0.75R
  lone-BASE chop gate) goes live 29 Nov**. multi_pair has **no D1**, no CAB Smart
  Recovery and no CHOP_LOSS; books stay separate, no cross-copy.

### Dual scoreboard — same calendar

| Book | Window | Note |
|---|---|---|
| multi_pair (this) | W6, 38 closes, **−$257.02** | BE_False 18 / −$655.79; USTEC +$60 at half size, EURGBP still negative |
| CAB standalone | v1.1, then D1 from 29 Nov | oil ADX kill −$1,128 / −1.69R; `GRID_BE_RECOVERY` 0; D1 live next week |

Both books: edge not claimed; the standing outlier rule applies.

---

## Prior handoff (21 Nov 2026)

**Date of Handoff:** 21 Nov 2026
**Current Phase:** **Competition Week 6 — LIVE half-risk expansion** (owner-named universe/risk pass, **not** a pure freeze). Code changed this pass: USTECm + EURGBPm join USOILm at ×0.5; GBPUSDm/XAUUSDm stay paused; everything else unchanged.

- **W5 result (15–21 Nov): n=21, net −$329.79, WR 42.9%** (9W/12L), BE True
  **+$279.54** / BE False **−$609.33**. Exits: H1_STRUCT 8, BROKER_SL 6
  (−$404.19; 4 at −1.00R), BROKER_TP 4, OPP_H4 3. USTECm worst **−$183.00**
  (3/3 BE_False), USDJPYm −$132.20, XAGUSDm +$94.60; GBP/XAU 0 closes (5th week),
  USOIL ×0.5 +$3.84 (2 closes, vol 0.03). Broad loss: best ticket +$140.80 covers
  42.7%, ex-it **−$470.59**. Post-gate n=376 **+$1,183.27**. Non-evidence in both
  directions.
- **W6 build (live in `config.py`):** `PAUSED_SYMBOLS = ["GBPUSDm", "XAUUSDm"]`;
  `RISK_MULTIPLIER = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`. Startup proof:
  `[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5`
- **Why these two:** EURGBPm is the competition-era worst (15 closes −$642.32;
  13 BE_False −$668.60; dragged W1/W3/W4); USTECm was W5's worst (3/3 BE_False,
  −$183.00) and its all-time +$20.44 is smaller than its BE_False hole (−$582.46).
  Half risk contains a drag; it cannot turn a negative pair positive.
- **Code delta this pass:** `config.py` (dict + comment), `main.py` (`policy_line()`
  + startup log), `execution.py` (comments/log text only — pause gate, sizing path and
  order shape unchanged). New `test_competition_week6.py` **44/44**;
  `test_competition_week1.py` **30/30**; `test_health.py` green; py_compile clean.
- **Repo note:** `cab_multi_pair` HEAD was still pre-W1 (`bfbfd52`, 24 Oct) — the W1
  pause/half-risk implementation and `test_competition_week1.py` had been running
  uncommitted. The W6 commit therefore carries both the W1 baseline and the W6 delta,
  so `git show` will attribute more than this pass's edits to the same files.
- **Kill / Week-7 candidate (end of week only):** if USTECm or EURGBPm still
  dominates BE_False after W6 (individually worse than −$150 BE_False, or still the
  top-2 BE_False drag in a red week) → **named full-pause decision** at week close.
  No mid-week pause, no automatic rule.
- Early-flatten remains **V2 — not live**; no ADX entry gate; LTF stays log-only;
  no CAB Smart Recovery / grid / opposite-B copy. Books stay separate.
- Week summary: `docs/week_Nov15_21_multipair_summary.md`. Week plan:
  `docs/next_week_plan_multipair.md`.
- **CAB twin week:** 14 closes **+$1,641.24** (`cab/docs/week_Nov15_21_v11_measurement.md`)
  — never copied here.

### Dual scoreboard — Nov 15–21

| Book | n | Net | Note |
|------|---|-----|------|
| multi_pair (this) | 21 closes | **−$329.79** | BE_False 12 / −$609.33; USTEC worst −$183 |
| CAB standalone | 14 closes | **+$1,641.24** | v1.1 10/10 partial→trail; 0 ADX kills |

Both books: edge not claimed; the standing outlier rule applies.

---

## Prior handoff (14 Nov 2026)

**Date of Handoff:** 14 Nov 2026
**Current Phase:** **Competition Week 5 — freeze continues post Week 4 (Nov 8–14: +$935.18 / n=28, milder NON-EVIDENCE, WR 46.4%). Pause held 4th week (GBP/XAU 0); USOIL ×0.5 held. Early-flatten remains V2 — not live.**
- Week summary: `docs/week_Nov8_14_multipair_summary.md` (BE True +$1,490.76 /
  BE False −$555.58; exits H1_STRUCT 8 / BROKER_SL 7 / STAGNATION 5 / TP 5 /
  OPP 3; EURGBPm 5 closes −$254.79 watch item; top-1 ETH +$298.15 ≈ 32% of net
  → non-evidence; post-gate n=355 **+$1,513.06**).
- Competition under identical freeze: W1 −$358 / W2 +$435 / W3 +$206.08 /
  W4 **+$935.18** — alternating-sign policy noise, not edge. No live deploy from
  this green alone.
- Next week = identical frozen policy (GBPUSDm + XAUUSDm paused, USOILm ×0.5);
  scoreboard in `docs/next_week_plan_multipair.md`. No mid-week code. EURGBPm is
  a **paper-only** watch item (named decision only, not auto-live).
- Early-flatten: V2 not live (`docs/research_early_flatten_counterfactual_2026-11-07.md`).
- **Books stay separate:** CAB standalone is a different book on its own tracker
  (v1.1 week 2 +$574.11, `Super/docs/week_Nov8_14_v11_measurement.md` — never
  copied here).

### Dual scoreboard — Nov 8–14

| Book | n | Net | Note |
|------|---|-----|------|
| multi_pair (this) | 28 closes | **+$935.18** | freeze held; milder non-evidence; BE-True carried |
| CAB standalone | 4 closes | **+$574.11** | v1.1 machinery OK; green mostly Inv ETH |

Both books: edge not claimed; the standing outlier rule applies.

---

## Prior handoff (7 Nov 2026)

**Date of Handoff:** 7 Nov 2026
**Current Phase:** **Competition Week 4 — freeze continues post Week 3 (Nov 2–7: +$206.08 / n=25, NON-EVIDENCE; pause held; USOIL ×0.5 held). Early-flatten counterfactual research CLOSED — verdict V2, no live deploy.**
- Week summary: `docs/week_Nov2_7_multipair_summary.md` (n=25, +$206.08, WR 56%,
  BE True +$597.52 / BE False −$391.44, top-1 ticket 72.4% of net → outlier rule
  stands, edge NOT claimed). Post-gate ledger running net +$577.88 (n=327).
- Early-flatten "hope dies" study
  `docs/research_early_flatten_counterfactual_2026-11-07.md`: eligible n=20,
  delta −$25.66 at −0.5R, threshold-sign unstable → **stay on freeze, no live
  early-flatten, no manage-side change this week.**
- Next week = identical frozen policy (GBPUSDm + XAUUSDm paused, USOILm ×0.5);
  scoreboard in `docs/next_week_plan_multipair.md`. No mid-week code.
- **Books stay separate:** CAB standalone (262924445) is a different book on its
  own tracker (its v1.1 measurement week +$1,469.07,
  `Super/docs/week_Nov2_7_v11_measurement.md` — never copied here).

### Dual scoreboard — Nov 2–7

| Book | n | Net | Note |
|------|---|-----|------|
| CAB standalone | 11 lifecycles | **+$1,469.07** | SR v1.1 machinery validated; recovery untested |
| multi_pair (this) | 25 | **+$206.08** | freeze held; non-evidence (top-1 72%); early-flatten rejected |

Both books: edge not claimed; the standing outlier rule applies.

---

## Prior handoff (1 Nov 2026) — superseded sections preserved below

**Date of Handoff:** 1 Nov 2026
**Target Audience:** Incoming AI Models / Developers
**Current Phase:** Competition Week 3 — policy frozen (same as W1/W2: GBPUSDm and XAUUSDm paused; USOILm ×0.5).
**One-line Week 2:** ≈ **+$435** / 29 closes / pause held / AUDNZDm outlier ≈ +$559 on 28 Oct; post-gate ≈ +$372.
**No code change** — owner decision to keep the identical live policy for Week 3. Run as-is and compare the multi_pair and CAB books at week close. See `docs/next_week_plan_multipair.md` and `docs/week_Oct25_Nov1_summary.md`.

---

## 1. Project Overview
The `cab_multi_pair` repository operates an independent, standalone MetaTrader 5 bot designed to run across 11 different currency/commodity pairs simultaneously. It shares its architectural roots with the CAB strategy but functions entirely separately from both the `Super` monolith and the single-pair `cab` bot.

**Core Philosophy:** 
This engine is built as a data-collection and management-experiment engine. It is currently running a controlled demo experiment: splitting management thresholds by volatility group to test whether LOW-vol FX pairs improve without harming HIGH-vol outlier capture.

## 2. Current State & Recent Accomplishments
Week Sep 13–19 produced n=45 closes, net ≈ –$324 (improved from –$929 prior week but still negative). LTF structure research logging deployed and working — all three flags (liq_swept_prior, fvg_with_signal, dist_next_pool_atr) populate on new entries. LiqSweptPrior is all-zero (telemetry issue to diagnose). No live filters promoted from LTF data — Phase 3 threshold not met.

Key findings: BROKER_SL cohort (n=12, –$584, avgR –0.75R) is the primary loss driver. BE_Hit trades net +$504 vs non-BE trades net –$791. Management split dominates outcomes.

See `docs/week_Sep13_19_summary.md` for full week analysis.
See `docs/week_Sep20_26_summary.md` for Seg 2 (Sep 20–25) analysis and `docs/next_week_plan_multipair.md` for the week-ahead plan.

## 3. Active Directives (Do Not Violate)
- **Bot Boundaries Mandate:** Never mix patches from `Super` (V1/V2) or the standalone single-pair `cab` bot into this repository. This system operates its own execution lifecycle and has its own risk constraints.
- **Competition Week 3 Freeze:** Keep GBPUSDm and XAUUSDm paused, USOILm at half risk, and all other rules unchanged. No code changes or mid-week policy changes. LTF remains log-only. Books stay separate — never copy CAB Smart Recovery into this repository.
- **Data over Speculation:** Do not attempt to tweak logic, SL distances, or logic filters based on short-term winning or losing streaks. Any future trade filters must be translated directly from data science reviews, not speculative hypotheses.
- **LTF Research Lock:** No entry filters from LTF flags until Phase 3 threshold met (≥80 closes or 4 weeks from 13 Sep). LiqSweptPrior treated as broken until diagnostic fix.
- **Independent audit 20 Sep 2026 reviewed.** No code this week. See `docs/audit_response_Sep20.md`.

## 4. Current Configuration Summary

| Parameter | HIGH (BTC, ETH, XAU, XAG, USTEC, USOIL) | LOW (EURUSD, GBPUSD, USDJPY, EURGBP, AUDNZD) |
|-----------|------------------------------------------|-----------------------------------------------|
| BE_GATE_R | 0.5 | 0.5 |
| LOCK_GATE_R | 1.0–1.5 (per-pair) | 0.8 |
| H1_MIN_HOURS | 6.0 | 12.0 |
| RISK_PERCENT | 0.5–1.0 (per-pair, unchanged) | 1.0 |
| ATR_MULT_SL | 2.5–3.0 (per-pair, unchanged) | 2.5 |
| Competition W3 policy | XAUUSDm paused (no new entries); USOILm effective 0.5% (×0.5) | GBPUSDm paused (no new entries) |

All 11 pairs remain managed; GBPUSDm and XAUUSDm take no NEW entries for Competition
Week 3 (same as W1/W2). MAGIC_NUMBER = 999555. STAGNATION_HOURS = 24.

## 5. Immediate Next Steps for Incoming Model
- Run the frozen Week 3 policy unchanged (identical to W1/W2).
- Track week net, BE_Hit True/False P&L, BROKER_SL count and dollars, zero new GBP/XAU tickets, USOILm half-risk sizing, and post-gate net since 13 Sep.
- Keep LTF columns log-only; do not add live filters.
- Compare multi_pair and CAB scoreboards at week close; do not copy CAB Smart Recovery into multi_pair.
- Reference `docs/week_Oct25_Nov1_summary.md` and `docs/next_week_plan_multipair.md`.

## 6. Key References
- `docs/week_Sep13_19_summary.md` — Sep 13–19 week analysis
- `docs/week_Oct17_23_summary.md` — Competition Week 1 scoreboard and decision
- `docs/next_week_plan_multipair.md` — week ahead plan and success criteria
- `docs/ltf_structure_research_plan.md` — LTF flag research plan
- `docs/decision_log_2026-09-05.md` — vol-group experiment rationale
- `docs/feature_history.md` — v18.7 section for parameter table
- `docs/architecture.md` — 9-module system design
- `docs/week_analysis_history.md` — prior weekly reviews

---

## 7. Competition Week 1 Result (17–23 Oct 2026) — pair pause + half risk

**Phase:** Competition Week 1 policy was frozen for the full trading week.

- `PAUSED_SYMBOLS = ["GBPUSDm", "XAUUSDm"]` — no NEW entries; open tickets stay
  managed, loss-capped and ledgered exactly as before.
- `RISK_MULTIPLIER = {"USOILm": 0.5}` — USOILm trades at half risk, rules otherwise
  identical. Effective risk = `PAIRS[sym]["RISK_PERCENT"] x multiplier`.
- Result: ≈ −$358 across 36 closes (18W/18L); BE_Hit 16 True / 20 False. Exit mix:
  H1_STRUCT_BREACH 11, BROKER_TP 10, BROKER_SL 8, OPP_H4_SIGNAL 7.
- EURGBPm ≈ −$240, EURUSDm ≈ −$173, and USOILm ≈ −$72 across six half-risk closes.
  GBPUSDm and XAUUSDm had no closes. Other active pairs contributed an approximate
  +$127 residual from the supplied totals.
- Everything else unchanged: entry signal, BE/LOCK/vol-group thresholds, loss caps,
  magic, LTF log-only flags, single-leg inversion (no grid copy).
- Run logs: one `[POLICY]` line at startup, `[PAUSE]` on a suppressed entry,
  `[HALF_RISK]` when the multiplier applies.
- No mid-week code change was made. The pause/size policy worked on the universe;
  underlying edge remains weak. See `docs/week_Oct17_23_summary.md`.

## 8. Competition Week 2 Result & Week 3 — policy frozen

- **Week 2 result (25 Oct – 1 Nov):** ≈ +$435 across 29 closes (18W/11L). BE_Hit was
  15 True / +$708 vs 14 False / −$273. Exit mix: BROKER_TP 11, H1_STRUCT_BREACH 8,
  BROKER_SL 5 (≈ −$179), STAGNATION_DECAY 3, OPP_H4_SIGNAL 2. PAUSED_SYMBOLS held
  (zero GBP/XAU closes); USOILm half-risk took 3 small closes at ≈ −$32 (vols 0.02–0.03).
- **Outlier caveat:** most of the week's green came from one AUDNZDm BROKER_TP ≈ +$559
  on 28 Oct. Not a new edge baseline — Week 1 was ≈ −$358 under the same policy.
  Post-gate running net since 13 Sep: ≈ +$372 (n=302).
- **Current phase (Week 3):** unchanged frozen policy — GBPUSDm and XAUUSDm paused for
  new entries; USOILm risk multiplier 0.5; all other signal, BE, LOCK, vol-group, and
  loss-cap rules unchanged. **Owner decision: no code change.**
- **Kill / Week-4 candidate (end of week only):** if the week is red and BROKER_SL +
  H1_STRUCT_BREACH dominate → paper a manage-side path cut (earlier flatten at MAE ≤
  −0.5R with BE not armed within H1_MIN). No new pauses, no LTF live gates, no CAB
  Smart Recovery copy without a named decision.
- **Next:** run as-is and compare the multi_pair and CAB scoreboards at week close.
- **References:** `docs/next_week_plan_multipair.md`,
  `docs/week_Oct25_Nov1_summary.md`, and `docs/week_Oct17_23_summary.md`.
