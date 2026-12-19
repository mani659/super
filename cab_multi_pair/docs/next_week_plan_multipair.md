# Next Week Plan — CAB Multi-Pair

**From:** 19 Dec 2026 (prior versions 6 Dec / 29 Nov kept below)
**Phase:** **Competition W6 retained + NEWS_BLOCK live** (week ~Dec 20–26 / through
next weekend close). No trading-constant change. The same paused/half-risk build
runs another week; NEWS_BLOCK entry-only stays live with operator-maintained
UTC windows. Week Dec 14–19 closed n=38 / **+$423.04** / 22W/16L; see
`cab_multi_pair/docs/week_Dec14_19_multipair_summary.md`.

## Week Dec 14–19 (just closed) — one line

n=38, net **+$423.04**, 22W / 16L, BE True **+$932.52** (20) / BE False **−$509.48**
(18); exits H1_STRUCT_BREACH 12 / BROKER_TP 11 / BROKER_SL 9 (**−$401.82**) /
OPP_H4_SIGNAL 6. Pause held (GBP/XAU = 0 closes). USOILm n=7 **+$81.68**,
USTECm n=5 **+$8.69**, EURGBPm n=3 **−$18.22** (all ×0.5). Full summary:
`docs/week_Dec14_19_multipair_summary.md`.

## Live build (retained, unchanged)

| Item | Setting |
|------|---------|
| Paused (no new entries) | **GBPUSDm, XAUUSDm** (unchanged since W1) |
| Half risk ×0.5 | **USOILm, USTECm, EURGBPm** (unchanged since W6) |
| Full risk | EURUSDm, USDJPYm, AUDNZDm, BTCUSDm, ETHUSDm, XAGUSDm |
| Signal / SL / BE / LOCK / vol-group | Unchanged |
| Spread gate / RISK_OFF filter / loss caps / magic | Unchanged |
| LTF flags | Log-only — no live filters |
| News entry block | **NEWS_BLOCK=on**, pad 45 min, operator UTC windows |
| CAB Smart Recovery / grid / D1 / airbag | **Not** copied |

Startup proof (must appear on restart):

```
[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5 | NEWS_BLOCK=on
```

`[PAUSE] <sym>` = suppressed entry on a paused pair; `[HALF_RISK] <sym>` =
multiplier applied at sizing; `[NEWS_BLOCK] <sym> skip` = suppressed entry inside a
padded UTC news window. Open tickets on paused/half-risk symbols stay fully managed.

## Success / watch

- POLICY line shows W6 + `NEWS_BLOCK=on` on restart.
- Inside a news window → zero new entries + `[NEWS_BLOCK]`; open tickets still
  managed (no flatten).
- Pause held: zero GBPUSDm / XAUUSDm closes.
- Half-risk cohort sizes tracked; `BE_False` / `BROKER_SL` $ watched.
- Operator fills/verifies `NEWS_BLOCK_WINDOWS_UTC` weekly from the official calendar.

## Non-goals this week

- Mid-week pause retune or new half-risk names
- Copying CAB Smart Recovery / D1 / CHOP_LOSS / airbag into this repo
- LTF live gates / fluid-ADX live
- News flatten of open positions
- Early-flatten live (V2 verdict stands)
- Re-enabling GBPUSDm / XAUUSDm
- Re-tuning / re-sizing / optimising on any single outlier
- Expectancy claims from one green week

## Kill rule (end of week only)

If a half-risk name still dominates `BE_False` in a red week (individually worse
than **−$150 BE_False**, or still the top-2 `BE_False` drag) → the owner takes a
**named full-pause decision at week close**. Not another re-size mid-week; no
automatic rule. Add no new pauses, half-risk names, or LTF live gates mid-week.

## Prior weeks

| week | closes | net | policy |
|---|---|---|---|
| W1 (17–23 Oct) | 36 | −$358.34 | GBP/XAU paused, USOIL ×0.5 |
| W2 (25 Oct–1 Nov) | 29 | +$434.95 | identical |
| W3 (2–7 Nov) | 25 | +$206.08 | identical |
| W4 (8–14 Nov) | 28 | +$935.18 | identical |
| W5 (15–21 Nov) | 21 | −$329.79 | identical |
| W6 (22–28 Nov) | 38 | −$257.02 | + USTEC/EURGBP ×0.5 (retained) |
| (30 Nov–5 Dec) | 42 | +$175.02 | W6 retained |
| (14–19 Dec) | 38 | **+$423.04** | W6 retained + NEWS_BLOCK live |

Alternating-sign policy noise under a near-identical configuration — not an edge
record. The retained week is another observation, not a verdict.
