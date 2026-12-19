# Grid Broker Airbag SL (P0 robustness, 2026-12-13)

## What it is

Every Grid order (BASE and recovery legs) now sends a broker-side stop loss:

```
SL price = entry ± (GRID_BROKER_SL_R × entry risk distance)
GRID_BROKER_SL_R = 2.5
entry risk distance = ATR_MULT_SL × H4 ATR      (same leg as BASE sizing / risk_amount)
```

BUY uses `entry − 2.5R`, SELL uses `entry + 2.5R`. The ticket carries the stop,
so it survives a dead runner, a dead terminal link, or a gap.

## Why 2.5R and not 0.75R or 1.0R

The airbag is the **offline / gap fence only**. It is not a second D1 and not the
primary strategy stop. If it sat at −0.75R or −1.0R it would replace D1 and the
recovery band with a broker stop, and recovery would never get the chance to
trigger while Python is alive.

Room check from code inspection:

- D1 lone-BASE gate: **−0.75R** (software).
- Recovery band: first recovery step is 1.0 × H4 ATR adverse = **0.4R**;
  the addon entry is sized over that band.
- Airbag: **2.5R**, i.e. about **2.1R** of extra room beyond the recovery step.

2.5 is preferred over 2.0 because the recovery depth in R is not fully measured
from live samples. Bias toward "recovery still has room". If future evidence
shows a recovery adverse step regularly needs more than 2.5R, set
`GRID_BROKER_SL_R = max(2.5, documented_step_R + 0.5)` and record the value.

## Stacks

Online (runner alive):

```
entry → D1 −0.75R → recovery band → broker airbag 2.5R → equity fuse
```

Offline (runner or terminal dead):

```
entry → broker airbag 2.5R only
```

## Partial and trail

VWAP 50% partial and the trail stay in software and are unchanged. A partial
close is a closing deal; MT5 keeps the position's broker SL on the remainder and
no manage path strips it. The airbag remains on the ticket after a partial.

## Inv (inversion)

Inv entry sends already carry a broker SL at their own risk distance
(`ATR_MULT_SL × H4 ATR`, which is also the Inv R unit). There was no missing-SL
hole there, and changing that stop would double Inv's R and break its R maths.
**Grid-only airbag this pass; Inv untouched.**

## Non-goals

- Tightening the airbag to 0.75/1.0R (needs a new design freeze).
- Treating the airbag as a recovery edge or an expectancy claim.
- News flatten of open trades.
- Any change to `cab_multi_pair/`.
