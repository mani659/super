# Competition Week 1 — CAB Multi-Pair Policy Change

**Deployed:** 17 Oct 2026
**Scope:** `cab_multi_pair` only. The single-pair `cab` bot and `cab_super` are untouched.
**Type:** Universe + risk policy. **Zero** entry-signal, BE/LOCK, magic or loss-cap changes.

---

## 1. Thesis (why this, not a rewrite)

Post-gate is only ≈ **+$295** after two green weeks. The process is still:

> **BE_Hit True pays · BE_Hit False / BROKER_SL bleeds.**

The first competition move is policy + risk, not a new signal religion and not LTF.
Same lesson as the standalone bot's pair cut: **remove or shrink the names that tax
the book** while the platform keeps measuring.

Rationale for GO without a heavy offline harness: n≈237 post-gate pair P&L *is* the
evidence base. This is the same class of decision as CAB retirement — universe
policy, not curve-fit entry math.

---

## 2. Live change set (one set only)

| Item | Action |
|------|--------|
| **Pair throttle** | **Pause new entries** on **GBPUSDm** (post-gate ≈ −$239) and **XAUUSDm** (≈ −$223) |
| **Half risk** | **USOILm** → **0.5 × RISK_PERCENT** (post-gate ≈ −$149; still tradeable, cut size) |
| **Keep** | EURUSDm, BTCUSDm, ETHUSDm, USTECm, XAGUSDm, AUDNZDm, USDJPYm, EURGBPm — full current rules |
| **Unchanged** | Entry signal, BE/LOCK/vol-group thresholds, loss caps, LTF **log-only**, no FVG/Liq live filters |
| **Grid** | multi_pair stays **single-leg inversion** — no CAB grid/recovery copy this week |

### Config surface

| Constant | Value | Meaning |
|----------|-------|---------|
| `PAUSED_SYMBOLS` | `["GBPUSDm", "XAUUSDm"]` | Symbols that may not open **new** entries |
| `RISK_MULTIPLIER` | `{"USOILm": 0.5}` | Per-symbol multiplier on `PAIRS[sym]["RISK_PERCENT"]` |
| `is_paused(sym)` | helper | True → new-entry gate |
| `get_risk_percent(sym)` | helper | `base RISK_PERCENT × multiplier`, default 1.0 |

Paused symbols deliberately **stay in `SYMBOLS`**: `manage_open_trades()` still runs on
their open tickets, `enforce_loss_caps()` still arms on them, the ledger still closes
them, and HALF_RISK_AFTER_HOURS / BE / LOCK logic is untouched.

---

## 3. Where the gates sit

**`execution.execute_entries()`** — the only place new risk is created.

1. `sym in open_symbols` → skip (unchanged)
2. H4 bar-lock → one evaluation per new closed H4 bar (unchanged)
3. `check_h4_inversion()` → `None` means no signal, skip (unchanged)
4. **`config.is_paused(sym)` → `[PAUSE]` log + `continue`** *(new)*
5. RISK_OFF + COMPRESSION_LOW filter (unchanged)
6. ATR / spread rejections (unchanged)
7. **`risk_pct = config.get_risk_percent(sym)`** → `calculate_lot(..., risk_pct)` *(new)*, `[HALF_RISK]` log when multiplier ≠ 1

The pause gate sits **after** the signal check on purpose: it logs a *suppressed
entry* (`[PAUSE] GBPUSDm — BEARISH entry suppressed`), not 2-second polling noise, and
the bar-lock above caps it at one line per new H4 bar per symbol.

**`main.run_brain()`** logs one `[POLICY]` line at startup with the active pause list
and multipliers, so a restart proves which policy build is running.

**`trade_manager.py`** — untouched. No manage-side change this week.

---

## 4. What this change does *not* do

- No LTF promotion (flags stay log-only).
- No reverse/flip/Theory1, no ZR, no ATR-breakout live.
- No copying the CAB recovery grid onto 11 pairs.
- No full retire of multi_pair — the platform and the post-gate sample are kept.
- No mid-week second change. **Frozen for the trading week after deploy.**

---

## 5. Scoreboard (vs CAB standalone)

| Metric | multi_pair | CAB |
|--------|------------|-----|
| Week net $ | track | track |
| Max DD / large losers | BROKER_SL count & $ | GRID_BE_RECOVERY vs ADX/loss-cap |
| Process | BE_Hit True vs False $ | BASE-only vs recovery books |
| Universe | no new GBP/XAU; USOIL half | no new GBP/JPY/EURGBP |

**Success bar (week 1)**
- Zero new GBP/XAU tickets.
- BROKER_SL $ not worse than W5 on a like-for-like basis.
- Post-gate trend not given back in one disaster week.

**Kill/adjust bar (end of week)**
If the book is red **and** SL still dominates with no BE improvement → the Week 2
candidate is an **earlier path cut (manage-side)**, not more pairs.

---

## 6. Week-2 research (paper only during week 1)

Design only, no live code: *if MAE ≤ −0.5R and the BE gate is not armed within the
`H1_MIN_HOURS` window → flatten* (toxic-path exit). Sketch it against the ledger's
existing path clocks (`TimeToMAE_0_5_Hours`, `TimeTo0_5R_Hours`, `BE_Hit`) before any
Week 2 GO.

---

## 7. Verification (offline)

`test_competition_week1.py` stubs `MetaTrader5`, `signals` and `analytics.intelligencia`
and drives the real `execute_entries()`:

- GBPUSDm and XAUUSDm with a live signal → **zero orders**, `[PAUSE]` logged.
- Paused symbol **without** a signal → no `[PAUSE]` line (gate is signal-gated).
- USOILm → order placed at **half** the full-risk lot, `[HALF_RISK]` logged.
- EURUSDm (unmultiplied) → unchanged lot, no `[HALF_RISK]` line.
- Spread rejection, RISK_OFF+COMPRESSION_LOW filter and the H4 bar-lock still behave as before.
- Paused symbols remain in `config.SYMBOLS`, so management still covers open tickets.

Limitation: this proves the entry-path branching and sizing math offline. It does not
prove broker fills, and it cannot show whether pausing GBP/XAU actually helps — that is
the week's measurement.
