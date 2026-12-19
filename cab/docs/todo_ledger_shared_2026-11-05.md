# CAB Shared Todo Ledger
**Started:** 2026-11-05 (file created 2026-11-07 during the v1.1 measurement-week pass —
no earlier ledger copy was found; entries below carry the state as of creation)
**Scope:** CAB standalone book. One variable at a time; every entry records decision date + evidence.
**P&L rule:** per-ticket lifecycles from the statement are authoritative; the runner logs a
partial line (partial-$) and a final line (remainder-$) per partial+trail cycle — never sum both.

---

## P1.1 — Smart Recovery v1.1 measurement + D1 (OPEN — week Nov 30–Dec 5)
**Status:** Weeks Nov 2–7, Nov 8–14, Nov 15–21 and Nov 22–28 measured + reconciled.
v1.1 recovery B / VWAP partial / trail stay unchanged. **D1 (lone-BASE −0.75R chop
loss gate) is implemented and goes live for the week Nov 30–Dec 5** — the only
code change. Freeze: `docs/d1_chop_loss_gate_design_freeze.md`; pre-D1 ref `e72a922`.

- **Progress (28 Nov 2026, week 4):** `GRID_BE_RECOVERY` **0** again (recovery B
  still **0 live samples**; no AGAINST B, CHOP + SKIP_CHOP). Dominant tail: oil
  `USOILm` `GRID_KILL_ADX35` **−$1,128 (−1.69R)**; oil peak MFE ~0.21R, so an
  early MFE-BE/trail arm would not have armed. Nov 1–28 partial→trail sample:
  **33 winners; a −0.75R stop would have closed 0/33**; 4 ADX kills in the
  sample. D1 frozen + implemented for week Nov 30–Dec 5 (ADX kill first, else
  D1, else partial/trail; missing `risk_amount` → skip, never inferred).
- **Progress (21 Nov 2026, week 3):** 14 closed lifecycles, statement net
  **+$1,641.24** (12W/2L) — Grid/SR **+$1,562.90** (10 closes, **10/10
  partial→trail**, partials $788.14 + remainders $774.76 = 50.4/49.6%);
  Inversion **+$78.34** (4 closes, all `H1_STRUCT_INVALID`: EUR −$152.46,
  EUR +$234.36, XAG +$235.80, EUR −$239.36). `GRID_KILL_ADX35` **0** (first
  kill-free week), `GRID_TIME_STOP` 0, `GRID_BE_RECOVERY` **0**.
  Best lifecycle +$235.80 = **14.4% of net** — the week is **not** outlier-driven
  (unlike week 2 at 105%); removing it leaves +$1,405.44. But the **average
  lifecycle is +$117.23**, the lowest of the three weeks: more closes, not better
  ones. Balance $91,517.40, flat at close.
- **Recovery sample count: still 0** — 0 AGAINST in 79 M15 evaluations
  (77 CHOP / 2 WITH_TREND), 0 `[GRID ADDON RECOVERY]`, and **0 same-symbol
  overlapping positions since 1 Nov** (max legs = 1 for the whole v1.1 period).
  v1.2 gates remain unsatisfied by design.
- **Trail observation (no change authorised):** remainders exited **60–61 s**
  after their partial in 10/10 cycles and beat the partial price in only 1/10;
  a full close at the partial price would have earned +$1,604.67 vs +$1,562.90
  (+$41.77 / 2.7%). Carry into the fourth week as a watch item, not a change.
- Evidence: `cab/docs/week_Nov15_21_v11_measurement.md` (+ week 2
  `Super/docs/week_Nov8_14_v11_measurement.md`, week 1
  `Super/docs/week_Nov2_7_v11_measurement.md`); statement
  `cab/ReportHistory-262924445.xlsx` (stamp 2026.11.21 12:35) authoritative.
- **Start condition for week 4:** no CAB process and no MT5 `Copy (2)` terminal were running
  on 21 Nov 13:08. The heartbeat says `ONLINE | 2026-11-21 12:36:11` but the production log has no
  line after 20 Nov 23:28:14 — so a start at 12:36 left a heartbeat and no log line. Start both
  and confirm a fresh `[ONLINE]` / `[POLICY]` line before counting week 4. No process was started
  or stopped by this docs pass.

- **Progress (14 Nov 2026, week 2):** 4 closed lifecycles, statement net
  **+$574.11** — Grid/SR: EURUSDm 2213608297 partial+trail +$120.34, EURUSDm
  2223130905 `GRID_KILL_ADX35` −$188.10 (net −$67.76); Inversion: ETH 2208347698
  TRAILING_STOP +$604.10, ETH 2222265149 H1_STRUCT_INVALID +$37.77 (+$641.87).
  AUDNZDm BASE (13 Nov) still open — excluded. `GRID_BE_RECOVERY` 0,
  `GRID_TIME_STOP` 0; ADX ≥ 35 kill exercised once, unchanged.
- **Recovery sample count: still 0** (no AGAINST B, M15 CHOP three weeks
  running) — v1.2 gates remain unsatisfied by design.
- Evidence: `Super/docs/week_Nov8_14_v11_measurement.md` (+ week 1
  `Super/docs/week_Nov2_7_v11_measurement.md`); statement
  `cab/ReportHistory-262924445.xlsx` (stamp 2026.11.14 16:12) authoritative.

- **Progress (7 Nov 2026):** lone-BASE partial+trail observed live, 9/9 lifecycles
  complete (`GRID_VWAP_PARTIAL` half → `GRID_TRAIL_EXIT` remainder), 0 partial-only.
  Week closed P&L +$1,469.07: partial legs $692.96 + remainders $842.15 (green
  $1,535.11) − 2 × `GRID_KILL_ADX35` (−$66.04: BTC 2192911165 −$62.12,
  ETH 2189140953 −$3.92). `GRID_BE_RECOVERY` 0 (M15 CHOP, no AGAINST B),
  `GRID_TIME_STOP` 0 (fuse off by design).
- Evidence: `Super/docs/week_Nov2_7_v11_measurement.md` +
  `Super/research/reconcile_partial_trail_nov2026.py`; statement
  `cab/ReportHistory-262924445.xlsx` (stamp 2026.11.07 11:07) authoritative.
- Machinery = validated in sample. Recovery = untested. Edge = NOT claimed
  (outlier rule stands, `Super/docs/research_adx_path_edge_2026-11-05.md`).
- Next: keep metrics identical for the third week (Nov 16–22);
  `GRID_BE_RECOVERY` whenever an AGAINST B appears; kill tails stay small (watch
  any repeat single kill > $150); no lower-TF expansion, no fluid-ADX live.

## P2.11 — Smart Recovery v1.2 (DESIGN ONLY — DO NOT IMPLEMENT)
**Status:** idea registered 7 Nov 2026. **Still design-only for Nov 30–Dec 5 and
until BOTH gate conditions below hold.** D1 (lone-BASE −0.75R chop gate) is a
separate, frozen patch and is **not** a v1.2 item; the v1.2 ideas (D2–D5, incl.
the ADX kill by book shape) remain unimplemented.
Gate (a) has had **0 qualifying observations in four measurement weeks** (wk3:
0 AGAINST in 79 M15 evaluations, 0 recovery legs, 0 same-symbol overlaps).

Concept (paper only, for a future design-freeze doc):
1. **Trail recovery leg:** after a recovery BASE leg banks profit, allow the
   recovery exit to become a trail (same `LONE_BASE_TRAIL_*` family) instead of
   a hard BE+costs take — recovers more of strong reversal days.
2. **Optional BASE size reduce from realized recovery profit:** only from
   **realized** (closed) recovery profit of the same book — never from floating
   P/L, never a drawdown-builder.
3. **Further addons only while the hole remains:** addon ladder stops the moment
   the book's realized+hole accounting says the adverse gap is closed.
4. **Hard caps kept:** equity 2% fuse, cap-fail flatten, max legs unchanged —
   v1.2 adds scheduling, never risk.
5. **ADX kill policy by book shape (logged 7 Nov 2026, operator/architect note):**
   - **Lone BASE (or same-direction addon):** the current ADX ≥ 35 full-basket
     flatten remains **good** — the regime has left the scrape world, kill as today.
   - **Mixed book (BASE one way, recovery B opposite):** a blind ADX ≥ 35 full
     flatten can be **bad** — rising ADX often *is* the move the recovery leg is
     aligned with to cover BASE; killing both legs cancels the repair.
   - Candidates for the frozen v1.2 rule (pick ONE at design freeze, never two):
     (a) suppress the ADX full kill while the book is mixed and rely on
     BE+costs / basket peak-retrace / equity fuse; (b) reduce or close only the
     regime-wrong leg, keep the aligned leg; (c) ADX soft-warn only (log tag, no
     forced flatten). **The hard equity fuse always remains** in every candidate.
   - Scope: **CAB-only P2.11 ADX mixed-book note** — multi_pair has no mixed
     grid-recovery product and takes no such change.

Gates before any implementation:
- (a) A **multi-leg sample exists**: `GRID_*RECOVERY` legs + `GRID_BE_RECOVERY`
  observed live over ≥ 2 measurement weeks (current live evidence: 0 recovery
  legs ever under v1.1 — nothing to tune).
- (b) **Design freeze doc written and operator-approved** (same discipline as
  `docs/smart_recovery_v1_1_design_freeze.md`).

Do NOT implement v1.2 next week. Nov 22-28 is a pure v1.1 repeat measurement -
that includes **no change to the live ADX ≥ 35 kill behaviour (no mixed-book
exception in code)**. The live v1.1 ADX ≥ 35 full-basket kill is UNCHANGED until
a frozen v1.2 rule is designed, sampled, and approved.


---

## Week close 5 Dec 2026 — docs pass

- **P1 (D1 live):** measuring continues (week Nov 30–Dec 5). D1 fired 3 times
  (EUR #2315165398 ≈ −$640, USOIL #2332720174 −0.76R/−$521.64, ETH
  #2337778705 −0.76R/−$523.47); no lone-BASE close materially worse than
  ~−0.75R; scrape cohort dominant; AUDNZD first MIXED ~flat (n=1).
- **Recovery:** case-log driven (`recovery_case_log.md`); no S1–S4 implementation
  this week. B lock / snap / residual C remain candidates only.
- **USP:** locked (BASE + scrape). No entry/partial/trail/D1 changes.
- **v1.2 MC research:** archived under `cab/research/v12_mc/`; not adopted as a
  ban on recovery observation; no code lock from S1–S4 this cycle.
