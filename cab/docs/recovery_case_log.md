# CAB Recovery Case Log (living — recovery / adverse cases only)

**Purpose:** record **recovery / adverse cases only** (not scrape wins). Cases feed
the **recovery model only** — never the USP (BASE + scrape: VWAP half partial +
trail, D1). Recovery is a separate lab (damage control / repair), not an
expectancy product.

**Columns per case:** date, symbol, ticket(s), BASE dir, path class (slow chop vs
snap), D1 fired Y/N, B opened Y/N, exit tags, $ and R, what we learn,
**calibration status** (observe / candidate rule / rejected / deferred).

---

## Seed cases

### Case 1 — Oil pre-D1 ADX kill (class: slow chop, no snap)
- **Date:** week Nov 22–28 2026
- **Symbol:** USOILm
- **Ticket(s):** (oil GRID_KILL_ADX35)
- **BASE dir:** sell
- **Path class:** slow chop (peak MFE only ~0.21R; no snap displacement)
- **D1 fired:** N (pre-D1 week)
- **B opened:** N
- **Exit tags:** `GRID_KILL_ADX35`
- **$ / R:** −$1,128 / −1.69R
- **What we learn:** slow-chop tail is the D1 target; an early MFE-BE/trail arm
  would NOT have armed (peak MFE 0.21R). D1 −0.75R converts this into a bounded
  −0.75R loss.
- **Calibration status:** observe → D1 now live (candidate rule adopted via D1
  freeze, not via this log).

### Case 2 — EUR D1 fire (Nov 30–Dec 5)
- **Date:** ~29 Nov 2026
- **Symbol:** EURUSDm
- **Ticket(s):** `#2315165398`
- **BASE dir:** (lone BASE)
- **Path class:** slow chop
- **D1 fired:** Y
- **B opened:** N
- **Exit tags:** `GRID_CHOP_LOSS_075R`
- **$ / R:** ≈ −$640 (10018 delay on EUR)
- **What we learn:** D1 converts a slow-chop lone BASE into a bounded loss;
  EUR close carried the 10018 delay.
- **Calibration status:** observe (D1 pass).

### Case 3 — USOIL D1 fire (Nov 30–Dec 5)
- **Date:** week Nov 30–Dec 5 2026
- **Symbol:** USOILm
- **Ticket(s):** `#2332720174`
- **BASE dir:** (lone BASE)
- **Path class:** slow chop
- **D1 fired:** Y
- **B opened:** N
- **Exit tags:** `GRID_CHOP_LOSS_075R`
- **$ / R:** −0.76R / −$521.64
- **What we learn:** D1 fires at −0.76R on a lone BASE; mechanism pass.
- **Calibration status:** observe (D1 pass).

### Case 4 — ETH D1 fire (Nov 30–Dec 5)
- **Date:** week Nov 30–Dec 5 2026
- **Symbol:** ETHUSDm
- **Ticket(s):** `#2337778705`
- **BASE dir:** (lone BASE)
- **Path class:** slow chop
- **D1 fired:** Y
- **B opened:** N
- **Exit tags:** `GRID_CHOP_LOSS_075R`
- **$ / R:** −0.76R / −$523.47
- **What we learn:** D1 fires at −0.76R on a lone BASE; mechanism pass.
- **Calibration status:** observe (D1 pass).

### Case 5 — AUDNZD first MIXED (Nov 30–Dec 5)
- **Date:** week Nov 30–Dec 5 2026
- **Symbol:** AUDNZDm
- **Ticket(s):** (basket)
- **BASE dir:** (BASE + recovery B)
- **Path class:** mixed (AGAINST B opened)
- **D1 fired:** N (recovery book; gate does not apply)
- **B opened:** Y
- **Exit tags:** `GRID_BE_RECOVERY`
- **$ / R:** ≈ −$731 + ≈ +$737 → ~flat BE+costs
- **What we learn:** first live `GRID_BE_RECOVERY` sample (n=1); recovery leg
  repaired the hole to ~BE+costs. Do not generalise.
- **Calibration status:** observe (n=1; more samples needed).

### Case 6 — USOIL `#2403116394`: unmanaged gap (P0 driver)
- **Date:** week of 2026-12-06 (P0 review 2026-12-13)
- **Symbol:** USOILm
- **Ticket(s):** `#2403116394`
- **BASE dir:** (lone BASE at gap start)
- **Path class:** unmanaged — **~35 h with no runner** (PC / process gap)
- **D1 fired:** N — the runner was dead, so no software exit could run
- **B opened:** N
- **Exit tags:** manual close
- **$ / R:** ≈ **+$845** — lucky, not evidence
- **Defect:** the Grid order carried **no broker SL** (`sl = 0.0`) and the runner
  was dead. Nothing bounded the open risk for ~35 h; the position survived and
  closed green by luck, not by design.
- **Control:** multi_pair kept trading with its `BROKER_SL` through the same
  window, with no CAB code change to multi_pair. That contrast is the case.
- **Fix this pass (CAB only):** Grid BASE and recovery legs now send a broker
  airbag SL at **2.5R** (`GRID_BROKER_SL_R`), plus the restart loop and the news
  entry block. See `docs/grid_broker_sl_airbag.md`.
- **Calibration status:** deferred (robustness fix, not a recovery edge).

### Case 7 — multi_pair news SL cluster (Dec 9–10)
- **Date:** 2026-12-09 / 10
- **Book:** multi_pair (control only — no CAB code change to multi_pair)
- **What happened:** several stop-outs in one news window.
- **Shared product rule:** **no new entries on news.** CAB implements the entry
  block only in this pass; open risk into news remains (honest scope).
- **Calibration status:** observe for multi_pair; CAB rule adopted as P0
  robustness.

---

## Airbag SL is not a recovery edge

The broker airbag SL is an **offline / gap fence only**. It is not a second D1,
not the primary strategy stop, and not a recovery improvement. Recovery is still
a calibrated case lab (range / zone theory later, v1.2 design-only). No
expectancy claim is made from this pass.

---

## Rules of this log

- Recovery / adverse cases only — no scrape wins.
- Cases feed the **recovery model only**, never USP (entry, partial, trail, D1).
- Each distinct failure/success mode is logged; only after careful calibration
  may a case be **added to the recovery model** in a future design freeze — never
  rushed mid-week, never folded into BASE/scrape rules.
- Calibration status values: `observe` / `candidate rule` / `rejected` / `deferred`.

## Week Dec 14–19 2026 — no new adverse cases

- **Date:** week Dec 14–19 2026 (P0 measurement week, docs only).
- **Book:** CAB standalone; statement-authoritative n=12, +$1,907.97, 12W/0L.
- **New cases this week:** none. `GRID_CHOP_LOSS_075R` 0, `GRID_KILL_ADX35` 0,
  `GRID_BE_RECOVERY` 0, recovery AGAINST B 0, `[NEWS_BLOCK]` 0, no unmanaged
  gap ≥ 35 h. Scrape-only week (lone-BASE partial → trail dominant).
- **Airbag:** live at 2.5R on new Grid entries; offline fence only, no hits
  requiring a case. Not a recovery edge.
- **Calibration status:** n/a — no adverse seed this week; log kept current so
  it does not look stale.
