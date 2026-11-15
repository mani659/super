# V2 owner decision — 14 Nov 2026

Continues `docs/V2_OWNER_DECISION_2026-11-01.md` (D1–D10). Evidence for this entry:
`docs/V2_REPLAY_2026-11-14.md` and the statement `v2/ReportHistory-474228887.html`.

## Context

Since the 1 Nov detach the account went **$3,616.06 → $3,471.67 (−$144.39)** over 137
closes, all `CAB_INV_V2`. Win rate 22.6%, PF 0.72. Bot-initiated closes were
**−$258.32** while broker trailing-stop exits were **+$114.55**. 37 closes landed at
~4.00h with a **0% win rate (−$209.28, 40% of all losses)**.

The 14 Nov replay (M1→H4 bars decoded from the terminal's own history cache, no
terminal started) reproduced that pathology exactly — 7,400 of 7,495 exits were the 4h
close — and then tested exit variants on identical entries.

## Decisions

### D11 — Exit rule: two consecutive H4 bars against the position

Approved and implemented (`v2/bots/cab_bot.py`). The old close fired on the first
adverse candle, because a long's entry bar is itself bullish and one down-bar completes
the "bearish inversion". Management now also runs on every new H4 bar instead of only
on entry-pattern bars.

Replay verdict: **correct bug fix, not a profit fix.** Paired against the live rule on
the same entries it is expectancy-neutral (mean −0.004R, t = −0.50, median −0.078R,
better in 26.8% of trades). It halves the trade count, which halves spread cost. Kept
as hygiene. Locked in by `test_v2_cab_exit_rule.py` (9 tests).

### D12 — Drop the min-lot symbols

`XAUUSDm`, `XAGUSDm`, `USOILm` removed from the CAB book. At `volume_min` 0.01 their
2.5–3.5×ATR stops risked $30–94 per trade — up to 2.7% of equity, 5× the 0.5% target —
and the `risk_guard` min-lot exemption cannot size them down. `BTCUSDm` was already out
via D6. USOIL is the deliberate sacrifice: it was the only positive symbol since detach
(+$79.47), but on sizing, not on edge.

### D13 — Telemetry repaired (measurement only)

- `v2/execution/trade_manager.py`: the broker-close recorder no longer sits behind the
  early returns in `manage_open_positions`, so a close that flattens the book is still
  written. Guarded by `positions_total()` so a failed `positions_get()` cannot write
  false exit rows. This is why only 14 of 137 closes reached `v2_exit_ledger.csv`.
- `v2/bots/cab_bot.py`: `TradeSignal` now carries the sized `volume`, so `risk_guard`
  records `risk_usd` / `risk_pct_equity` instead of 0.0. It has been blind since
  2026-10-31 11:56.

Neither change alters what is sent to the broker. `risk_guard` stays in `log` mode;
enforcement is still **not** approved.

### D14 — Drop the two highest-friction FX pairs

`EURGBPm` and `AUDNZDm` removed. Measured spread is **6.1%** and **4.6%** of the stop
distance (median, `logs/v2_risk_guard.csv`, 2–13 Nov). The replay put them at −0.066R
and −0.026R net per trade under the live rule — the worst of the retained set. At 0.5%
risk on a ~20-pip stop they cannot pay their own spread.

CAB configs remaining: `ETHUSDm`, `EURUSDm`, `GBPUSDm`, `USDJPYm`.

### D15 — Retire the CAB H4-inversion entry

`switches.cab_enabled = false`. The replay shows the entry grosses **+0.011R** and nets
**−0.016R** per trade (95% CI [−0.024, −0.005], n = 7,495): the edge is zero and the
friction is real. No exit variant tested — hold-to-stop, ATR 1.0–4.5, hold caps 24h to
1920h — survived a drop-best-5% test; the best-looking arms were tail artifacts.

`false` blocks new entries only. Any open position is still fully managed if a runner is
started. The runner itself **stays down** (D10: nothing auto-restarts it).

No `risk_percent` change. No guard enforcement. No live deploy.

### D16 — No replacement entry yet; W18 is a build week

A pre-registered screen of seven entry families (H4 momentum, short-term reversal,
Donchian breakout, compression breakout, session/time-of-day, volatility regime,
cross-sectional momentum) on the four retained symbols found **no entry with a stable
positive expectancy in 2026**. Details: `docs/V2_ENTRY_RESEARCH_2026-11-14.md`.

Key points, because they set expectations for the next fortnight:

- Momentum has no stable sign: it lost through the Jan–Aug range and won in the Sep–Nov
  trend. Fixed rules cannot know which regime they are in.
- The naive t-statistic on overlapping forward returns overstates significance by ~5x
  (USDJPYm: t = −7.5 naive, −1.3 on non-overlapping windows). Every large t in the screen
  is of that kind.
- One cell survived both halves and the drop-best-5% test — EURUSDm momentum in the
  high-volatility tercile — but its block-bootstrap CI still includes zero and it amounts
  to ~8–12 independent windows. **That is a hypothesis, not an edge.**

W18 is therefore a build week: freeze at most two rule specs *before* testing, build a
rolling walk-forward validator, and let the gate decide. No live capital moves.
See `docs/V2_W18_PLAN.md`.

## What would reopen this

A different entry — not a different exit on this one — cleared on the same harness with:

- n ≥ 200 entries,
- mean net R > 0 with a 95% bootstrap CI excluding zero,
- **positive after dropping the best 5% of trades** (the test every arm above failed),
- a single parameter neighbourhood, not a lone spike in a grid.

The harness is reproducible: `research/v2_replay_2026_11_14/`.

## Operational state at close of 14 Nov

- Runner down. No `terminal64`, no `v2_unified_runner` python process.
- Last heartbeat 16:13: equity $3,488.81 vs balance $3,471.67, i.e. ~+$17.14 floating —
  one ETHUSDm position (ticket 2768887375) was open when the runner stopped. Market
  closed until Sun ~22:00 UTC; a broker-side SL still protects it.
- All changes uncommitted in the working tree. Backups:
  `config/v2_config.json.bak-2026-11-14-precabdrop` (before the symbol drops) and
  `config/v2_config.json.bak-2026-11-14-pretire` (before D15).

---

## D17 — the exit fix does not cover the path that manages live CAB positions

**Decided 2026-11-15.** Recorded as a defect, not fixed live.

`trade_manager.manage_open_positions()` dispatches magic `999555` to
`CABLegacyManager.manage_fluid_logic()` (`v2/execution/trade_manager.py:294-295`). That
manager closes on **OSI**: a *single*-bar H4 inversion
(`v2/execution/cab_legacy_manager.py:327-342`), plus **REAPER** (R <= -0.50 and the last
closed H4 bar against the position).

The 2-bar exit rule fixed on 14 Nov lives in `v2/bots/cab_bot.py:183` and only runs for
symbols present in the CAB config — which is now empty. **So the live management path for
CAB tickets still contains the rule that produced the measured pathology** (37 closes at
~4.00h, 0% WR, -$209.28). The 14 Nov fix is correct but out of scope for legacy tickets.

Why not fixed today: the market opens within hours, this path has no unit test, and the
exposure is 0.19% of equity. Changing live exit logic unvalidated, on a Sunday, is the wrong
trade. Fix in W18 with a known-answer test on synthetic bars (same shape as
`test_v2_cab_exit_rule.py`), then re-run the replay.

**Predicted effect at the first H4 close after open** (computed from the terminal's own
Friday bars, `research/alpha/predict_legacy_exits.py`):

| symbol | R now | OSI | REAPER |
|---|---|---|---|
| AUDNZDm (buy) | -0.04 | **FIRE** | - |
| USOILm (sell) | -0.03 | **FIRE** | - |
| GBPUSDm (sell) | +0.19 | - | - |
| USDJPYm (sell) | +0.19 | - | - |
| XAGUSDm (sell) | +0.14 | - | - |

i.e. two tickets are likely closed at roughly flat, three ride their SLs.

## D18 — runner is up, and it is management-only

Owner started the runner 2026-11-15 12:48 and reset the demo balance to **$100,000.00**.
Every entry switch is `false`, so it **cannot open anything**; it manages the 5 legacy
tickets and nothing else.

Do **not** turn switches off to "stop it managing" — `false` blocks entries only, and that
asymmetry is deliberate (the class of bug fixed in the previous session).

**Stop the runner once those 5 tickets are flat.** With no positions it makes no decisions
but still cycles every symbol roughly once a second, emitting `ENTRY BLOCKED` and growing
`logs/v2_unified_runner.log` (~44 MB and climbing) for no information.
