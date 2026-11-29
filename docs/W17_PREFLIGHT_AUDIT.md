# W17 pre-flight audit — independent review

**Run:** 2026-11-07 (Sat) 14:10 local (11:10 UTC), before the W17 open.
**Reviewer stance:** independent — assume nothing in the docs, re-measure from the terminal,
the ledger and the launcher file. Every number below was read live during this audit.
**Re-runnable:** `venv\Scripts\python tools\preflight_w17.py` (read-only, places no orders).

---

## Verdict

**Operationally clean. Cleared to run W17 — with one risk finding the owner must decide on.**

| area | result |
|---|---|
| Launcher | **PASS** (two live parse bugs found and fixed during this audit) |
| Config | **PASS** |
| Account / login | **PASS** — 474228887 on the runner's terminal |
| Book hygiene | **PASS** — one magic, every position has an SL |
| Aggregate open risk | **FAIL — 5.37% of equity**, 3.5% of it in one silver position |
| Measurement basis | **PASS** — ledger parses, NP-1 row present |
| Code | **PASS** — 31 files compile |
| Repo hygiene | **PASS** — config gitignored |

---

## 1. The finding that matters: aggregate risk is 5.37%, not ~2%

Live at audit time, account 474228887, equity **$3,464.02**, 6 open positions, all magic 999555,
all with an SL:

| symbol | vol | floating | **SL risk $** | % of equity |
|---|---|---|---|---|
| XAGUSDm | 0.01 | +2.10 | **121.55** | **3.51%** |
| USOILm | 0.01 | −7.66 | **41.65** | **1.20%** |
| BTCUSDm | 0.01 | +1.16 | 7.74 | 0.22% |
| USDJPYm | 0.01 | −0.05 | 7.51 | 0.22% |
| AUDNZDm | 0.01 | −0.43 | 4.61 | 0.13% |
| ETHUSDm | 0.10 | +1.13 | 2.85 | 0.08% |
| **total** | | −3.75 | **185.91** | **5.37%** |

This is **structural, not a sizing bug.** Silver is $5.00 per 0.001 move per 0.01 lot, so a
$2.43 stop distance is $121 of risk at the *minimum possible lot*. No config value can lower it:
the position is already at `volume_min`. The only levers are a tighter stop, no XAG, or a larger
account — all strategy decisions, none of them mine to make during a measurement week.

**This corrects `OWNER_CONTEXT.md`, which said metals sit at "~1% per trade on min lot".** Measured:
XAG is 3.5%, USOIL 1.2%. The earlier figure was wrong by 3.5x on the single largest risk in the book.

## 2. The lot cap is not the constraint I documented

`v2/core/utils.py` computes `lot = min(lot, max_lot_demo_cap)` and **then** `lot = max(volume_min, lot)`.
Consequence, measured per symbol:

| symbol | `volume_min` | can the 0.05 cap bind? | risk at cap, ~15-pip FX stop |
|---|---|---|---|
| EURUSDm, GBPUSDm, EURGBPm | 0.01 | yes | ≈ $7.5 (0.22%) |
| USDJPYm, AUDNZDm | 0.01 | yes | ≈ $2–7 |
| **ETHUSDm** | **0.10** | **no — min lot is twice the cap** | n/a, always 0.10 |
| XAGUSDm, USOILm, XAUUSDm | 0.01 | yes, but stop distance dominates | $42–122 |

So D7 (cap 0.01 → 0.05) delivered roughly **5x position size on FX**, but it did **not** deliver the
"0.5% per trade" target — the cap still binds on FX at ~0.22%. W17 must be read as "FX ~5x bigger
than it was", not "everything is 0.5%". The plan's §2.1 acceptance values need reading with that
correction.

## 3. Launcher bugs found and fixed (this is why the console was unreadable)

Two genuine, live defects — both produced corrupted output in the window:

1. **A single non-ASCII byte** (one em-dash in a comment I had just added) desynchronised cmd's batch
   reader under `chcp 65001`, and it began **executing comment text as commands**
   (`'CONSOLE' is not recognized`, `'buffer' is not recognized`, the full `color` help screen).
   A `.bat` in this project must stay pure ASCII. Fixed; the file is now 0 non-ASCII, 91 CRLF lines.
2. **Pre-existing:** `echo [i] ... normally (errorlevel 0).` — the unescaped `)` closed the
   parenthesised block early, so cmd printed `. was unexpected at this time.` **This fired every time
   the bot was stopped**, i.e. exactly at the moment the owner closes the window. Fixed; the block
   now runs clean on both branches (verified for errorlevel 0 and 1).

Console appearance was also changed in the launcher: `color 0F` (bright white, was dim grey),
118x32 window (fits 1280x720 at a larger font), Consolas 18 px, a real window title, and console
lines clipped at 116 characters so the 500-character boot lines stop wrapping into a wall. The file
log is unchanged — clipping is console-formatter only.

**Not verified:** I cannot screenshot a native console window, so I have not *seen* the new look.
The launch path, the absence of parse errors and the settings were verified; the appearance is
verified only by construction.

## 4. Trap for any future script: `accounts.demo` points at the other terminal

`config/v2_config.json → accounts.demo` = `C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe`,
login **474167713**. The runner uses `...\MetaTrader 5 EXNESS - Copy (3)\terminal64.exe`, login
**474228887**. Two separate installs.

My first audit pass used `accounts.demo.mt5_path` and reported **account 474167713, balance $6,249,
5 positions, XAG risk $127.80** — a completely different book — and it *launched* the V1 terminal as
a side effect (closed again afterwards, verified). Any analysis script must take the path from
`run_v2_shadow.bat --mt5-path`, not from the config, and must assert `login == 474228887`.
Consider this the sibling of the stale-login note in `OWNER_CONTEXT.md` §6.

## 5. Verified clean (with the evidence)

- **Launcher:** venv interpreter pinned, single-instance guard present, no `pythonw`, no `start /B`,
  no scheduled task, no Startup entry. Only the bat starts anything.
- **Config:** `cab_max_lot_demo_cap` 0.05; **9** CAB symbols (BTCUSDm has no `cab_entry`);
  `cab_risk_percent` = 0.5 on all nine; SuperTrend off; CAB on; Ghost 201/202/204 off;
  `risk_guard.mode` = `log`.
- **Account:** 474228887 / Exness-MT5Trial15, balance $3,467.77, equity $3,464.02,
  margin level 2,263% (free margin $3,311).
- **Book:** 6 positions, **one magic** (999555), **zero positions without an SL**.
- **BTC:** an open BTCUSDm position exists despite the D6 cut. **Correct** — removing `cab_entry`
  blocks new entries only; open legs stay managed. Nothing to fix.
- **Ledger:** 225 rows, 2026-10-12 04:16 → 2026-11-06 10:05. By engine:
  CAB +268.39 (n=32), Ghost −22.07 (n=19), SuperTrend −127.07 (n=174); net **+119.25**.
  This week: 11 closes, **+28.00**.
- **Per-trade risk in ledger (`EntryRiskMoney`):** min **0.28**, median **2.56**, max **127.55** →
  a **456x** spread. (`OWNER_CONTEXT.md` said "$0.98 → $127.55, 130x" — corrected here.)
- **NP-1:** 7 rows, 7 valid, last run 2026-11-07 03:01:34, 6 legs, peak NAV 3,600.
  13 more valid days needed before the 2026-11-29 gate.
- **Code:** 31 files compile (runner, all of `v2/`, both `np1/` scripts).
- **Repo:** `config/v2_config.json` is gitignored. Changed: `run_v2_shadow.bat`,
  `v2_unified_runner.py` (tracked, modified), `np1/np1_daily.py` (untracked).

## 6. What this audit could NOT verify

1. **The first sized entry.** No CAB entry has been placed at the new cap yet; the session gate
   blocks 00–11 UTC, so the first is Monday 12:00 UTC. Everything about D7 above is arithmetic plus
   the live code path, not an observed fill.
2. **Console appearance** — see §3.
3. **Ledger completeness.** The runner is the only writer, so closes during downtime are missing.
   Coverage was not re-reconciled against broker deals in this pass.

## 7. Sign-off conditions for W17

- Run as planned: no parameter changes, no new symbols.
- On the first CAB fill Monday, check the **volume and the risk in dollars**, and compare against
  §2 above — if FX still fills at 0.01, D7 did not take effect and that is a stop-and-diagnose.
- **Decide on XAG's 3.5% single-position risk before adding exposure**, not during the week.
- Do not run any analysis script that takes its path from `accounts.demo` (§4).
