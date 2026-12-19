# CAB Smart Recovery v1.2 — Monte Carlo study (RESEARCH ONLY)

Paired, event-level simulation of recovery management policies on historical
Grid BASE paths, plus block-bootstrap Monte Carlo on event outcomes. Outputs
tables and a short verdict for which rules may freeze into v1.2 design docs
(not code).

## Scope
- Lives under `cab/research/v12_mc/` only.
- Does NOT edit `strat_grid.py`, `config.py`, `main.py`, or any live trading code.
- No multi_pair / Super changes.

## Policies
- **S0** Control ≈ live: D1 -0.75R if lone BASE; opposite B if 4 consecutive M15 AGAINST after adverse step; basket exit at BE+costs; ADX>=35 full kill; no B-only trail.
- **S1** S0 + B protective lock.
- **S2** S0 + snap filter.
- **S3** S1+S2.
- **S4** S3 + at most one residual C (opposite).

## MC study pointer
See `out/summary.md`. Scrape-dominated; mean R | B <= 0 in sim; no code lock
from S1-S4 this cycle. Operator continues recovery as calibrated case lab, not
expectancy rewrite.

## Status
Research artifact archived. Full harness (`run_v12_mc.py`) and raw outputs
(`events.csv`, `bootstrap.csv`) are not present in this checkout; `summary.md`
retains the captured result (1,813 events, 11 symbols, 2025-03-01..2026-12-05,
N=5,000 bootstrap, seed 42).
