# w13-st-probe-3 SUMMARY — revealing *how* SuperTrend enters (FLIP vs CONTINUATION)

Task: classify each of the 632 `SuperTrend Bot v2.2` entries in the Aug 17 – Oct 16 2026 window as a
FLIP or a CONTINUATION by **replaying the bot's own signal code** on historically reconstructed M30 bars,
then measure whether the two entry types behave differently in outcome (whipsaw / MFE / P&L / timing).
**READ-ONLY.** No bot/config/process change, no restart, no `order_send`/trading call, no parameter or gate proposal.

All times are **UTC** (terminal/report basis).

---

## Method

- `st_engine.py` copies the signal code **verbatim** from `core/supertrend_bot.py`
  (sha256 `b0519e1d21f1…` == 2026-10-11 deployed snapshot): `calculate_supertrends` / `perform_clustering` /
  `check_volume_condition` / `generate_signal` / `_compute_efficiency_ratio`, plus a numpy re-implementation of
  the SuperTrend loop used for speed. `replay.py` asserts the numpy loop == the verbatim pandas loop
  (**equivalence max trend diff = 0, max output diff = 0.0**). No `SuperTrendBot` is instantiated, so the
  production logger / `logs/supertrend_*.log` is never opened by the probe.
- M30 history + a synthetic *forming* bar built from M1 (`research/w13_st_probe2/raw.pkl`) feed the engine.
- Two timing conventions were replayed and the more faithful selected:
  - **Variant A** — SuperTrend trend from the first ~30 s of the bar (faithful to the bot's per-bar cache), gate & close from the entry minute.
  - **Variant B** — everything from the entry minute.
- A signal is considered *reproduced* when the engine returns the same direction as the real trade at the entry minute.

## Step 2 — fidelity gate

| variant | reproduced | rate |
|---|---|---|
| **A (chosen)** | **547 / 632** | **86.6 %** |
| B | 543 / 632 | 85.9 % |

Best variant **≥ 85 % → the study is NOT labelled UNRELIABLE**. All 85 non-reproduced tickets are
CONTINUATION that did not fire at the entry minute (breakout high not exceeded) or were stopped by the volume
gate — **the engine never returned the opposite direction (0 opposite-direction cases)**. Weakest symbols:
USTECm 55 %, XAUUSDm 80 %. By era: pre_Sep23 85.3 %, Sep23-Oct3 89.2 %, Oct4+ 89.7 %.

**Effective-config confirmation.** Because `unified_runner.supertrend_thread` does *not* pass the factor /
KMeans / volume fields, the dataclass defaults apply. Re-running variant A with the per-symbol factors taken
from `config/config.json` reproduced only **463/632 = 73.3 %** (vs **86.6 %** with the defaults) — empirical
confirmation that the live bot used the **defaults** and that `config.json` ST-factor fields are dead config.

## Step 3/4 — FLIP vs CONTINUATION

Among the 547 reproduced trades: **CONTINUATION = 510, FLIP = 26, BOTH = 11**.
CONTINUATION is **BUY-only** (the `cur_trend == -1` sell branch is unreachable in the code); FLIP carries
both BUY (7) and SELL (19).

**Headline difference (weekly-block bootstrap, 2000 resamples):**

- mean R: FLIP −0.156 vs CONTINUATION −0.074 → diff **−0.082**, 95 % CI **[−0.195, +0.075]**
- mean $: FLIP −0.30 vs CONTINUATION −0.06 → diff **−0.24**, 95 % CI **[−2.75, +5.28]**
- Mann-Whitney U = 6607, z = −0.03, **p = 0.976**

→ **No statistically distinguishable outcome difference between FLIP and CONTINUATION.** Both are mildly
negative. The full type × era / × symbol / × session / × minutes-in-bar / × trend-age tables are in
`st_flip_vs_continuation.md`; no split is cherry-picked.

**Where trades lose (both types):** the dominant bleed remains the broker stop-out (probe 1/2), not the entry
branch — of reproduced trades, broker-SL/inferred exits are 10/26 FLIP and 219/510 CONTINUATION; DECAYING_TIMEOUT
makes up the rest (8 FLIP, 214 CONTINUATION). Whipsaw (price back through entry within 30 min of close):
**65 % FLIP vs 49 % CONTINUATION**. Original-vs-trailed stop split: FLIP 4/5, CONTINUATION 148/41.

## Step 5 — entry timing, extension, frequency

- **Timing (`st_entry_timing_extension.md`):** CONTINUATION enters *late* in the bar — 86 % in the last 15 min,
  median 22.6 min into the M30 bar; FLIP is spread out (median 13.6 min, 35 % in the first 5 min).
- **Extension at entry (ATR units from the ST line):** no monotonic relationship with outcome for either type
  (CONTINUATION quartile means −0.02 … −0.15 R); distance above the previous 3-bar extreme likewise flat.
- **Frequency (`st_signal_frequency.md`, bar-level proxy):** 481 FLIP + 1269 CONTINUATION = **1750 signals** vs
  **632 trades taken** (implied take-rate ≈ 36 %; the rest blocked by `max_positions=1`, the session gate and
  intra-bar repeats not counted here).

## Interpretation (no change proposed)

Reading the bot's own logic shows the 632 "ST entries" are **not one strategy**: ~93 % are BUY-only
CONTINUATION breakout add-ons, ~5 % are FLIPs (the only source of SELLs), and neither subtype is profitable
on its own in this window. The result is consistent with probe-1/probe-2: the loss lives in **what happens
after entry** (broker stop-outs, whipsaw), not in *which branch* produced the entry. **No parameter, gate,
config or code change is proposed.**

## Caveats / limits

- FLIP sample is small (n = 26) and trades are clustered (multiple entries per symbol/day); CIs are wide —
  the null result should be read as "not distinguishable", not "proven equal".
- Fidelity is 86.6 %, below 100 %: entry-minute bar-close vs live tick, volume-gate approximation
  (Σ M1 tick volume for the forming bar), and bar alignment account for the gap; all mismatches are
  non-firing, never wrong-direction.
- Frequency is a one-evaluation-per-closed-bar proxy; live re-checks every 30 s, so real signal counts are higher.
- K-Means in `perform_clustering` is seeded (`random_state=42, n_init=10`); no nondeterminism observed.

## Files produced (this folder)

`st_replay_fidelity.md`, `st_entry_types.csv` (632 rows), `st_flip_vs_continuation.md`,
`st_entry_timing_extension.md`, `st_signal_frequency.md`, plus scripts `st_engine.py`, `replay.py`,
`cfgtest.py`, `tables.py`, `timing_ext.py`, `freq.py`, and artefacts `st_replay_raw.csv`,
`prod_log_mtimes_before.txt`, `prod_log_mtimes_after.txt`.

## Compliance

- No production file was modified by this probe. All `logs/supertrend_*.log` were **append-only** during the run
  (size before → after grew; **0 shrink**; USTECm unchanged/stale since 2026-09-19). Any growth is the live bot's own.
- No trading call (`order_send`) and no MT5 mutation was issued; the engine only reads pandas/numpy frames.
- No credential was printed; `config.json` accounts block untouched.
