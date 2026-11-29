# V2 Week Review — last session (week of Oct 5–9 2026)

**Account:** 474228887 (V2 demo, Exness-MT5Trial15 · equity **$3,745.99** at export)
**Sources:** `v2/ReportHistory-474228887.html` (fresh export 2026-10-10 00:16),
`logs/v2_risk_guard.csv` (739 rows), `logs/v2_shadow_inverted_ghost.csv` (1,355 rows),
`logs/ghost_shadow_fills.csv` (61 rows), `logs/v2_unified_runner.log*`.
**Readout:** `backtest_results/v2_week1_readout.txt` (re-run; now T0 → last close).
**Plan of record:** `docs/V2_WEEK_TEST_PROTOCOL.md` §4–§7. (The `docs/WEEK12_TRADING_PLAN.md`
R1–R4 rules are the V1 thread; only R1's shadow bar is evaluated here because the
shadow files are V2's.)

---

## Window

- **T0** (change-set go-live) = `2026-09-28 01:19:40` UTC.
- **Last closed position** = `2026-10-09 17:00:48` UTC → **11.65 days**, i.e. week 1
  (Sep 28–Oct 2) **and** last week (Oct 5–9). The clock was never restarted at a T0′;
  the protocol's day-7 / day-14 / day-28 milestones are read against T0.

---

## Numbers

| window | n | net $ | mean $/tr | WR | PF |
|---|---|---|---|---|---|
| **Post-T0 (whole)** | 363 | **−409.94** | **−1.129** | 34.2% | 0.55 |
| 7d pre-T0 baseline | 247 | +171.32 | +0.694 | 39.3% | 1.45 |
| **Last week Oct 5–9** | 112 | **−107.25** | −0.958 | 34.8% | 0.64 |
| Prior week Sep 29–Oct 3 | 187 | −283.17 | −1.514 | 33.2% | 0.43 |

Post-T0 per-trade CI **[−$1.874, −$0.385] (t = −2.97) — excludes zero.**

By bot (post-T0):

| bot | n | net $ | mean $/tr | t | 95% CI |
|---|---|---|---|---|---|
| GHOST | 122 | −73.24 | −0.600 | −1.76 | [−1.268, +0.067] |
| CAB | 137 | −109.25 | −0.797 | −0.99 | [−2.370, +0.776] |
| **ST** | 104 | **−227.45** | **−2.187** | **−3.18** | **[−3.537, −0.837]** |

Concentration: XAGUSDm −$232.60 on 19 trades (mean −$12.24; last week n=11, −$132.65,
t=−3.88) · XAUUSDm −$170.38 on 138 · LONDON session −$306.40 on 114 · 15–60 m hold
bucket −$267.29 on 53 (WR 7.5%) · ST-LONDON −$219.94 on 43 (mean −$5.115).

---

## What went well

1. **Telemetry is on and clean.** Guard 739 rows, shadow 1,355 rows, no `DROPPED`/`OPEN`,
   `implied_usd_net == implied_usd − 0.26` on every row. Shadow geometry is *exact*:
   426/426 barrier wins = `+0.66667R`, 261/261 barrier losses = `−1.0R`. C5 snapshot
   cadence held at 5 min with no >15 min gap.
2. **D1 and D2 are fixed and live.** The shadow sidecar exists and the runner logged
   `INVERTED_SHADOW_RESUMED | legs=11 | signals=363 resolved=715`. `SuperTrendBotV2`
   is logging again (223,576 retained CYCLE lines) — the silence is over.
3. **The guard behaved exactly as designed.** 597 `WOULD_VETO`, **0 `VETO`** — log mode
   blocked nothing. C4 frequency settled in-band: ST +20.9%, CAB +26.9% (was +70%/+56%).
   Gold ST `stop_atr_mult` median **2.914 ≥ 2.3** reads PASS.
4. **CAB turned around last week.** +$41.69 (n=58, PF 1.38) vs −$160.44 the prior week.
5. **Last week was less bad than week 1** (−$0.96/tr vs −$1.51/tr).

## What went wrong

1. **The book is negative and now statistically so.** −$1.129/trade, CI excludes zero.
   Post-T0 is −$409.94 against a +$171.32 7-day pre-change reference.
2. **ST is the damage.** −$227.45, mean −$2.187, PF 0.24, and its own CI excludes zero.
   Third of the loss sits in LONDON alone (−$219.94, n=43).
3. **XAGUSDm is a catastrophic single-symbol leak.** −$232.60 on 19 trades; last week
   n=11 −$132.65. It alone is more than the entire post-T0 GHOST+CAB loss combined.
4. **The shadow edge did not survive last week.** NATIVE hit **59.9%** (net mean −$0.247),
   WIDE **58.8%** (+$0.320) — at/below the 60% null. Full-window NATIVE net mean is
   −$0.109 with a bootstrap 5% lower bound of **−$0.33**. **R1's bar (≥50 resolved
   `gate_202` fills spanning ≥2 weeks, bootstrap LB > 0) is NOT met** — and the 202
   shadow only has 49 `gate_202=True` fills in one week.
5. **NEW defect: log retention collapsed to ~6.4 h.** The D2 fix restored ST's CYCLE
   flood (~26k lines/h); the 5 MB × 5-backup budget now rotates in ~6–7 h, so C3's
   probe count and C5's gap checks can only ever see a few hours. This must be fixed
   before the next window or the week's log evidence is unreadable.
6. **C1 still blocks the §6 flip.** GHOST share of `WOULD_VETO` is **80.4%** (needs
   ≥99%); ST 80.0% and CAB 21.4% of rows carry `WOULD_VETO`. Per §6: **do not flip**
   `risk_guard.mode` to `enforce`.
7. **C2 still fails by construction.** 21 half-resolved signals = 16 historical
   (2026-09-29, lost for good) + 5 in-flight WIDE legs at read time.
8. **Ghost live fills collapsed to ~1.4/day** after Oct 3 (magic 202 `False`,
   shadow-only). The single largest V2 loss-maker is now barely trading, and its
   shadow bar is not yet reachable.
9. **5 × `IPC send failed`** in the retained log (connectivity, degraded minutes).
10. The readout artifact had **stale hard-coded prose** (week-1 figures beside longer-window
    tables). Fixed — the narrative is now computed from the data.

---

## Next plan of action

1. **Do NOT flip `risk_guard.mode` to `enforce`.** 80.4% < 99%, and ST/CAB rows appear
   as `WOULD_VETO` — §6 says stop.
2. **Fix log retention first.** Give `SuperTrendBotV2` CYCLE its own level/handler, or
   raise the rotation budget, so C3/C5 are readable across a week. Nothing else the week
   produced is verifiable at week scale until this is done.
3. **Decide ST explicitly — it is the only statistically negative bot.** One variable,
   its own week: restrict ST entry hours (exclude LONDON) or cut ST risk, then read the
   net $/trade CI. ST-LONDON (−$219.94/43) is the specific target.
4. **Contain XAGUSDm now.** −$232.60 on 19 trades is a symbol problem, not a strategy
   problem. Block entries on it (allowlist) or size it down; note the guard's symbol-risk
   cap is unactionable at XAG min lot.
5. **Restart the measurement clock at T0′** once retention is fixed; keep 202 shadow-only
   and enforce off. Then re-read day 7 cleanly.
6. **Run the shadow resolver** (`research/ghost_shadow_resolver.py`, never executed) and
   let 202 accumulate ≥50 `gate_202` fills over 2 weeks before any re-entry.
7. Keep the fallback idle: `docs/W12_CUT_RUNBOOK.md` (hot allowlist cut) if a breaker trips.
