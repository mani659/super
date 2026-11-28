# Smart Recovery v1.1 — Design Freeze (pre-implementation)

**Date:** 1 Nov 2026
**Scope:** `cab/` standalone Grid only. CAB ownership keeps product control; the `multi_pair` book is a separate product — policies are **not** copied either way in this doc pass.
**Status:** Design lock only. **No code, test, or live-config trading-behaviour change has been made in this pass.** `SMART_RECOVERY_V1` remains `True` in `config.py` and what ran in Week 2 still runs until the implementation prompt lands.
**Basis:** Week 2 under Smart Recovery v1 (≈25 Oct – 1 Nov), `cab_watcher_production.log` (primary) + `ReportHistory-262924445.xlsx` (primary). Facts marked **[OPERATOR-GIVEN]** came from the operator packet; facts marked **[LOG-VERIFIED]** were read directly from a primary file in this pass.

---

## A. Problem statement (from Week 2)

What Week 2 actually showed (bot-managed closes 26 Oct – 1 Nov, all numbers [LOG-VERIFIED] against the log/xlsx):

| # | Symptom | Evidence |
|---|---------|----------|
| A1 | **Winners capped / unmanaged.** One manual close was ≈ +$4.5k of the week's +$3.2k MT5 net. An orphan winner never harvested by the bot: AUDNZDm #2130291452 BASE buy lot 4.46, open 27 Oct, **manual close 28 Oct ≈ +$4,559.71** — no VWAP touch, under 24h, no trail, bot never closed it. | xlsx row + absence in log **[OPERATOR-GIVEN + LOG-VERIFIED (absence)]** |
| A2 | **Losers / hedges timer-killed before BE.** EURUSDm BASE #2117136555 −$1,881.21 + RECOVERY_B #2124064548 +$1,541.60 = basket **−$339.61**, both `GRID_TIME_STOP` (~24h). B did the right direction; the timer killed it before the basket reached BE. | [LOG-VERIFIED] |
| A3 | **Peak not locked.** AUD RECOVERY_B #2119756989 (buy 5.27) had MFE ≈ +$860.11 and exited **−$528.06** (`GRID_TIME_STOP`). The peak existed and nothing locked it. | [LOG-VERIFIED] |
| A4 | **BASE too large vs recovery headroom.** BASE used ~45% of the 3% basket budget, so B could not finish the hole (EUR B covered ~71% of need). | **[OPERATOR-GIVEN]** |
| A5 | **Log spam is an operational risk.** `[RETIRE]` ≈ 21,141 lines and `SKIP_CHOP` ≈ 3,415 lines in the week alone; manage signals are buried in it. | [LOG-VERIFIED counts] |
| A6 | **Zero `GRID_BE_RECOVERY` this week** (count 0 in the log, Week 2 window); multi-leg deaths were dominated by `GRID_TIME_STOP` (5 of ≥5 multi-leg-adjacent deaths). KSA/Exness: no material swap → the 24h fuse is a risk choice, not a cost necessity. | [LOG-VERIFIED] |
| A7 | One scrape still works: USOILm BASE #2146939331 `GRID_VWAP_TARGET` **+$394.79**. VWAP inventory banking is not the problem — it is the *only* exit path. | [LOG-VERIFIED] |

Scoreboard context: bot-managed closes 26 Oct–1 Nov: **n = 5, bot net ≈ −$473.41**; including the 25 Oct closes of the Oct-23 books (BTC `GRID_KILL_ADX35` −$636.45, AUD BASE `GRID_TIME_STOP` −$271.32) bot closes were n=7, net ≈ −$1,381.18. MT5 all-week net (8 closes incl. manual) **+$3,178.53** [LOG-VERIFIED].

## B. Frozen rules for next implementation (v1.1)

Naming: constants below are named exactly as they must appear in `config.py`. Exit-reason tags are exact strings to emit.

### B1 — Logging (ops)
- Throttle `[RETIRE]` and `[SMART ADDON SKIP]` / CHOP-evaluation spam: emit **at most once per symbol per state change, or once per H4 bar** — never every 60s cycle.
- Manage-signal lines must not be interleaved with hundreds of repeated skip lines.

### B2 — BASE sizing
- `BASE_RISK_FRAC = 0.25` (of the 3% `MAX_BASKET_RISK_PCT` basket budget; down from ~0.45). Range accepted: 0.20–0.25; implement **0.25** unless noted.
- Purpose: probe entry. Leave headroom so B can actually cover the hole under the 3% basket cap + 2% equity fuse.
- Explicitly nothing else changes in the BASE entry: H4 inversion signal, spread gate, retired universe, ADX < 30 entry gate all stay.

### B3 — Lone-BASE exit (no recovery leg open)
- On VWAP touch: close **50%** of volume at market; the remaining 50% switches to trail.
- **Trail (frozen definition):**
  `stop = max(break_even + cost_buffer, peak_floating − 0.40 × peak_MFE_money)`
  where `peak_floating` / `peak_MFE_money` are the running best floating P/L of the remaining leg. Trail applies to whatever size remains.
- If VWAP is never touched but floating MFE ≥ **1.0R** (money-equivalent of 1× the leg's notional risk): arm the **same trail on the full remaining size**.
- Goal: stop restricting winners to VWAP-only. VWAP remains the *first* inventory take (see USOIL A7); the trail is what stops orphan 4-figure winners from being handed to manual closes.
- Applies to BASE only; never to a basket that contains a recovery leg.

### B4 — Basket (BASE + B/C) exit
- **Primary:** cumulative basket floating P/L ≥ BE + costs → flatten **all** legs (`GRID_BE_RECOVERY`). This is the existing v1 BE exit; it stays first in precedence.
- **Secondary (new):** track basket MPE — running peak basket MFE. If basket floating P/L retraces **40%** from the peak MFE while still open → flatten all (`GRID_BASKET_PEAK_RETRACE`).
- **Do not** apply the lone-BASE half@VWAP + trail to individual recovery legs.

### B5 — Time stop
- **Disable** the multi-leg time stop for v1.1 demo: `MULTI_LEG_TIME_STOP_ENABLED = False`.
  (Fallback if the flag is rejected at review: `MULTI_LEG_MAX_HOURS = 120` = 5 days.)
- Comment to ship with it: *KSA/no-swap account — 24h fuse was a risk choice, not a cost necessity; Week 2 evidence shows the timer killed mid-repair hedges (EUR −1881/+1542 both `GRID_TIME_STOP`).*
- These remain hard kills, unchanged: equity fuse `BASKET_EQUITY_STOP_PCT = 0.02` and ADX ≥ 35 full-basket close.

### B6 — Recovery entry (product intent unchanged)
- B only on M15 **AGAINST** (consecutive-break rule as in v1: run of completed bars vs prior bar's extreme); WITH/CHOP opens nothing.
- B is always opposite the BASE direction.
- Recovery sizing still the recovery equation, subject to the 3% basket-risk cap; **on cap-fail → flatten the remaining basket** (`GRID_CAP_FAIL_FLATTEN`), never open an orphan token leg.
- C only after a confirmed flip, as in the v1 spec (if still present in the ladder).
- With B2 at 0.25, B should be **able to cover ≥ 100%** of need within remaining budget (Week 2: ~45% budget → ~71% coverage → timer/kill deaths).

### B7 — Hard fuses (keep)
- `BASKET_EQUITY_STOP_PCT = 0.02` — hard kill, unchanged.
- ADX ≥ 35 → full basket close — hard kill, unchanged.
- Cap-fail flatten — unchanged.
- Retired symbols (GBPUSDm, USDJPYm, EURGBPm) still blocked from new entries — unchanged.

**Exit precedence (v1.1), frozen:**
1. Basket cumulative loss → `GRID_EQUITY_STOP` (2% fuse)
2. H4 ADX ≥ 35 → `GRID_KILL_ADX35`
3. Cumulative basket P/L ≥ BE + costs → `GRID_BE_RECOVERY`
4. Basket floating retrace ≥ 40% from peak MFE → `GRID_BASKET_PEAK_RETRACE`
5. Lone BASE only → half@VWAP + trail (B3)
6. Time stop — **OFF** in v1.1 (`MULTI_LEG_TIME_STOP_ENABLED = False`)

## C. Explicit non-goals (v1.1)

- No martingale / unlimited legs without budget. `GRID_MAX_LEGS` ladder stays B (and C if present), never deeper.
- No copying the `multi_pair` pause list (or any multi_pair policy) into CAB, or vice versa.
- No re-enabling Continuation entries (`ENABLE_CONTINUATION = False` stands).
- No LTF live filters beyond the existing M15 AGAINST gate.
- **No mid-week second redesign** after implementation: one clean measurement week under these frozen rules.

## D. Success / kill metrics (next trading week)

**Success**
- ≥ 1 lone-BASE path banks **above** pure VWAP without a manual close (i.e. the half+trail or the MFE≥1R trail path is visible in the log: exit `GRID_TRAIL_*`, not `GRID_VWAP_TARGET` alone, and no manual close on an open BASE winner).
- Multi-leg exits show `GRID_BE_RECOVERY` and/or `GRID_BASKET_PEAK_RETRACE`; pure `GRID_TIME_STOP` deaths are not dominant (target: 0 time-stop deaths with the fuse disabled).
- No single basket loss > ~2% equity.
- Logs readable — `[RETIRE]`/`[SMART ADDON SKIP]`/CHOP lines emit per state change or H4 bar, not per minute.

**Kill / rollback**
- Equity fuse (`GRID_EQUITY_STOP`) or ADX kills spike with larger loss tails than Week 2.
- `GRID_BASKET_PEAK_RETRACE` never fires while open holds create a new disaster class (e.g. a basket floats far past where Week 2's timer would have cut).
- Rollback = `SMART_RECOVERY_V1` behaviour with the multi-leg time stop re-enabled; implement behind a feature flag where practical (prefer the explicit flag `MULTI_LEG_TIME_STOP_ENABLED`, which itself makes the rollback a one-line config change).

## E. Implementation order (for the next prompt, not this one)

1. Log throttle (B1)
2. `BASE_RISK_FRAC = 0.25` (B2)
3. Lone-BASE half@VWAP + trail (B3)
4. Disable/extend time stop (B5)
5. Basket peak-retrace (B4)
6. Tests + `feature_history.md` bump

## F. Stress-test summary

| Path | Lesson |
|------|--------|
| AUD +$4.5k manual (#2130291452, lot 4.46) | Need trail/partial on lone BASE — VWAP-only hands orphans to manual closes |
| USOIL +$395 VWAP (`GRID_VWAP_TARGET`) | Keep VWAP as first inventory take; the scrape still works |
| EUR −1881 / +1542 (`GRID_TIME_STOP` ×2) | Timer is the wrong primary for no-swap accounts; BE / peak-retrace is better |
| AUD B MFE +860 → −528 (`GRID_TIME_STOP`) | Peak must be locked (basket or leg policy) |
| BASE ~45% of budget | Shrink BASE to ~25% so B can finish the hole (cap-fail flatten stays) |
| 21k `[RETIRE]` lines / 3.4k `SKIP_CHOP` | Spam is an ops risk: throttle per state change or H4 bar |

---
*Frozen by docs-only pass, 2026-11-01. No `.py` change. Implementation is a separate prompt.*
