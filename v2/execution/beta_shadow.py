"""Shadow for the CRYPTO-BETA book. It LOGS intended orders and sends nothing.

> **NOT DEPLOYED (D25, 2026-11-18).** The corrected book (BETA1b) earns +0.79%/yr with a
> confidence interval covering zero and loses to a volatility-matched static hold, so this
> instrument is kept for measurement only. It must not be armed for demo or live. The 10-session
> shadow was started on the superseded BETA1 weights; it was never a validation of the book.

Spec: research/alpha/SPECS_BETA1.md section 6; construction: SPECS_BETA1b (frozen f2252bd).
Weights: v2/core/beta_book.py (the BETA1b function, reconciled to the measured book). This module
adds only what the backtest could not know: broker contract specs, minimum lots, the quoted spread
at the moment of decision, and the gap between the target weights and what can actually be held.

What "shadow" means here, precisely:
  - a simulated position state (logs/beta_shadow/state.json) is carried from session to session;
  - each session logs the DELTA from the simulated book to the new target, priced at the quoted
    touch (ask for buys, bid for sells);
  - nothing is sent to MT5. There is no order_send call in this file, and the account login is
    verified before any data is used so this cannot silently read the wrong account.

Abort rule (spec 6): if the median quoted half-spread across intended orders exceeds 2x the
assumption used in the backtest, the run writes an ABORT verdict and the shadow stops there.

Two sources:
  mt5      real broker quotes, the only source that can measure slippage (starts the V2 terminal)
  offline  cached Yahoo closes and the recorded broker snapshot, for rehearsing the pipeline

Run:
  .\\venv\\Scripts\\python.exe -m v2.execution.beta_shadow --source offline
  .\\venv\\Scripts\\python.exe -m v2.execution.beta_shadow --source mt5 [--hold YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
from dataclasses import dataclass

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from v2.core import beta_book as bb  # noqa: E402

V2_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS - Copy (3)\terminal64.exe"
V2_LOGIN = 474228887
V2_SERVER = "Exness-MT5Trial15"

# Per-side cost assumed by the backtest (research/alpha/data.py COST_BPS). The shadow measures
# the real quoted half-spread against these numbers.
ASSUMED_BPS = {"index": 2.0, "fx": 1.5, "metal": 4.0, "energy": 6.0, "bond": 3.0, "crypto": 10.0}
ASSET_CLASS = {
    "^GSPC": "index", "^NDX": "index", "^GDAXI": "index", "^FTSE": "index", "^N225": "index",
    "EURUSD=X": "fx", "GBPUSD=X": "fx", "USDJPY=X": "fx", "AUDUSD=X": "fx",
    "USDCAD=X": "fx", "USDCHF=X": "fx", "DX-Y.NYB": "fx",
    "GC=F": "metal", "SI=F": "metal", "HG=F": "metal",
    "BTC-USD": "crypto", "ETH-USD": "crypto",
}
ABORT_RATIO = 2.0
MAX_SESSIONS = 10
STATE_DIR = os.path.join(ROOT, "logs", "beta_shadow")


@dataclass(frozen=True)
class SymbolSpec:
    panel: str
    broker: str
    asset_class: str
    tick_value: float
    tick_size: float
    volume_min: float
    volume_step: float
    volume_max: float
    bid: float
    ask: float

    @property
    def price(self) -> float:
        return (self.bid + self.ask) / 2.0

    @property
    def assumed_bps(self) -> float:
        return ASSUMED_BPS[self.asset_class]


def notional_per_lot(spec: SymbolSpec) -> float:
    """Account-currency notional of one lot, derived from tick_value (handles quote currency).

    one tick moves 1 lot by tick_value in the account currency, so
        notional = tick_value * price / tick_size
    Known answers: EURUSDm ~110k at 1.10 (100k EUR); USDJPYm ~100k at 159.7 (100k USD).
    """
    if spec.tick_size <= 0 or spec.tick_value <= 0 or spec.price <= 0:
        return float("nan")
    return float(spec.tick_value) * spec.price / float(spec.tick_size)


def half_spread_bps(spec: SymbolSpec) -> float:
    mid = spec.price
    if mid <= 0 or spec.ask < spec.bid:
        return float("nan")
    return (spec.ask - spec.bid) / 2.0 / mid * 1e4


def lots_for(weight: float, equity: float, spec: SymbolSpec) -> tuple[float, str]:
    """Lots for a target portfolio weight, floored to the step. Returns (lots, reason).

    Flooring is deliberate: rounding up would take more risk than the measured book, and the
    whole point of the shadow is to find out what the book becomes under real lot constraints.
    """
    if not math.isfinite(weight) or weight <= 0.0:
        return 0.0, "no_signal"
    npl = notional_per_lot(spec)
    if not math.isfinite(npl) or npl <= 0:
        return 0.0, "no_contract_spec"
    raw = (weight * equity) / npl
    step = spec.volume_step or 0.01
    lots = math.floor(raw / step + 1e-9) * step
    lots = round(lots, 8)
    if lots + 1e-12 < spec.volume_min:
        return 0.0, "below_min_lot"
    if lots > spec.volume_max:
        return float(spec.volume_max), "capped_at_max_lot"
    return lots, "ok"


def build_rows(weights: pd.Series, equity: float, specs: dict[str, SymbolSpec],
               prev_lots: dict[str, float], hold_date: str, logged_at: str) -> list[dict]:
    """Target lots, deltas and the spread measurement for one session. Pure: no I/O, no MT5."""
    rows = []
    for panel in bb.UNIVERSE:
        spec = specs[panel]
        lots, reason = lots_for(float(weights.get(panel, 0.0)), equity, spec)
        prev = float(prev_lots.get(spec.broker, 0.0))
        delta = round(lots - prev, 8)
        npl = notional_per_lot(spec)
        spread = half_spread_bps(spec)
        rows.append({
            "type": "intent",
            "hold_date": hold_date,
            "logged_at": logged_at,
            "panel": panel,
            "broker": spec.broker,
            "asset_class": spec.asset_class,
            "target_weight": round(float(weights.get(panel, 0.0)), 8),
            "target_lots": lots,
            "prev_lots": prev,
            "delta_lots": delta,
            "price": round(spec.price, 8),
            "bid": spec.bid,
            "ask": spec.ask,
            "notional": round(lots * npl, 2),
            "notional_per_lot": round(npl, 2),
            "half_spread_bps": round(spread, 4),
            "assumed_bps": spec.assumed_bps,
            "spread_ratio": round(spread / spec.assumed_bps, 4) if spread == spread else None,
            "lot_reason": reason,
            "action": "sell" if delta < 0 else ("buy" if delta > 0 else "none"),
        })
    return rows


def decide(rows: list[dict]) -> dict:
    """Median spread ratio over orders actually needed; the spec's 2x abort rule."""
    traded = [r for r in rows if r["action"] != "none" and r["spread_ratio"] is not None]
    ratios = [r["spread_ratio"] for r in traded]
    median = float(pd.Series(ratios).median()) if ratios else float("nan")
    abort = bool(ratios) and median > ABORT_RATIO
    return {
        "orders": len(traded),
        "median_spread_ratio": None if median != median else round(median, 4),
        "abort": abort,
        "threshold": ABORT_RATIO,
    }


def summarise(rows: list[dict], equity: float) -> dict:
    held = [r for r in rows if r["target_lots"] > 0]
    skipped = [r for r in rows if r["target_lots"] == 0 and r["target_weight"] > 0]
    gross_notional = sum(r["notional"] for r in rows)
    target_notional = sum(r["target_weight"] * equity for r in rows)
    crypto = sum(r["notional"] for r in rows if r["asset_class"] == "crypto")
    return {
        "equity": round(equity, 2),
        "instruments_held": len(held),
        "skipped_for_lots": [{"broker": r["broker"], "reason": r["lot_reason"]} for r in skipped],
        "gross_notional": round(gross_notional, 2),
        "gross_exposure": round(gross_notional / equity, 4) if equity else None,
        "target_notional": round(target_notional, 2),
        "tracking_error": (round(abs(gross_notional - target_notional) / target_notional, 4)
                           if target_notional else None),
        "crypto_share_of_exposure": round(crypto / gross_notional, 4) if gross_notional else 0.0,
    }


# ---------------------------------------------------------------- sources

def specs_offline() -> tuple[dict[str, SymbolSpec], pd.DataFrame]:
    """Broker snapshot recorded 2026-11-15 + cached Yahoo closes. Rehearsal only."""
    table = pd.read_csv(os.path.join(ROOT, "research", "alpha", "broker_symbols.csv"))
    table = table.set_index("symbol")
    specs = {}
    for panel, broker in bb.BROKER_SYMBOL.items():
        r = table.loc[broker]
        half = float(r["spread"]) * float(r["point"]) / 2.0
        mid = float(r["ref_price"])
        specs[panel] = SymbolSpec(
            panel=panel, broker=broker, asset_class=ASSET_CLASS[panel],
            tick_value=float(r["tick_value"]), tick_size=float(r["tick_size"]),
            volume_min=float(r["vol_min"]), volume_step=float(r["vol_step"]),
            volume_max=float(r["vol_max"]), bid=mid - half, ask=mid + half,
        )
    sys.path.insert(0, os.path.join(ROOT, "research", "alpha"))
    import data  # noqa: E402  (research cache, read-only)
    closes = data.daily_panel()[list(bb.UNIVERSE)]
    return specs, closes


def specs_mt5(limit: int = 200) -> tuple[dict[str, SymbolSpec], pd.DataFrame, float]:
    """Read-only MT5 quotes and daily closes for the V2 account. No order_send anywhere.

    The current daily bar is dropped: a forming bar would put a partial day into the 60-session
    volatility window. Before 22:00 UTC only bars dated before today are treated as complete;
    after 22:00 UTC today's bar counts (the FX/index daily close has passed).
    """
    import MetaTrader5 as mt5

    if not mt5.initialize(path=V2_TERMINAL):
        raise SystemExit(f"MT5 init failed: {mt5.last_error()}")
    try:
        acc = None
        for _ in range(20):                      # a freshly started terminal needs a moment
            acc = mt5.account_info()
            if acc is not None:
                break
            import time
            time.sleep(1.0)
        if acc is None:
            raise SystemExit("account_info() returned None - refusing to guess the account")
        print(f"terminal: login={acc.login} server={acc.server} equity={acc.equity:.2f} "
              f"positions={mt5.positions_total()}")
        if acc.login != V2_LOGIN or acc.server != V2_SERVER:
            raise SystemExit(f"WRONG ACCOUNT: expected {V2_LOGIN}@{V2_SERVER}, "
                             f"got {acc.login}@{acc.server}. Nothing logged.")

        now = dt.datetime.now(dt.timezone.utc)
        today = pd.Timestamp(now.date())
        specs, cols = {}, {}

        # symbol_select is asynchronous: a freshly selected symbol reports bid=ask=0 until the
        # first tick arrives. Select all 17 first, then let them settle, then read quotes.
        for broker in bb.BROKER_SYMBOL.values():
            if not mt5.symbol_select(broker, True):
                raise SystemExit(f"{broker}: cannot select symbol - abort")
        import time
        time.sleep(3.0)

        for panel, broker in bb.BROKER_SYMBOL.items():
            si = mt5.symbol_info(broker)
            tick = mt5.symbol_info_tick(broker)
            if si is None or tick is None:
                raise SystemExit(f"{broker}: no symbol_info/tick - abort")
            if tick.bid <= 0 or tick.ask <= 0:
                raise SystemExit(f"{broker}: no live quote (bid={tick.bid} ask={tick.ask}) - "
                                 f"market closed? nothing logged")
            rates = mt5.copy_rates_from_pos(broker, mt5.TIMEFRAME_D1, 0, limit)
            if rates is None or len(rates) < bb.LOOKBACK + 5:
                raise SystemExit(f"{broker}: only {0 if rates is None else len(rates)} daily bars")
            s = pd.Series(
                [float(x["close"]) for x in rates],
                index=pd.to_datetime([int(x["time"]) for x in rates], unit="s"),
            )
            complete = (s.index.normalize() <= today) if now.hour >= 22 \
                else (s.index.normalize() < today)
            s = s[complete]
            if len(s) < bb.LOOKBACK + 5:
                raise SystemExit(f"{broker}: only {len(s)} completed daily bars")
            cols[panel] = s
            specs[panel] = SymbolSpec(
                panel=panel, broker=broker, asset_class=ASSET_CLASS[panel],
                tick_value=float(si.trade_tick_value), tick_size=float(si.trade_tick_size),
                volume_min=float(si.volume_min), volume_step=float(si.volume_step),
                volume_max=float(si.volume_max), bid=float(tick.bid), ask=float(tick.ask),
            )
        # Different exchanges have different holidays and crypto trades weekends, so the raw
        # frame is a union of dates with holes. BETA1b evaluates each asset on its OWN sessions,
        # so the holes are kept: dropping incomplete rows would shorten every asset's history and
        # re-create the BETA1 mismatch this shadow exposed.
        frame = pd.DataFrame(cols).sort_index()
        if len(frame) < bb.LOOKBACK + 5:
            raise SystemExit(f"only {len(frame)} sessions; need {bb.LOOKBACK + 5}")
        return specs, frame, acc.equity
    finally:
        mt5.shutdown()


# ---------------------------------------------------------------- state + log

def load_state(path: str) -> dict:
    if not os.path.exists(path):
        return {"hold_date": None, "lots": {}, "sessions": 0}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def write_jsonl(path: str, rows: list[dict]) -> None:
    with open(path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["offline", "mt5"], default="offline")
    ap.add_argument("--hold", help="session date to hold (YYYY-MM-DD); default = next weekday")
    ap.add_argument("--equity", type=float, default=None, help="override equity for rehearsal")
    ap.add_argument("--outdir", default=STATE_DIR)
    ap.add_argument("--force", action="store_true", help="log the same hold date again")
    args = ap.parse_args(argv)

    os.makedirs(args.outdir, exist_ok=True)
    state_path = os.path.join(args.outdir, "state.json")
    log_path = os.path.join(args.outdir, "intents.jsonl")
    state = load_state(state_path)

    if args.source == "offline":
        specs, closes = specs_offline()
        equity = args.equity or 100_000.0
    else:
        specs, closes, equity = specs_mt5()
        equity = args.equity or equity

    last_close = pd.Timestamp(closes.index.max()).normalize()
    hold = (pd.Timestamp(args.hold).normalize() if args.hold
            else last_close + pd.offsets.BDay(1))
    if hold <= last_close:
        raise SystemExit(f"hold {hold.date()} is not after the last close {last_close.date()}")
    if hold.weekday() >= 5:
        raise SystemExit(f"hold {hold.date()} is a weekend")

    if state.get("hold_date") == str(hold.date()) and not args.force:
        print(f"{hold.date()} already logged (state says {state['hold_date']}); nothing to do.")
        return 0

    weights = bb.target_weights(closes, hold)
    logged_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    rows = build_rows(weights, equity, specs, state.get("lots", {}), str(hold.date()), logged_at)
    verdict = decide(rows)
    summary = summarise(rows, equity)

    header = {
        "type": "session",
        "hold_date": str(hold.date()),
        "last_close": str(last_close.date()),
        "logged_at": logged_at,
        "source": args.source,
        "label": bb.LABEL,
        "labelled_crypto_beta": True,
        **summary,
        **verdict,
        "crypto_share_of_pnl_note": "81.5% of the measured net P&L was BTC/ETH (BETA1)",
    }

    print(f"{bb.LABEL} shadow | hold {hold.date()} from close {last_close.date()} | "
          f"source={args.source} equity={equity:,.2f}")
    print(f"  weights: gross {float(weights.abs().sum()):.4f}x NAV, "
          f"{int((weights > 0).sum())} long, crypto {bb.crypto_share_of_exposure(weights) * 100:.1f}% "
          f"of exposure")
    print(f"  lots: held {summary['instruments_held']}, skipped {len(summary['skipped_for_lots'])}, "
          f"gross {summary['gross_exposure']}x NAV, tracking error {summary['tracking_error']}")
    if summary["skipped_for_lots"]:
        print("  below min lot: " + ", ".join(s["broker"] for s in summary["skipped_for_lots"]))
    print(f"  orders: {verdict['orders']}, median spread ratio "
          f"{verdict['median_spread_ratio']}x assumed (abort > {ABORT_RATIO}x)")

    write_jsonl(log_path, [header] + rows)
    state.update({
        "hold_date": str(hold.date()),
        "lots": {r["broker"]: r["target_lots"] for r in rows},
        "sessions": int(state.get("sessions", 0)) + 1,
    })
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)

    print(f"  logged to {log_path} (sessions {state['sessions']}/{MAX_SESSIONS}); "
          f"NO ORDERS SENT")
    if verdict["abort"]:
        print(f"  ABORT: median quoted spread is more than {ABORT_RATIO}x the backtest assumption.")
        print("  Shadow stops. The book would be mispriced, and that is a finding, not a re-tune.")
        return 3
    if state["sessions"] >= MAX_SESSIONS:
        print("  Shadow complete: review the spread ratios and lot tracking before demo 0.25x.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
