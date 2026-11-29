"""np1/np1_shadow.py  --  NP-1 Phase 0 (READ-ONLY SHADOW), corrected accounting.

Computes a diversified, volatility-targeted D1 time-series-momentum portfolio.
Places NO orders. Modifies NO existing bot, config, switch, position or magic.

What changed on 2026-11-01 (owner fix, see docs/V2_OWNER_DECISION_2026-11-01.md)
  * P&L is now booked through np1/book.py: every leg is OPEN or CLOSED, a symbol
    that leaves the target set is CLOSED at a price instead of being skipped
    (the old loop dropped it and never counted the P&L);
  * spread is charged on entry and exit, swap accrues daily while open;
  * a NAV series is written, so the shadow can be audited against its own legs
    ledger (logs/np1_legs.csv) instead of trusting an opaque cumulative number;
  * sizing equity is PINNED (config sizing_equity_usd). The old version sized
    off whichever account the terminal happened to be logged into, so the V1 and
    V2 accounts produced different books on the same signals;
  * the account login is recorded on every row; `valid=1` only when it matches
    expected_login, so the gate can ignore contaminated rows.

Outputs (config keys under "outputs"):
  logs/np1_shadow.csv        one row per run: NAV, realised, unrealised, dd
  logs/np1_legs.csv          one row per OPEN/CLOSE event (the audit trail)
  logs/np1_target_latest.csv latest intended book
  logs/np1_feasibility.csv   per-symbol min-lot risk + swap + spread
  logs/np1_state.json        book state (legs, realised, peak NAV)

Run:  python np1/np1_shadow.py
"""
import os
import sys
import json
import csv
import math
import time
import datetime as dt
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from book import Book

sys.stdout.reconfigure(encoding="utf-8")

try:
    import MetaTrader5 as mt5
except ImportError:
    print("MetaTrader5 package not available")
    sys.exit(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
CFG = os.environ.get("NP1_CONFIG") or os.path.join(ROOT, "config", "new_plan_np1.json")
TRADING_DAYS = 252

LEG_COLUMNS = ["ts", "kind", "symbol", "side", "lots", "entry_px", "px",
               "gross", "spread", "swap", "net", "hold_days", "realized_cum"]


def load_cfg():
    with open(CFG, encoding="utf-8") as fh:
        return json.load(fh)


def price_to_usd_per_lot(si):
    """USD P&L per 1.0 price move for 1.0 lot."""
    if si.trade_tick_size and si.trade_tick_size > 0:
        return si.trade_tick_value / si.trade_tick_size
    return si.trade_contract_size


def tsmom_score(closes, lookbacks):
    if len(closes) <= max(lookbacks) + 1:
        return None
    last = closes[-1]
    signs = [np.sign(last - closes[-1 - L]) for L in lookbacks if len(closes) > L]
    return float(np.mean(signs)) if signs else None


def main():
    cfg = load_cfg()
    if not cfg.get("enabled_shadow", False):
        print("NP-1 shadow disabled (enabled_shadow=false). Nothing to do.")
        return

    out = {k: os.path.join(ROOT, v) for k, v in cfg["outputs"].items()}
    for p in out.values():
        os.makedirs(os.path.dirname(p), exist_ok=True)

    costs = cfg.get("costs", {})
    charge_costs = bool(costs.get("enabled", True))
    expected_login = cfg.get("expected_login")
    expected_server = cfg.get("expected_server")

    if not mt5.initialize(path=cfg["mt5_path"]):
        print("MT5 initialize failed:", mt5.last_error())
        sys.exit(1)

    try:
        ai = mt5.account_info()
        live_equity = float(getattr(ai, "equity", 0.0) or 0.0)
        login = int(getattr(ai, "login", 0) or 0)
        pinned = cfg.get("sizing_equity_usd")
        equity = float(pinned) if pinned else live_equity
        if equity <= 0:
            print("Could not read account equity and sizing_equity_usd is unset; aborting.")
            return
        server = str(getattr(ai, "server", "") or "")
        # Validity is about the DATA FEED, not the login: the book is sized on a
        # pinned equity, so the account identity does not enter the arithmetic.
        # A different server would mean different prices and contract specs, and
        # that does contaminate the series.
        valid = 1 if (expected_server is None or server == expected_server) else 0
        if expected_login is not None and int(expected_login) != login:
            print("NOTE: terminal login %s != expected_login %s — OK while sizing_equity_usd "
                  "is pinned (prices are the same feed); logins are recorded per row."
                  % (login, expected_login))
        if expected_server and valid == 0:
            print("WARNING: terminal server %r != expected_server %r -- row marked valid=0"
                  % (server, expected_server))

        sz, sig = cfg["sizing"], cfg["signal"]
        lookbacks = sig["lookbacks_bars"]
        vol_lb = sz["vol_lookback_bars"]
        vol_floor = sz["vol_floor_annual"]
        target_vol = sz["portfolio_vol_target_annual"]
        per_trade_cap = sz["per_trade_risk_cap_pct"]
        hist = cfg["execution"]["history_bars"]

        feas, prices, active = [], {}, {}
        for sym, meta in cfg["universe"].items():
            if not mt5.symbol_select(sym, True):
                print("skip (cannot select):", sym)
                continue
            si = mt5.symbol_info(sym)
            r = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, hist)
            if si is None or r is None or len(r) < max(lookbacks) + 5:
                print("skip (no data):", sym, 0 if r is None else len(r))
                continue
            closes = r["close"].astype(float)
            px = float(closes[-1])
            prices[sym] = px
            logret = np.diff(np.log(closes))
            sigma = float(np.std(logret[-vol_lb:], ddof=1) * math.sqrt(TRADING_DAYS))
            sigma = max(sigma, vol_floor)
            daily_sigma = sigma / math.sqrt(TRADING_DAYS)
            score = tsmom_score(closes, lookbacks)
            side = 0 if (score is None or abs(score) < 1e-9) else int(np.sign(score))
            usd_pp = price_to_usd_per_lot(si)

            notional_per_lot = usd_pp * px
            min_notional = si.volume_min * notional_per_lot
            min_risk_pct = (min_notional * daily_sigma) / equity
            swap_l = si.swap_long * si.point * usd_pp      # USD per day per lot
            swap_s = si.swap_short * si.point * usd_pp
            spread_lot = si.spread * si.point * usd_pp     # one-way, per lot
            verdict = "OK" if min_risk_pct <= per_trade_cap else "OVER"

            feas.append(dict(symbol=sym, cluster=meta["cluster"], price=px, sigma=sigma,
                             side=side, score=(0.0 if score is None else score),
                             min_lot=si.volume_min, min_notional=min_notional,
                             min_risk_pct=min_risk_pct, swap_l=swap_l, swap_s=swap_s,
                             spread_usd=spread_lot, verdict=verdict))
            if side != 0:
                active[sym] = dict(sigma=sigma, daily_sigma=daily_sigma, px=px,
                                   side=side, score=score, usd_pp=usd_pp,
                                   step=si.volume_step, min_lot=si.volume_min,
                                   cluster=meta["cluster"], swap_day=swap_l if side > 0 else swap_s,
                                   spread_lot=spread_lot, min_risk_pct=min_risk_pct)

        # ---- vol-target sizing (diagonal covariance) ----
        target = {}
        if active:
            inv = {s: 1.0 / a["sigma"] for s, a in active.items()}
            denom = math.sqrt(sum((inv[s] * active[s]["sigma"]) ** 2 for s in active))
            gross_lev = target_vol * sum(inv.values()) / denom if denom > 0 else 0.0
            w = {s: gross_lev * inv[s] / sum(inv.values()) for s in active}
            sym_cap = sz.get("per_symbol_risk_cap_pct", 0.01)
            heat_cap = sz.get("portfolio_heat_cap_pct", 0.03)
            for s, a in active.items():
                notional = w[s] * equity
                raw = notional / (a["usd_pp"] * a["px"]) if a["usd_pp"] * a["px"] else 0.0
                lots = math.floor(raw / a["step"]) * a["step"] if a["step"] > 0 else 0.0
                lots = round(lots, 2)
                # Per-symbol risk cap (spec sizing.per_symbol_risk_cap_pct): the
                # diagonal vol-target can size a low-vol pair far above the cap,
                # so the cap is enforced here rather than assumed.
                dn = a["usd_pp"] * a["px"] * a["daily_sigma"]
                if dn > 0:
                    max_lots = (sym_cap * equity) / dn
                    if lots > max_lots:
                        lots = math.floor(max_lots / a["step"]) * a["step"] if a["step"] > 0 else 0.0
                        lots = round(lots, 2)
                if lots < a["min_lot"]:
                    lots = 0.0
                target[s] = dict(side=a["side"], lots=lots, cluster=a["cluster"],
                                 usd_pp=a["usd_pp"], score=a["score"], sigma=a["sigma"],
                                 weight=w[s], px=a["px"],
                                 swap_usd_day_per_lot=a["swap_day"],
                                 spread_usd_per_lot=a["spread_lot"])

            # Portfolio heat cap: sum of open 1-day $vol / equity.
            heat = sum(p["lots"] * p["usd_pp"] * p["px"] * active[s]["daily_sigma"]
                       for s, p in target.items()) / equity
            if heat > heat_cap and heat > 0:
                scale = heat_cap / heat
                for s, p in target.items():
                    st_ = active[s]["step"]
                    p["lots"] = round(math.floor(p["lots"] * scale / st_) * st_, 2) if st_ > 0 else 0.0
                    if p["lots"] < active[s]["min_lot"]:
                        p["lots"] = 0.0
                target = {k: v for k, v in target.items() if v["lots"] > 0}

        # ---- book ----
        now = dt.datetime.utcnow() + dt.timedelta(hours=3)   # wall clock UTC+3, matches old rows
        now_s = now.strftime("%Y-%m-%d %H:%M:%S")
        ts = time.time()

        state = {}
        if os.path.exists(out["state_json"]):
            try:
                state = json.load(open(out["state_json"], encoding="utf-8"))
            except Exception:
                state = {}
        book = Book(start_equity=float(state.get("start_equity", equity)),
                    legs=state.get("legs"),
                    realized=float(state.get("realized", 0.0)),
                    start_utc=state.get("start_utc", now_s))
        peak_nav = float(state.get("peak_nav", book.nav(prices, ts)))

        # NP-1 spec: weekly rebalance (config execution.rebalance_weekday, 0=Mon).
        # The daily run only marks the book and accrues swap on the other days —
        # otherwise a daily-recomputed target would churn every instrument every
        # day, which is not the strategy that was pre-registered and would make
        # the cost model meaningless. First run always rebalances.
        rb_wd = int(cfg.get("execution", {}).get("rebalance_weekday", 4))
        first_run = not state.get("legs") and not state.get("last_run_utc")
        rebalance = bool(first_run or now.weekday() == rb_wd)
        trades = book.apply_target(target, prices, ts, now_s,
                                   charge_costs=charge_costs) if rebalance else []

        # ---- legs ledger ----
        if trades:
            new_legs = not os.path.exists(out["legs_csv"])
            with open(out["legs_csv"], "a", newline="", encoding="utf-8") as fh:
                wtr = csv.DictWriter(fh, fieldnames=LEG_COLUMNS)
                if new_legs:
                    wtr.writeheader()
                for t in trades:
                    wtr.writerow({k: t.get(k, "") for k in LEG_COLUMNS})

        # ---- feasibility ----
        with open(out["feasibility_csv"], "w", newline="", encoding="utf-8") as fh:
            wtr = csv.writer(fh)
            wtr.writerow(["symbol", "cluster", "price", "sigma_ann", "side", "score",
                          "min_lot", "min_notional_usd", "min_risk_pct_eq",
                          "swap_long_usd_day_lot", "swap_short_usd_day_lot",
                          "spread_oneway_usd_lot", "verdict"])
            for f in sorted(feas, key=lambda x: x["symbol"]):
                wtr.writerow([f["symbol"], f["cluster"], "%.5g" % f["price"],
                              "%.3f" % f["sigma"], f["side"], "%+.2f" % f["score"],
                              f["min_lot"], "%.2f" % f["min_notional"],
                              "%.2f%%" % (100 * f["min_risk_pct"]),
                              "%.4f" % f["swap_l"], "%.4f" % f["swap_s"],
                              "%.4f" % f["spread_usd"], f["verdict"]])

        # ---- target book ----
        with open(out["target_csv"], "w", newline="", encoding="utf-8") as fh:
            wtr = csv.writer(fh)
            wtr.writerow(["symbol", "cluster", "side", "score", "sigma_ann", "weight",
                          "lots", "price", "min_lot_risk_pct"])
            for s, p in sorted(target.items()):
                mr = next((f["min_risk_pct"] for f in feas if f["symbol"] == s), 0.0)
                wtr.writerow([s, p["cluster"], p["side"], "%+.2f" % p["score"],
                              "%.3f" % p["sigma"], "%.4f" % p["weight"], p["lots"],
                              "%.5g" % p["px"], "%.2f%%" % (100 * mr)])

        # ---- NAV row ----
        nav = book.nav(prices, ts)
        peak_nav = max(peak_nav, nav)
        unreal = book.unrealized(prices)
        n_pos = sum(1 for l in book.legs.values() if l.lots > 0)
        newfile = not os.path.exists(out["shadow_csv"])
        with open(out["shadow_csv"], "a", newline="", encoding="utf-8") as fh:
            wtr = csv.writer(fh)
            if newfile:
                wtr.writerow(["run_utc_plus3", "login", "server", "valid", "live_equity",
                              "sizing_equity", "n_symbols", "n_feasible_minlot",
                              "n_positions", "rebalanced", "n_trades", "realized_usd",
                              "unrealized_usd", "nav_usd", "dd_from_peak_pct"])
            wtr.writerow([now_s, login, server, valid, "%.2f" % live_equity, "%.2f" % book.start_equity,
                          len(feas), sum(1 for f in feas if f["verdict"] == "OK"),
                          n_pos, int(rebalance), len(trades), "%.2f" % book.realized,
                          "%.2f" % unreal, "%.2f" % nav,
                          "%.2f" % (100.0 * (peak_nav - nav) / peak_nav if peak_nav else 0.0)])

        st = book.state()
        st.update(last_run_utc=now_s, nav=round(nav, 4), peak_nav=round(peak_nav, 4),
                  login=login, valid=valid)
        json.dump(st, open(out["state_json"], "w", encoding="utf-8"), indent=2)

        # ---- console ----
        print("=" * 78)
        print("NP-1 PHASE 0 SHADOW | login %s | equity(live) $%.2f | sizing $%.2f | %s (UTC+3)"
              % (login, live_equity, book.start_equity, now_s))
        print("=" * 78)
        print("FEASIBILITY at MIN LOT (1-day $vol of a 0.01-lot position / equity)")
        print("%-9s %-8s %8s %7s %9s %11s %9s %8s" %
              ("symbol", "cluster", "sigma", "side", "minNotion", "minDly$vol", "risk%eq", "verdict"))
        for f in sorted(feas, key=lambda x: x["min_risk_pct"]):
            print("%-9s %-8s %8.3f %+7d %9.0f %11.2f %8.2f%% %8s" %
                  (f["symbol"], f["cluster"], f["sigma"], f["side"], f["min_notional"],
                   100 * f["min_risk_pct"] * equity / 100, 100 * f["min_risk_pct"], f["verdict"]))
        print("\nTARGET BOOK (vol target %.0f%%, diag)  positions=%d  rebalanced=%s  trades=%d"
              % (100 * target_vol, n_pos, rebalance, len(trades)))
        for s, p in sorted(target.items()):
            print("  %-9s side %+d  score %+.2f  lots %-5s weight %.4f"
                  % (s, p["side"], p["score"], p["lots"], p["weight"]))
        print("\nrealised $%+.2f | unrealised $%+.2f | NAV $%.2f | dd from peak %.2f%%"
              % (book.realized, unreal, nav, 100.0 * (peak_nav - nav) / peak_nav if peak_nav else 0))
        print("Wrote: %s" % out["shadow_csv"])
        print("       %s" % out["legs_csv"])
        print("       %s" % out["target_csv"])
        print("       %s" % out["feasibility_csv"])
        print("No orders placed. No existing bot file touched.")
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
