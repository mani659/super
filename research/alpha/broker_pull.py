"""Read-only broker spec pull, priced from history so it works on a closed market.

Starts the MT5 terminal, reads symbol_info() for every tradable symbol, prices
each one from its last daily close, and writes research/alpha/broker_symbols.csv.
No order is sent; no EA can load (no chart profiles exist).

Swap units on this broker are POINTS per day. For a 1-lot position:
    money_per_point = trade_tick_value / trade_tick_size
    annual carry    = swap_points * money_per_point * 365 / (price * contract_size)
i.e. swap in points -> money -> fraction of notional per year. Sign is kept as
printed by the broker (negative = charged to the holder).
"""
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import MetaTrader5 as mt5  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "broker_symbols.csv")
TRADE_MODE = {0: "disabled", 1: "long_only", 2: "short_only", 3: "close_only", 4: "full"}
SWAP_MODE = {0: "disabled", 1: "points", 2: "symbol_ccy", 3: "margin_ccy",
             4: "deposit_ccy", 5: "interest_current", 6: "interest_open",
             7: "reopen_current", 8: "reopen_bid"}


def ref_price(sym):
    """Last daily close from the terminal's own history (works when closed)."""
    r = mt5.copy_rates_from_pos(sym, mt5.TIMEFRAME_D1, 0, 1)
    if r is not None and len(r):
        return float(r[0]["close"])
    t = mt5.symbol_info_tick(sym)
    if t and t.last:
        return float(t.last)
    return 0.0


def annual(swap, mode, tick_value, tick_size, price, contract):
    """swap is in POINTS per day; 1 point = point x contract of notional.

    annual fraction of notional = swap_points * point * 365 / price
    (the contract size cancels). For EURUSDm: -5.58 pts/day at 1.102 gives
    -1.85%/yr, which matches the EUR/USD rate differential - a good sanity
    check that this is the broker passing through financing.
    """
    if mode == 1 and price > 0:
        return swap * (tick_size if tick_size > 0 else 0.0) * 365.0 / price
    if mode in (5, 6):
        return swap / 100.0
    return float("nan")


def main():
    if not mt5.initialize(timeout=120_000):
        print("initialize FAILED", mt5.last_error())
        return 1
    for _ in range(60):
        ti = mt5.terminal_info()
        if ti and ti.connected:
            break
        time.sleep(2)
    ti, ai = mt5.terminal_info(), mt5.account_info()
    print(f"terminal build {ti.build} | account {ai.login} | balance {ai.balance:.2f} "
          f"{ai.currency} | demo={ai.trade_mode == 0}")

    rows = []
    for s in mt5.symbols_get():
        if s.trade_mode == 0:
            continue
        px = ref_price(s.name)
        rows.append(dict(
            symbol=s.name, path=s.path, trade_mode=TRADE_MODE.get(s.trade_mode, s.trade_mode),
            digits=s.digits, point=s.point, tick_size=s.trade_tick_size,
            tick_value=s.trade_tick_value, contract=s.trade_contract_size,
            spread=s.spread, stops_level=s.trade_stops_level,
            vol_min=s.volume_min, vol_step=s.volume_step, vol_max=s.volume_max,
            profit_ccy=s.currency_profit, margin_ccy=s.currency_margin,
            swap_mode=SWAP_MODE.get(s.swap_mode, s.swap_mode),
            swap_long=s.swap_long, swap_short=s.swap_short,
            rollover3=s.swap_rollover3days, ref_price=px,
            carry_long_ann=annual(s.swap_long, s.swap_mode, s.trade_tick_value,
                                  s.trade_tick_size, px, s.trade_contract_size),
            carry_short_ann=annual(s.swap_short, s.swap_mode, s.trade_tick_value,
                                   s.trade_tick_size, px, s.trade_contract_size),
        ))
    df = pd.DataFrame(rows).sort_values(["path", "symbol"])
    df.to_csv(OUT, index=False)
    print(f"wrote {OUT} ({len(df)} tradable symbols)")

    for grp, g in df.groupby(df.path.str.split("\\").str[1]):
        print(f"\n{grp}  ({len(g)} symbols)")
        sub = g.dropna(subset=["carry_long_ann"])
        if len(sub):
            for _, r in sub.sort_values("carry_long_ann").iterrows():
                print(f"   {r.symbol:<14} L={r.carry_long_ann * 100:>+7.2f}%/yr  "
                      f"S={r.carry_short_ann * 100:>+7.2f}%/yr  "
                      f"spread={r.spread:>5}  minlot={r.vol_min:<6} "
                      f"tickval={r.tick_value:<8} {r.swap_mode}")
        else:
            print("   (no swap data)")

    mt5.shutdown()
    print("\nterminal shut down")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
