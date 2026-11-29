# V2 — W15 plan and decay finding

**Written:** 2026-10-24 (UTC). **Author:** V2 technical owner.
**Scope:** V2 only (`v2_unified_runner.py`, `v2/`, account 474228887). V1 untouched.
**Market:** closed. W15 opens **Sun 2026-10-25 ~21:00 UTC**; it is the week
2026-10-26..2026-10-30 for close-based accounting.

---

## 1. The decay question, answered

The week's DECAYING_TIMEOUT cohort looked like the one profitable part of the ST book
(+$37.47, +$1.10/trade, 50% WR, against −$2.12/trade for every other ST close). It is
not. Full evidence in [DECAY_PROBE.md](../research/v2_decay/DECAY_PROBE.md).

| test | result | reads as |
|---|---|---|
| 95% CI on mean net/trade | **[−0.54, +2.87]** | includes zero |
| net excluding top-3 | **+$0.034/trade** | the profit is 3 trades |
| hold instead of exit (same 34) | delta **−0.14R, t = −0.86** | coin flip |
| tolerance 2 / 3 (via +30 m / +1 h MTM) | **+0.04R / −0.08R** | coin flip |
| side mix | **33 BUY / 1 SELL** | one-sided sample |

The exit is not useless — 13 of the 34 were about to hit the original stop and the
exit saved ~0.92R on each — but it gave back ~0.34R on the 21 that kept running, and
the two cancel. **It is a well-behaved exit sitting inside noise, not a profit engine.**

## 2. The finding that matters more

| ST closes, W14 | n | net | mean | WR |
|---|---|---|---|---|
| reached decay, exited by timeout | 34 | +37.47 | +1.102 | 50.0% |
| never reached decay → broker stop (24) / DEAD (1) | 25 | **−53.10** | **−2.124** | **4.0%** |
| total | 59 | −15.63 | −0.265 | — |

`decaying_tolerance_bars` only touches the first row. The second row is where the
week's loss was made, and no decay setting can reach it. **Tuning the decay parameter
is not the work for W15.**

## 3. Shipped today (code, verified)

**`decaying_tolerance_bars` was inert on both books.** `config/config.json` has said
`3` for XAUUSDm and BTCUSDm since Sep 23; V1 got 3 from its dataclass default and V2
got 1 from its own, and neither runner ever read the config key. The "V1 tol=3 vs V2
tol=1" line in the V2 review was two defaults colliding, not a configured choice.

Change (one file, `v2_unified_runner.py`):

- `st_decaying_tolerance_bars` is now read per symbol, defaulting to the dataclass
  value. `st_` prefix for the same reason as `st_sl_multiplier`: binding the shared
  key would change V1's semantics too.
- `ST_CONFIG_EFFECTIVE` now logs `decay_tol=`, so the value is auditable per startup
  instead of being invisible.

**Behaviour is unchanged**: no config sets `st_decaying_tolerance_bars`, so every
symbol still runs 1. Verified: `py_compile` clean, log line well-formed, and the key
absent from `config/config.json`.

The point of the change is that the parameter becomes *real and observable*. It is not
a behaviour change and must not be described as one.

## 4. W15 protocol

**No parameter changes. Measure.**

1. **Confirm V2 is still alive at the Sunday open.** It is running now — relaunched
   **2026-10-24 19:55:04 UTC** — and cycling cleanly with no ERROR/WARNING lines, so
   nothing needs starting. The check at the open is one line per symbol:
   `ST_CONFIG_EFFECTIVE ... decay_tol=1`. That line is emitted only at startup and is
   already in the rotated segment (`.1`) for the current process, because it still runs
   the pre-change build — `decay_tol=` appears only after the next restart.
2. **Re-run the decay probe weekly** — it takes one command and reads only the ledger
   plus logs:
   ```
   python research/v2_w14/probe_decay.py --from 2026-10-26 --to 2026-10-31
   ```
   (`--to` is exclusive, so this window is closes 26–30 Oct.) It reads the price path
   from the **V1** `logs/supertrend_*.log` series on a proven +3 h correction, so it
   depends on V1 continuing to run; if V1 is retired, the price source has to move to
   M30 history from the terminal before this routine can continue.
3. **Pool W14 + W15** decay closes before any decision (n≈34 → ≈68).

### Pre-registered decision rule (W16 review, 2026-11-02)

Raise `st_decaying_tolerance_bars` above 1 for a symbol **only if all three hold** on
the pooled W14+W15 sample:

- pooled n ≥ 60 decay closes;
- mean delta (hold +1 h MTM − realized) ≥ **+0.20R** with a 95% CI excluding 0;
- the cohort's net stays positive with top-3 removed.

Otherwise the parameter stays at 1 and the item closes. On the current evidence
neither trigger fires: the tolerance-2 estimate is **+0.04R (t = 0.42)** and the
tolerance-3 estimate **−0.08R (t = −0.76)** — opposite signs, both noise.

### Why not just A/B it

To detect a 0.3R difference at sd 0.9 with 80% power needs **~141 trades per arm**.
The whole book produces ~34 decay closes a week, so a pooled randomised A/B is ~8
weeks; a per-symbol A/B (USOILm, the largest at 9/week) is ~15 weeks per arm. At this
trade rate the parameter is not resolvable in a reasonable horizon, which is itself a
reason to stop treating it as a lever.

## 5. Prerequisites that will otherwise invalidate W15

These are measurement integrity items, not features:

- **Log retention is 6 × 5 MiB ≈ 1 h per segment, ≈ 5.5–6.5 h total**
  (`RotatingFileHandler(maxBytes=5*1024*1024, backupCount=5)`). Measured today: the
  five rotated segments start at 06:02, 07:07, 08:12, 09:16, 23:06 — ~65 min each.
  The 22:55 startup's `ST_CONFIG_EFFECTIVE` lines are already in `.1`, not in the live
  file, so reading them means reading the right segment. Last week's runner log did
  not survive at all, so C5 clock integrity could not be checked, and by the
  protocol's own rule a window whose clock cannot be checked does not count.
  Retention must exceed one day before W15 is auditable.
- **`v2_exit_ledger.csv` recorded 2 of 77 CAB closes last week** — ST 59/59 and Ghost
  6/6 were complete. Any CAB conclusion drawn from the ledger alone is wrong, and the
  decay probe below is only sound because ST coverage happened to be total.
- **No V2 equity series.** drawdown/cost statements for V2 are currently inferred from
  the HTML, not measured.

## 6. Not doing this week

- No tolerance change (§4 rule).
- No stop/TP change: the 25-trade −$53.10 cohort is an entry-quality and stop-distance
  question, and one week of 25 trades cannot size it.
- Nothing on V1. W14 close is delivered and closed.

---

*Recorded, not actioned: the decay exit's hold-time footprint (74% at 0.95–1.30 h) is
the signature of tolerance=1 on M30 — the setting that was actually in force
everywhere, including gold and BTC where the config file claimed 3.*
