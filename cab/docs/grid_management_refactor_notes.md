# Grid Management Refactor Notes — CAB Standalone

**Date:** 1 Oct 2026  
**Status:** PRE-ENGINEERING design only — not approved for live code until post-week analysis + named plan  
**Scope:** Magic 9995553 (Grid only). Inv/Cont out of scope here.  
**Constraint:** Existing modular layout must be preserved; future work is module-by-module.

---

## 1. Problem statement (observed)

1. GRID_BASE almost always goes into drawdown (MAE) before any recovery.
2. GRID_ADDON often "saves" the basket via VWAP harvest on live weeks.
3. Pure Theory1 (no live BASE; enter only at 1×H4 ATR depth if ADX still <30) was offline-tested (n=1,633) and **rejected**: Live E[R]≈+0.027 vs Theory1 E[R]≈−0.114; fatter left tail (P(R≤−1) 10.7% vs 3.5%). See `docs/grid_delay_entry_research_notes.md`.
4. Operator still wants a live path that is **less exposed in $ on the first tag** without relying on vague in-process shadow.
5. Lot math today does **not** size ADDON to cover BASE floating loss — legs are independent ~1% risk units. Example symptom: BASE 0.38 lot and ADDON ~0.40 lot cannot be expected to "cover" BASE loss by construction.
6. VWAP target works well for single-leg / simple baskets; multi-leg baskets need an explicit **layer-dependent exit policy** (tighter target → BE/cover) so the book stops fighting trend after multiple averages.

---

## 2. Current module map (do not flatten)

Use this map when engineering later — one concern per module.

| Module | Grid-related responsibility today |
|--------|-----------------------------------|
| `config.py` | Magic, risk %, ATR_MULT_SL, MAX_GRID_LAYERS, basket risk cap, ADX gates, ENABLE flags |
| `strat_grid.py` | BASE entry, ADDON entry (spacing, ADX<30), layer count, lot request |
| `shared_utils.py` | ATR, ADX, session helpers, LTF snapshot (diagnostic) |
| `metrics.py` | trade_context, risk_amount, harvest log, subtype GRID_BASE/GRID_ADDON |
| `main.py` | Cycle: entries → manage → harvest; Cont gated OFF |
| Management path inside `strat_grid.py` (or shared manage) | VWAP harvest, ADX>35 kill, any trail/BE if present |

**Engineering rule:** Any approved change must state which module(s) change and must not merge Grid into Inv/Cont files.

---

## 3. Design perspectives (evaluate independently)

Each perspective is a candidate. They can be combined later only under a named plan with pre-registered success criteria.

### Perspective A — Pure depth-only (Theory1)
- **Idea:** No live BASE; live entry only at ≥1×H4 ATR adverse while ADX<30; else skip.
- **Verdict:** Offline **rejected**. Do not implement as live default.
- **Modules if ever revisited:** `strat_grid.py` entry path only; metrics subtype e.g. GRID_DEPTH.

### Perspective B — Dual-terminal / dual-book bait
- **Idea:** Book 1 (demo or separate magic) runs full BASE+ADDON. Book 2 opens only when Book 1 actually prints ADDON (confirmation).
- **Pros:** Hard confirmation; no ambiguous shadow.
- **Cons:** Ops complexity; shared equity/caps if same account; not a pure A/B on one equity curve.
- **Modules:** New magic in `config.py`; detect ADDON of control magic in `strat_grid.py` or thin `strat_grid_experiment.py`; metrics separate subtype; **do not** alter control 9995553 behaviour.

### Perspective C — Min-lot BASE + recovery-sized ADDON (preferred discussion candidate)
- **Idea:** BASE uses floor lot (e.g. 0.01) so first-tag $ MAE is small. First ADDON (and later layers) use **recovery sizing**: lot chosen so that target distance can cover BASE adverse + costs + small net target — not another independent 1% unit.
- **Pros:** Same terminal; no shadow; matches "first tag is bait, real risk at depth."
- **Cons:** Big ADDON still dies on ADX>35 / trend; must rewrite lot formula and risk caps; basket $ risk can spike.
- **Modules:**
  - `config.py` — flags e.g. GRID_BASE_MODE = MIN_LOT | RISK_PCT; GRID_ADDON_MODE = RISK_PCT | RECOVERY; floors/caps
  - `strat_grid.py` — BASE lot path vs ADDON lot path split; recovery formula helper
  - `metrics.py` — persist risk_amount, mode, layer, intended cover $
  - Loss-cap logic — must count full basket notional after recovery lots

### Perspective D — Layer-dependent exit (VWAP → tighter → BE/cover)
- **Idea:**
  - Layer 1 only: current VWAP-style target.
  - Layer 2: tighter target (e.g. half of first VWAP range / mid between entries).
  - Layer 3+: prioritize **cover + breakeven** (exit when basket ≥ 0 or small +), stop "full idea" extraction.
- **Pros:** Stops fighting pump/dump after multiple averages; matches operator intent.
- **Cons:** Must define exact prices; interaction with ADX>35 kill; may cut winners early.
- **Modules:** Grid manage/harvest section in `strat_grid.py` (or dedicated manage function); config thresholds per layer; metrics ExitReason labels e.g. GRID_VWAP_L1, GRID_TIGHT_L2, GRID_BE_COVER_L3.

### Perspective E — Keep current independent risk units (status quo)
- **Idea:** BASE and ADDON each ~1% risk; single VWAP; ADX>35 kill.
- **When:** Default until a named plan replaces it. Formal sample was green under this model (+$4.2k post-gate); do not discard without replacement plan.

---

## 4. Lot / recovery math (specification stub)

Document intent for future implementation (not live yet):

**Today (status quo):**
- risk_amount_leg ≈ equity * risk_pct  (or notional from H4_ATR * ATR_MULT_SL * tick value * lots)
- lots from risk_amount / stop_distance_value
- ADDON does not solve for BASE_PnL

**Recovery ADDON (Perspective C) — target equation (stub):**
- Let BASE open price P0, lots L0, current price P, direction D
- Adverse $ on BASE ≈ f(L0, P0, P)
- Choose L1 and target price T such that:
  - PnL(L0 at T) + PnL(L1 at T) - costs >= TargetNet
- Cap: projected basket risk ≤ MAX_BASKET_RISK_PCT (may need redefinition under recovery lots)
- Still require ADX<30 to add; ADX>35 flattens all

Engineering must implement this in one helper (e.g. `grid_sizing.py` or functions inside `strat_grid.py`) and unit-test with synthetic prices — do not scatter formulas.

---

## 5. ADX / regime rules (unchanged unless plan says otherwise)

| ADX | Behaviour (current) |
|-----|---------------------|
| < 30 | BASE/ADDON allowed |
| 30–35 | No new ADDON; manage open |
| > 35 | Kill basket |

Any Perspective B/C/D must state whether these gates stay identical.

---

## 6. Module-by-module engineering order (when approved)

Only after week analysis + explicit operator approval:

1. **config.py** — flags and numeric caps (no behaviour change until read by strat)
2. **sizing helper** — recovery vs risk_pct; pure functions + tests
3. **strat_grid.py entries** — BASE mode + ADDON mode wiring
4. **strat_grid.py manage/exit** — layer-dependent targets (Perspective D)
5. **metrics.py** — subtypes, risk fields, exit reasons
6. **main.py** — only if new magic or extra call site (Perspective B)
7. **Paper/demo validation** — N events before size-up

Do not ship 1–6 in one undocumented blob.

---

## 7. Non-goals (binding until new plan)

- No Zone Recovery / opposite-side hedge
- No Cont re-enable via this doc
- No silent replace of 9995553 without control comparison plan
- No live Theory1 pure depth-only (offline rejected)
- No change to Inv ADX>60 in this document

---

## 8. Decision gate (after current week analysis)

Before any code:

| Question | Data needed |
|----------|-------------|
| Is BASE MAE still systemic this week? | Harvest + excursions |
| Did ADDON still carry $ ? | BASE vs ADDON P&L split |
| Any ADX-kill / path disaster? | GRID_KILL_ADX35, MAE |
| Is status quo still acceptable for one more replication week? | Net, DD, operator risk tolerance |

**Outcomes:** (1) Continue status quo, or (2) Open named plan for C and/or D, or (3) Dual-magic experiment B with small size.

---

## 9. References

- `docs/grid_delay_entry_research_notes.md` — Theory1 offline reject
- `docs/week_postgate_Sep13_19_summary.md` / `week_postgate_Sep20_26_summary.md`
- `docs/post_gate_plan.md`
- `cab/research/out/summary.md` (if present)

---

## 10. Operator preferred ladder (1–3 Oct 2026 discussion)
(a) BASE = min lot 0.01, TP = VWAP  
(b) ADDON₁ after ≥1×H4 ATR adverse, ADX<30: recovery or current lot; target = cover BASE $ + ½ VWAP-style  
(c) ADDON₂: cover prior legs’ adverse; TP = VWAP **or** BE+costs based on frozen confirmation  
Dual-terminal bait: deferred. Pure Theory1 (no BASE): still offline-rejected.

## 11. External review synthesis (3 Oct 2026) — four independent reports
Consensus:
- Equal ~1% multi-leg is not true independent risk; do not keep as long-term design
- Uncapped recovery sizing forbidden (martingale tail into ADX kill)
- Exit/manage gap is primary (pulse/MFE recovery before ADX>35); fix exits before or with sizing
- 0.01 BASE is economically depth-biased (close to rejected Theory1); only with matched control and hard caps
- Demo only; offline/replay or paired shadow control before size-up
- Ranking for robustness: single-leg ≥ status quo > pure depth-only; proposed ladder unproven

Split:
- Token BASE: some reject; operator still prefers with conditions
- Recovery sizing vs decay sizing (0.5×/0.25×) — opposite philosophies

Required if ladder ever coded:
- q1 = min(recovery_eq, basket_stress_cap, broker max)
- If recovery needs more than cap → partial recovery or skip — never enlarge to “make it work”
- Frozen ADDON₂ rule (e.g. H1/M15 ADX ≤25 and decelerating) — no discretionary “structure valid”
- Manage precedence: layer targets → recovery-pulse exit → ADX>35 → loss caps
- Basket P&L path telemetry (not only per-leg peak MFE/MAE)

## 12. Experiment order (binding until operator changes)
1. Live next week: **status quo code only**
2. Design/spec: exit-first (pulse/BE) optional paper; then capped recovery ladder if still desired
3. No production a/b/c until named plan + demo gates pass

### 13. Research close-out (5–10 Oct 2026)
- Reverse H4 (TP 1×ATR, SL 0.25×ATR): REJECTED offline (n=1932, NET E[R]≈−0.64, WR≈14%). No live path.
- Live week 4–9 Oct green under status quo; does not authorize a/b/c ladder or sizing changes.
- Experiment order unchanged: measurement first; named plan before any code.
