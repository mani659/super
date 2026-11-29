# W12 Cut Runbook — immediate cut procedure (R3 / R4)

**When:** end-of-W14 kill decision per R3, or equity < $6,000 at any time
before end of W14 per R4 (immediate, timetable void).

## Cut (hot — no restart)

1. `cab_enabled=false`
2. `ghost_grid 201/202/204=false`
3. `st_symbol_allowlist=["XAUUSDm","BTCUSDm"]`

All three are hot paths (no restart): switches reload per cycle for entries;
management of existing positions always continues.

## Never do this

Never remove symbols from config.json while positions are open: symbol
removal needs a restart to take effect and leaves open positions unmanaged
across the restart. Prefer the allowlist (entry gate only) for cuts.

## Verify the cut

- Heartbeat shows 5 threads alive, no entry arming on cut symbols/bots
  (no new GHOST probes, no new ST entries outside XAUUSDm/BTCUSDm, no new
  CAB entries).
- Positions listing: existing positions run to their managed close
  (PROTECTOR/HARVESTER/REAPER/OSI/IE paths untouched by the cut).

## Resulting state (R3 fallback)

ST on XAUUSDm + BTCUSDm only. Everything else entry-blocked, managed close.

---

## Amendment record

**AMENDMENT A1(d) resolved (owner, 2026-10-17).** The R4 cut procedure above is
**KEPT unchanged** (capital-preservation cut). This closes the A1(d) open owner
question; the runbook text is **not** amended. Append-only note — the procedure
above stands exactly as written. (The R3 "cut" fallback referenced in
docs/WEEK12_TRADING_PLAN.md §4 is separately REPLACED by AMENDMENT A1(c) — no
symbol cut / no switch-off on an R3 fail; only the R4 $6,000 breaker cut applies.)
