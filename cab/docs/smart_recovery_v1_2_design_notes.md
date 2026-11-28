# Smart Recovery v1.2 — DESIGN NOTES (design backlog only, NOT live)

**Status: paper only.** Nothing in this file is implemented, and nothing here is
approved for implementation. The live bot runs **Smart Recovery v1.1 unchanged**
(freeze doc: `smart_recovery_v1_1_design_freeze.md` — do not treat v1.1 as
modified by this file). Tracker: `todo_ledger_shared_2026-11-05.md` P2.11.

## Candidate items (each must survive the P2.11 gates: multi-leg sample ≥ 2 weeks + formal design freeze + owner approval)

1. **Trail recovery leg** — after a recovery BASE leg banks profit, let the
   recovery exit become a trail (same `LONE_BASE_TRAIL_*` family) instead of a
   hard BE+costs take. Recovers more of strong reversal days.
2. **BASE size reduce from realized recovery profit** — only from **realized**
   (closed) recovery profit of the same book; never floating P/L; never a
   drawdown-builder.
3. **Further addons only while the hole remains** — the addon ladder stops the
   moment the book's realized+hole accounting says the adverse gap is closed.
4. **ADX kill policy by book shape** (logged 7 Nov 2026, operator/architect note):
   - **Lone BASE / same-direction addon:** keep the live ADX ≥ 35 full-basket
     flatten — the regime has left the scrape world; kill remains correct.
   - **Mixed book (BASE one way, recovery B opposite):** a blind ADX ≥ 35 full
     flatten can be **bad** — rising ADX may be exactly the move the recovery
     leg is aligned with to cover BASE; flattening both cancels the repair.
   - Frozen-rule candidates (pick ONE at design freeze):
     (a) suppress ADX full kill while mixed, rely on BE+costs /
     basket peak-retrace / equity fuse; (b) reduce or close only the
     regime-wrong leg, keep the aligned leg; (c) ADX soft-warn only (log tag,
     no forced flatten). **The hard 2% equity fuse remains in every candidate.**
   - CAB-only concept; multi_pair has no mixed grid-recovery product.
5. **Risk invariant — v1.2 adds scheduling, never risk.** Hard caps (equity fuse,
   cap-fail flatten, max legs) unchanged; addon sizing ladder unchanged in kind.

## Explicitly NOT scheduled

- **Not the Nov 8–14 measurement week** — that is a pure v1.1 repeat, no code
  changes of any kind, and the live ADX ≥ 35 kill keeps its current behaviour
  (including no mixed-book exception in code).
- No live date implied by this file's existence; value now is that the note is
  not lost before the v1.2 design work opens.
