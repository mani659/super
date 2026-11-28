# CAB Standalone — Week Summary: 4–9 Oct 2026

**Account:** 262924445
**Phase:** Post-gate replication (Cont OFF) — status quo Inv + Grid

## Results (MT5 ground truth)

| Window | Closes | W/L | Net P&L |
|--------|--------|-----|---------|
| Formal sample (13–25 Sep) | 36 | 27/9 | +$4,224 |
| Prior week (27 Sep–2 Oct) | 27 | 18/9 | ≈ −$1,550 |
| This week (4–9 Oct) | 25 | 21/4 | ≈ +$1,364 |
| Rough post-gate total (13 Sep–9 Oct) | — | — | ≈ +$4.0k |

## Exit mix (harvest, unique tickets)
- GRID_VWAP_TARGET n≈21 ≈ +$3,547
- HARD_STOP / LOSS_CAP_SYMBOL n=2 ≈ −$1,703 (AUDNZD BASE+ADDON flatten at 2% symbol cap)
- GRID_KILL_ADX35 n=1 ≈ −$492 (USDJPY single-leg)

## Subtype
- GRID_BASE ≈ +$751
- GRID_ADDON ≈ +$601 (addons helped when baskets resolved to VWAP)

## Path structure
- Closed baskets ≈20: BASE-only ≈15 (~75%), with ADDON ≈5 (~25%)
- BASE-only → VWAP ≈14/15 (~93%)
- With-ADDON → VWAP ≈4/5 (~80%)
- Fewer multi-leg books than the prior red week; VWAP-dominant path mix

## Notable events
- AUDNZD loss-cap: floating hit symbol 2% → flatten 2 legs ≈ −$1,703 (same structural multi-leg stress as prior GBP/USOIL disasters)
- USDJPY ADX>35 kill on single BASE ≈ −$492 (lagging kill still taxes)
- Earlier USDJPY BASE+ADDON basket roughly flat/small green (BASE −$145 + ADDON +$176)
- GBP/ETH/USOIL/EUR/XAG/BTC: multiple clean VWAP scrapes

## Interpretation
- Replication week recovered after −$1.55k week; same engine, friendlier path mix
- Formal sample not invalidated; post-gate arc still net green ≈ +$4k
- Path risk unchanged: equal-lot multi-leg + loss-cap / ADX kill still the left tail
- Cont remained OFF; no live grid refactor, no Theory1, no reverse H4
- Reverse inversion offline (5 Oct research) remains REJECTED — not part of live plan

## Decision
- Next week: **continue current live code** (status quo). No a/b/c ladder, no 0.01 BASE, no recovery sizing, no reverse in production.
