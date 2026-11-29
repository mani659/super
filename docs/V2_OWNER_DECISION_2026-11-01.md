# V2 owner decision — 2026-11-01 (before the W45 open)

**Authority:** V2 technical owner. V2 detached from V1 by instruction on this date.
**Evidence base:** [research/v2_ownership/V2_CONTEXT.md](../research/v2_ownership/V2_CONTEXT.md)
(3,951 closed positions, fresh export 2026-11-01 12:26).
**Pre-registration for the new track:** [research/prereg/PREREG_NP1_SHADOW.md](../research/prereg/PREREG_NP1_SHADOW.md).

---

## Decisions

### D1 — V2 owns its config file. Detached from V1, permanently.

`v2_unified_runner.py` read `config/config.json` — the same file V1 reads. A switch flipped for
V2 therefore stopped V1, and neither book could be operated independently. Both the boot config
and `SWITCHES_CONFIG_PATH` now resolve to **`config/v2_config.json`** (env override
`V2_CONFIG_PATH`), with a logged warning and fallback to the shared file only if the V2 copy is
missing.

The V2 file is a byte-identical copy apart from the switch block. `config/config.json` is
untouched: V1 still boots with SuperTrend on, CAB on, 204 on.

### D2 — V2 stops trading SuperTrend entries.

`supertrend_enabled: false` **in V2 only**.

| evidence | number |
|---|---|
| post-T0 result | **−$353.99 on 279 closes, t = −3.61**, CI [−1.96, −0.58] |
| entry information (pre-registered placebo) | real mean −0.1592 R at the **0.9th percentile** of 2,000 matched random-entry sets |
| trigger vs trend-state placebo | **5.5th percentile** — no value beyond "being in an uptrend" |
| exit geometry | average winner **+0.17 R**, average loser **−0.82 R**; 5×ATR TP fires 7 times in 516 |
| concentration | 84% of the post-T0 loss is **39 metal trades**, forced to 0.47–0.7% risk by the min-lot floor |

Open positions are still managed — the switch blocks new entries only, which is its documented
scope. No ST position was open at the time of the change (last ST close 2026-10-31 16:00). The
**8 open positions on the account are all CAB_INV_V2** (opened Fri 2026-10-30 16:00/20:00, floating
−$24.83); they carry their broker SL and are unaffected by these switches.

This is not a parameter decision and must not be reversed by tuning: the two lever candidates were
tested and closed. `decaying_tolerance_bars` stays at 1 (pooled W14+W15 test: delta at +1 h is
**−0.146 R**, wrong sign against the +0.20 R requirement; cohort ex-top-3 −$2.38).

### D3 — Ghost 204 stops trading.

`ghost_grid.204: false` **in V2 only**. 61 closes, −$53.79 all-time, **t = −2.50**; post-T0 −$20.92
on 29. 201 and 202 were already off. With this, V2's live book is CAB only.

Ghost_REV stays off: 2,080 closes, **−$838.38**, t = −4.49, last close 2026-10-02.

### D4 — CAB keeps running, unchanged.

CAB is the only bot with no measured negative edge: post-T0 **+$17.71 on 362**, t = 0.08. It is
the live control and the only source of V2's remaining trade telemetry. Its scheduled-close
cohort (206 closes, −$447.71) versus its trailing-stop cohort (31 closes, **+$446.72**, 84% WR)
is the open structural question; it is **not** being changed before it is defined and tested.

### D5 — NP-1 shadow: accounting fixed, series restarted, gate frozen.

The first shadow (Oct 17–Nov 1, "+$163.51") was not usable:

1. legs whose score left the active set were **skipped, never closed** — their P&L vanished;
2. **no spread, no swap** was charged;
3. it sized off whichever account the terminal was logged into (**V1's** $6,251, not V2's).

Fixed in `np1/book.py` (new) and `np1/np1_shadow.py` (rewritten):

- every leg is OPEN or CLOSED and is closed at a price when it leaves the target;
- one-way spread charged on open and close, swap accrued daily per leg;
- **NAV series** written per run (`logs/np1_shadow.csv`) plus a full **legs ledger**
  (`logs/np1_legs.csv`) so every dollar is traceable to an event;
- sizing equity **pinned at $3,600**; per-symbol 1% and portfolio 3% heat caps now enforced in
  code, not assumed;
- weekly rebalance actually implemented (the old build re-derived the target daily and would
  have churned every instrument every day);
- `valid` column = same trading server, so contaminated rows can be excluded.

The old series is archived as `logs/np1_shadow_v0_buggy.csv` / `logs/np1_state_v0_buggy.json`
and is **void** in both directions.

Cost reality the new model exposes on day 1: **$3.83 of spread** to open 6 legs on a $3,600 book,
≈0.11% per rebalance round trip. Any slow strategy has to clear that. Swap on the FX legs is
−$1.60…−$5.80 per day per lot for longs (AUDNZD short −$5.35/day/lot).

---

## What changed on disk

| file | change |
|---|---|
| `config/v2_config.json` | **new** — V2's own config; ST off, CAB on, 204 off |
| `v2_unified_runner.py` | config path resolution (2 places), `CONFIG \| v2=… detached_from_v1=` log line |
| `np1/book.py` | **new** — pure accounting, with a selftest |
| `np1/np1_shadow.py` | rewritten accounting / costs / NAV / weekly rebalance / caps |
| `config/new_plan_np1.json` | `sizing_equity_usd`, `expected_server`, `costs`, `outputs.legs_csv` |
| `.gitignore` | `config/v2_config.json` (local-only, like the V1 file) |
| `research/prereg/PREREG_NP1_SHADOW.md` | **new** — frozen gate, hashes in `.sha256` |

**Not changed:** `config/config.json` (V1), V1 code of any kind, `v2/bots/*` (no strategy code
touched), any position, any order.

## Verification

- `py_compile` clean on `v2_unified_runner.py`, `np1/np1_shadow.py`, `np1/book.py`, `np1_daily.py`.
- `np1/book.py` selftest: open/close, spread, swap, and the "leg leaves the active set" case,
  with hand-checked arithmetic (`nav=1019.10`, `realized=19.10`, and the −100.42 case).
- End-to-end shadow driven against a stub MT5 with controlled prices: run 1 opens 3 legs and pays
  only entry spread; run 2 with prices **+3% / −3%** closes and reopens, realised P&L matching
  `lots × Δpx × usd_pp` to the cent; a non-rebalance day writes **0 trades** and unchanged NAV;
  a server mismatch writes `valid=0`.
- Live first run 2026-11-01 13:02:20: `login=474167713, server=Exness-MT5Trial15, valid=1`,
  NAV $3,596.17, 6 legs, $3.83 spread. The terminal was on the **V1** login — recorded, and
  harmless because the book is sized on pinned equity from the same feed.
- V1 switches re-read after the change: ST on, CAB on, 201/202 off, 204 **on** — unchanged.
- One duplicate NP-1 daemon pair removed (venv redirector + base interpreter are one process);
  a single daemon (pid 6452) is running and wrote a fresh state.

## Rollback

- Restore SuperTrend: set `supertrend_enabled: true` in `config/v2_config.json` (no restart).
- Restore Ghost 204: set `ghost_grid.204: true` (no restart).
- Undo the config detach: set `V2_CONFIG_PATH=config/config.json` in the environment.
- Undo the shadow: `enabled_shadow: false` in `config/new_plan_np1.json`.

## State at handover

- **The V2 runner was restarted 2026-11-01 13:16:22 UTC** (pid 21708) on V2's own terminal
  (`EXTERNAL - Copy (3)`), account 474228887, balance $3,616.06. Boot evidence:
  [w45_boot_evidence.txt](../research/v2_ownership/w45_boot_evidence.txt). Do **not** start a
  second copy — two runners double-manage the same magics.
- Boot confirmed: `CONFIG | v2=config/v2_config.json | detached_from_v1=True`, 0 errors, and
  every ST cycle now logs `ENTRY BLOCKED | <symbol> | supertrend_enabled=false` while still
  cycling (management retained). `ST_CONFIG_EFFECTIVE ... decay_tol=1` is logged for all 10
  symbols, so that parameter is finally observable per boot.
- The NP-1 daemon is running (one instance, pid 6452) and now points at V2's terminal.
- V2 equity $3,591.23 / balance $3,616.06 as of the 12:26 export.

## Next review

- **2026-11-29** — Gate A on NP-1 (rejection screen only).
- **Weekly, with W45 close** — ST is off, so the ST decay probe has nothing to read; the weekly
  item becomes CAB's scheduled-close vs trailing-stop cohort, which is the only live mechanism
  left worth defining.
- Instrumentation still outstanding: runner log retains 23 h, and `v2_exit_ledger.csv` overwrites
  every exit reason with `TP/SL/BE_SCRATCH` from realised R. Neither blocks today's decisions,
  both block any forensic review of a future incident.
