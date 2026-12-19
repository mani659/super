# CAB Standalone — P0 measurement week Dec 14–19 2026 (P0 robustness live)

**Status:** documentation / observation only. **No code, config, test, pause or risk change this pass.**
Zero edits under `cab_multi_pair/`, `cab/Super`, any `.py`, trading constants, or tests. This pass is docs only.

**Sources:** statement `ReportHistory-262924445` (CAB account 262924445, stamp ~2026.12.19 10:05) + production log (`cab_watcher_production`).
Window: close-time in `[2026-12-14, 2026-12-20)`. Log timestamps run `+3 h` ahead of statement server time; statement Positions row is the lifecycle total, Deals rows carry partial and remainder separately. Never quote statement-total deltas; never last-per-ID dedupe.

---

## 1. POLICY line proof (in window)

`P0 live from log 2026-12-13 22:27`:
```
[POLICY] … | CHOP_LOSS=0.75R | BROKER_SL=2.5R airbag | NEWS_BLOCK=on
```

Confirmed live this week:
- Grid broker airbag SL `2.5R` on new Grid entries — `[GRID BROKER_SL] … R_mult=2.5 airbag=1` (13 log lines in window).
- Statement SL present on 11/12 closed tickets (one early BTC close without SL on export — noted; not treated as failure of the live airbag).
- `[NEWS_BLOCK]` rule armed, fires: **0** this week.
- `GRID_CHOP_LOSS_075R` **0** | `GRID_KILL_ADX35` **0** | `GRID_BE_RECOVERY` **0** | recovery AGAINST B **0**.
- No 35 h unmanaged runner gap this week (restart loop held).

---

## 2. Scoreboard (statement-authoritative)

| metric | value |
|---|---|
| closed lifecycles (Dec 14–19) | **n = 12** |
| net USD | **+$1,907.97** |
| W / L | **12 W / 0 L** |
| dominant path | lone-BASE partial → trail |
| `GRID_CHOP_LOSS_075R` (D1) | **0** |
| `GRID_KILL_ADX35` | **0** |
| `GRID_BE_RECOVERY` | **0** |
| recovery AGAINST B opened | **0** |
| `[NEWS_BLOCK]` fires | **0** |
| unmanaged gap ≥ 35 h | **0** |
| open at log end (~19 Dec) | XAG + BTC BASE with airbag at entry — excluded from closed net |

By symbol (approx, statement-authoritative):

| symbol | approx net |
|---|---|
| EUR | +$622 |
| XAG | +$596 |
| BTC | +$314 |
| USOIL | +$192 |
| ETH | +$185 |

Net ≈ +$1,907.97 across n=12, all green. Largest single lifecycle well under outlier territory; edge not claimed.

---

## 3. Partial / trail note

`HARVESTED` log lines are often **partial-only $**; the statement Deals rows carry the partial and the remainder separately, and the Positions row is the lifecycle total. Statement = lifecycle authority. Several Dec 14–19 cycles show a partial log line whose matching remainder appears only on the statement; joining by ticket id (not dedupe by last-per-ID) is required to reconstruct lifecycles.

---

## 4. P0 checklist

| item | status |
|---|---|
| Airbag on tickets (broker SL at entry) | yes — 13 `[GRID BROKER_SL]` lines in window; statement SL on 11/12 closed tickets |
| Airbag acted as strategy stop | **no** — offline fence only; did not prove recovery |
| D1 quiet (`GRID_CHOP_LOSS_075R`) | **0 fires** |
| ADX quiet (`GRID_KILL_ADX35`) | **0 fires** |
| News block fires (`[NEWS_BLOCK]`) | **0** — rule armed, not exercised |
| No dead-runner gap (≥ 35 h unmanaged) | **0** this week |
| Open positions carry airbag at entry | yes — XAG + BTC BASE at log end |

---

## 5. Honest framing

- Scrape USP carried the week; **edge not claimed** (friendly path mix / full conversion).
- Airbag = offline fence only; did not act as strategy stop; did **not** prove recovery.
- Recovery lab still untested (CHOP / no AGAINST) — n multi-leg remains ~0 since v1.1.
- News block armed but not combat-tested this week.
- Outlier / non-evidence discipline stands.

---

## 6. Dual-book one-liner (placeholder)

multi_pair is **not** updated in this pass — separate owner pass. CAB standalone n=12 / +$1,907.97 / 12W0L this window; multi_pair numbers pending the operator's multipair week summary.

---

## 7. Decision

**Next week = same stack, no strategy change.** v1.1 + D1 + P0 robustness continues (BASE_RISK_FRAC=0.25, lone-BASE half@VWAP + trail, D1 0.75R, ADX ≥ 35, equity 2%, cap-fail; airbag 2.5R; NEWS_BLOCK on). Kill/change only at week close, operator after case review.
