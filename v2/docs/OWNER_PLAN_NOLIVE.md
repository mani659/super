# V2 Owner Plan — no-live decision + next-week track (Oct 2026)

**Owner:** Muse Spark (authorized). **Status:** V2 NOT live. No live capital
at any lot size until gates G1–G4 all pass (pointer P8).

## P0. Position (review against this first)

- V2 has never completed one live cycle (no MT5 boot, no real signal, no
  real managed position). Mocked proofs are wiring proofs, not trading proofs.
- Money-math fixes (grid money-unit, CAB guarded sizing) have zero live
  fills behind them. The ruler changed; nothing has been measured with it.
- No enforcing risk layer exists (KR L2/L3 short-circuited, guard log-only,
  no $/day kill-switch on the V2 book).
- Standard, applied evenly: no live capital before one clean shadow week +
  one clean paper week + an enforcing kill-switch. V2 is at zero of three.

## P1. Decisions made now (all reviewable below)

- D-N1: V2 stays non-live through next week. Shadow/paper only.
- D-N2: V1 (474167713) continues per docs/WEEK12_TRADING_PLAN.md, untouched.
- D-N3: D6/KpiWriter/KR-L2L3/meter-latent fixes wait for the first shadow
  week — except the KpiWriter truncate bug (destroys measurement files),
  which is fixed BEFORE any shadow run (pointer P3).
- D-N4: H-SYMM (SELL continuation) stays dormant; V1 parity preserved.
  Enabling it fires new live SELLs and needs an offline design first.

## P2. Decisions deferred (with triggers)

- D-F1 Ghost inversion (t≈−4.47 anti-edge): needs offline shadow design +
  R1-style bar. Not next week.
- D-F2 Grid 1.0/−3.0 recalibration: after ≥20 real closed grid baskets
  under the money-unit ruler. Not by guess.
- D-F3 KR Layer 2/3 on-or-remove: after the shadow week shows, log-only,
  what they would have blocked.
- D-F4 Any live V2 capital: requires G1+G2+G3+G4 together (pointer P8).

## P3. Pre-shadow fixes (before Sunday boot — code changes)

- [ ] KpiWriter: open `"a"` (or run-scoped file), flush on write, guard
  write-before-start, dedupe the triple key, persist the regime snapshot.
  Reason: current code truncates prior runs and loses rows silently.
- [ ] D6: single `start_run` / single `attach_regime_routing`; no
  `"PLACEHOLDER-by-runner"` literals in CSV output.

## P4. Sunday boot (paper/shadow, no orders)

- [ ] Boot V2 against MT5. Success = clean boot, heartbeat alive,
  zero exceptions for 24h. Any boot exception → fix, re-boot, clock resets.

## P5. Shadow week Mon–Fri (bots emit, router logs, shadow mirrors)

Daily checks (same discipline as the V1 W12 list):
- [ ] 5 threads / heartbeat alive, no dead-thread lines.
- [ ] Route rate + veto rate recorded per bot per day.
- [ ] KPI rows/day > 0 with complete columns; invoice/decision bot-names
  join 100% (canonical `*BotV2`).
- [ ] `NAKED_POSITION` count must be zero every day.
- [ ] `METER_UNLOADED` on 100% of meter rows (meter still unwired — honest).
- [ ] Grid baskets: ruler sanity (R in plausible range, no unit blowups).
- [ ] No `KR_RECONCILE_MASS_ABSENT`, no repeated hunter/watcher errors.

## P6. Friday verdict (explicit, documented)

- Shadow clean on all P5 checks → authorize PAPER week (still no live orders).
- Shadow dirty → fix, repeat shadow. No skipping.

## P7. Paper week (authorized separately, not this plan)

- Same checks as P5, plus paper-fill reconciliation vs shadow intent.
- Any paper/restat anomaly → back to shadow.

## P8. Live-capital gates G1–G4 (all required, no shortcuts)

- G1: one clean shadow week (P5 all green, documented).
- G2: one clean paper week (P7, documented).
- G3: enforcing $/day kill-switch on the V2 book, tested (not log-only).
- G4: operator explicit sign-off after reading the G1+G2 evidence.

## P9. Review pointers (check one line each)

- P0 state (never booted live): _____ reviewer initials/date
- D-N1…D-N4 accepted or amended: _____
- D-F1…D-F4 triggers accepted or amended: _____
- P3 fixes reviewed in diff before Sunday: _____
- P4 boot log reviewed: _____
- P5 daily checks reviewed Fri: _____
- P6 verdict recorded: _____
- G1…G4 each signed before any live capital: _____
