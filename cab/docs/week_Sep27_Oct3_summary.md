# CAB Standalone — Week Summary: 27 Sep – 2 Oct 2026

**Account:** 262924445  
**Phase:** Post-gate replication (Cont OFF)

## Results (MT5 ground truth)

| Window | Closes | W/L | Net P&L |
|--------|--------|-----|---------|
| Prior formal sample (13–25 Sep) | 36 | 27/9 | +$4,224 |
| This week (27 Sep–2 Oct) | 27 | 18/9 | ≈ −$1,550 |

## Exit mix (harvest log, unique tickets)
- GRID_VWAP_TARGET n≈17 ≈ +$3,676 (still works when path resolves)
- HARD_STOP / loss-cap class n≈4 ≈ −$3,488
- GRID_KILL_ADX35 n≈4 ≈ −$1,462
- H1_STRUCT_INVALID (Inv) n=1 ≈ −$292

## Subtype / disasters
- GRID_BASE and GRID_ADDON both net negative this week (unlike Seg1–2 where ADDON carried $)
- USOIL BASE+ADDON HARD_STOP ≈ −$1,741
- GBP BASE+ADDON: layer-3 ADDON BLOCKED (basket risk >3% cap) → LOSS_CAP_SYMBOL ≈ −$1,747
- BTC BASE 0.38 + ADDON 0.40 → ADX kill ≈ −$980 (equal-lot problem on tape)
- ETH BASE+ADDON → ADX kill ≈ −$482
- EURGBP Inv H1 kill ≈ −$292

## MAE/MFE observation (multi-leg)
- On failed BTC/ETH ADX kills, ADDON showed substantial peak MFE while BASE showed deep MAE; exit rules did not flatten on recovery pulse — book closed large red
- Logged peaks are per-leg, not simultaneous basket equity — supports manage-loop gap, not automatic “cover always works”
- Clean BASE-only VWAP paths still printed often

## Interpretation
- Formal sample not cancelled by one red week, but path risk (equal lots + single VWAP + lagging ADX kill + caps) confirmed
- Cont remained OFF
- No code changes during the week

## Decision
- Next week: **continue current live code** (replication). No Theory1, no 0.01 BASE, no recovery sizing in production until named plan + demo gates.
