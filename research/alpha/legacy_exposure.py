"""Worst-case exposure of the five legacy CAB tickets still open.

Read-only: no terminal, no orders. Inputs come from broker_symbols.csv (pulled
2026-11-15) and the ticket table the owner pasted on 2026-11-15.

Two units matter and they are NOT the same:

  * loss at SL  - MT5's SYMBOL_TRADE_TICK_VALUE is already in the DEPOSIT
                  currency (USD), so money = ticks x tick_value x lots, with no
                  FX conversion. Verified twice: XAGUSDm 5,000 oz x 0.001 tick =
                  $5.00 (matches the CSV); USDJPYm 0.874 move x 0.03 lots =
                  $16.42, which matches hand arithmetic.
  * notional    - the contract is in the BASE currency for FX, so it does need
                  conversion. FX spot rates are stale approximations because the
                  market is closed; this column is context, not risk.
"""
import pandas as pd

B = pd.read_csv("research/alpha/broker_symbols.csv").set_index("symbol")

# ticket, symbol, side, lots, entry, sl   (owner screenshot, 2026-11-15)
POS = [
    (2768887309, "AUDNZDm", "buy",  0.05, 1.22661, 1.22107),
    (2767490611, "GBPUSDm", "sell", 0.03, 1.32207, 1.32817),
    (2767490694, "USDJPYm", "sell", 0.03, 159.862, 160.736),
    (2768887207, "USOILm",  "sell", 0.01, 87.632, 91.041),
    (2767491050, "XAGUSDm", "sell", 0.01, 49.005, 51.135),
]

BASE_TO_USD = {"USD": 1.0, "JPY": 1 / 159.69, "NZD": 0.58, "AUD": 0.66,
               "EUR": 1.10, "GBP": 1.32, "CHF": 1.25, "CAD": 0.72}
QUOTED_IN_USD = {"XAGUSDm", "XAUUSDm", "USOILm", "XNGUSDm"}   # USD-denominated

rows = []
for ticket, sym, side, lots, entry, sl in POS:
    r = B.loc[sym]
    move = abs(entry - sl)
    loss = move / float(r["tick_size"]) * float(r["tick_value"]) * lots

    # FX notional is contract x lots in the BASE currency; price does not enter.
    # Commodities/indices/crypto are price x contract x lots in USD.
    if sym[:3] in BASE_TO_USD:
        notional = float(r["contract"]) * lots * BASE_TO_USD[sym[:3]]
    else:
        notional = entry * float(r["contract"]) * lots

    rows.append(dict(ticket=ticket, symbol=sym, side=side, lots=lots,
                     entry=entry, sl=sl, move_pct=move / entry * 100,
                     notional_usd=notional, loss_at_sl_usd=loss))

df = pd.DataFrame(rows)
print(df.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
tot_loss, tot_notional = df.loss_at_sl_usd.sum(), df.notional_usd.sum()
print(f"\ngross notional        : ${tot_notional:,.0f}")
print(f"if every SL fills     : ${tot_loss:,.2f}  "
      f"({tot_loss / 100_000 * 100:.3f}% of $100k)")
print(f"floating now (owner)  : $17.14")
print(f"\nso the downside is bounded at roughly ${tot_loss:,.0f} and the upside "
      f"runs while the positions live.")
