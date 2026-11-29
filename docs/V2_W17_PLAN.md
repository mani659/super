# V2 — W17 plan (2026-11-09 → 2026-11-13)

**Written:** 2026-11-07 (Sat), by the project owner. **Scope:** V2 only (`v2_unified_runner.py`,
`v2/`, account 474228887, `config/v2_config.json`). V1 / `cab/` / `cab_multi_pair/` untouched.
**Market:** closed. Reopens **Sun 2026-11-08 ~22:00 UTC**; first possible CAB entry **Mon 15:00 local
(12:00 UTC)** because the 00–11 UTC session gate is in force.

Companion: `docs/OWNER_CONTEXT.md` (constraints, decision log, start/stop procedure).

---

## 1. What W17 is for

W17 is the **first week the book trades at a measurable risk size**. That single fact decides the
plan: this week produces a P&L number that can finally be compared across symbols, and it must be
collected cleanly rather than optimised.

What changed going into it (all 2026-11-07, see `OWNER_CONTEXT.md` §3):

| id | change | why it matters to W17 |
|---|---|---|
| D6 | BTCUSDm out of the CAB book | removes the largest single-trade risk and an all-legs −$79/21t loser |
| D7 | `cab_max_lot_demo_cap` 0.01 → 0.05; `cab_risk_percent` 1.0 → 0.5 for every CAB symbol | per-trade risk moves from a $0.98–$127.55 spread to a ~0.5% target (~$5–33) |
| D8 | bat pins the venv interpreter | removes the "wrong python" class of silent failure |
| D10 | NP-1 snapshot moved inside the runner; detached daemons killed | the console is now the only thing that runs |

**W16 baseline (Nov 2–6):** 12 closes, net **+$27.98**, 6W/6L, PF 1.51. Friday was cut short by the
MT5 death at 11:09 UTC, so W16 is a partial week — do not compare it to W17 total P&L.

---

## 2. Protocol: no parameter changes. Measure the sizing.

Nothing is tuned during W17. No symbol added or removed, no session gate change, no risk_guard
enforcement, no early flatten, no CAB BUY/SELL split. The switches stay: CAB on, SuperTrend off,
Ghost 201/202/204 off.

### 2.1 The one thing that must be checked (new, unverified)

D7 has **not produced a live entry yet**. The first CAB fill is the acceptance test for the change.
On the first entry of the week, confirm in `logs/v2_risk_guard.csv` / the runner log:

- volume is above `0.01` for FX and indices (i.e. the cap is no longer the binding constraint),
- the risk actually taken is **~$5–20** for FX/indices and **~$25–35** for XAG/XAU/USOIL,
- `risk_guard` did not silently veto it (`mode=log` must not have moved to `enforce`).

If FX still fills at `0.01`, D7 did not take effect — stop and diagnose before the week is read.
Expected shape: at 0.5% of ~$3,465, FX should be ≈ 0.15–0.30 lots, indices slightly less.

### 2.2 Daily (2 minutes, after the 12:00 entry window)

- `grep "Runner Heartbeat" logs/v2_unified_runner.log | tail -2` — heartbeat present, equity sane.
- No `ERROR` / `CRITICAL` lines since the previous check; no `CIRCUIT_BREAKER`.
- `NP1_HOOK` line present once per day (`grep NP1_HOOK logs/v2_unified_runner.log`).
- Open positions count and total floating risk — **sum of (entry−SL)×volume across all 6 legs** should
  land under ~2% of equity. This is the number D7 was supposed to fix; watch it.

### 2.3 Weekly close (Fri 2026-11-13)

Follow `OWNER_CONTEXT.md` §9. Flat the book first if possible, then close the console. Any position
left open is unmanaged over the weekend and its exit will not reach the ledger.

Then produce the week read:

| metric | source | note |
|---|---|---|
| closed trades, net, WR, PF | `logs/v2_exit_ledger.csv`, closes in window | must reconcile with the terminal's statement |
| **per-trade risk distribution** | same, `risk_usd` per trade | the actual purpose of W17 — report min/median/max |
| CAB H4_INVERSION | same, engine column | n will still be ~11 |
| XAG share of profit | same | if 2 trades are again >50% of net, say so |
| ledger coverage | closes in ledger vs terminal | the runner is the only writer; a gap = downtime |

---

## 3. Decision gates (do not act before these)

| item | gate | status |
|---|---|---|
| NP-1 Phase-0 shadow | **2026-11-29**, Gate A — reject only | 7/28 days; NAV −1.34%, tracking a reject |
| CAB H4_INVERSION edge | ~60 closed trades | **n=32** now; 62% of profit from 2 XAG wins |
| Per-symbol CAB trims | n≈15 per symbol | EURGBP (−$2.27) far too thin |
| CAB BUY/SELL split | n≈40 per side | SELL n=18 vs BUY n=14 — no |
| `risk_guard.mode` → enforce | never, without a re-quote of XAG | would veto the profitable trades |
| Early flatten | **closed** — counterfactual delta −$25.66, sign flips | do not reopen |
| ADX live filter | **closed** — non-monotone bins, rule #1 | do not reopen |

---

## 4. Known risks carried into W17

1. **Nothing restarts a stopped runner** (D10, by owner rule). If MT5 dies, the book is unmanaged
   until the console is relaunched. Check the heartbeat is alive before stepping away.
2. **Metals/oil sit at `volume_min` 0.01**, which is ~1% per trade on this account — roughly double
   the 0.5% target. They are exempt by design; the concentration is real and accepted for now.
3. **Ledger gap on any downtime.** Two Wednesdays of runner-down would silently understate P&L.
4. **CAB edge is thin.** 32 trades, two outliers. W17 adds ~11 trades; that is not enough to confirm
   anything, which is why the plan measures instead of tunes.

---

## 5. Not doing this week

- No new strategy, no re-enabling SuperTrend or Ghost.
- No BTCUSDm re-entry.
- No change to the CAB session gate or the 11-trade/week frequency — it is by design.
- No watchdog, scheduler or background service of any kind (D10 / `OWNER_CONTEXT.md` §1.5).
- No edits to the frozen NP-1 pre-registration.
