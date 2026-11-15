"""What will CABLegacyManager do to the 5 open tickets at the next H4 close?

Reads the terminal's own M1 cache (.hcc) — no terminal connection, no orders.
CABLegacyManager is the only manager of magic 999555, and its OSI check is the
single-bar inversion (v2/execution/cab_legacy_manager.py:327-342), not the
2-bar rule that was fixed in v2/bots/cab_bot.py. So this predicts the actual
exit path.

OSI, for a BUY: bar[-3] bullish AND bar[-2] bearish  -> close
OSI, for a SELL: bar[-3] bearish AND bar[-2] bullish -> close
REAPER: R <= -0.50 AND the last closed H4 bar closed against the position.
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "v2_replay_2026_11_14"))
import hcc  # noqa: E402

TICKETS = [
    (2768887309, "AUDNZDm", "buy",  0.05, 1.22661, 1.22107),
    (2767490611, "GBPUSDm", "sell", 0.03, 1.32207, 1.32817),
    (2767490694, "USDJPYm", "sell", 0.03, 159.862, 160.736),
    (2768887207, "USOILm",  "sell", 0.01, 87.632, 91.041),
    (2767491050, "XAGUSDm", "sell", 0.01, 49.005, 51.135),
]

print(f"{'symbol':<10}{'ticket':>11} {'last H4 bars (O> C)':<46} {'R':>7}  OSI  REAPER")
print("-" * 92)

for ticket, sym, side, lots, entry, sl in TICKETS:
    m1 = hcc.load(sym)
    if m1 is None:
        print(f"{sym:<10}{ticket:>11}  missing from .hcc cache")
        continue
    h4 = hcc.to_h4(m1)
    tail = h4.iloc[-4:]
    # last closed bar = iloc[-2] only if a new bar has opened; on a closed
    # market the last row IS the last closed bar, so use the final two rows.
    bar2, bar1 = h4.iloc[-2], h4.iloc[-1]
    bar2_bull = bar2["close"] > bar2["open"]
    bar1_bull = bar1["close"] > bar1["open"]
    is_buy = side == "buy"

    osi = (bar2_bull and not bar1_bull) if is_buy else ((not bar2_bull) and bar1_bull)

    risk = abs(entry - sl)
    last_close = float(bar1["close"])
    r = ((last_close - entry) if is_buy else (entry - last_close)) / risk
    bar_against = (not bar1_bull) if is_buy else bar1_bull
    reaper = r <= -0.50 and bar_against

    bars = " ".join(
        f"{b.name:%d %H:%M}:{'up ' if b['close'] > b['open'] else 'dn '}" for b in tail.itertuples()
    ) if False else " ".join(
        f"{ts:%d/%H}:{'up' if row['close'] > row['open'] else 'dn'}"
        for ts, row in tail.iterrows()
    )
    print(f"{sym:<10}{ticket:>11} {bars:<46} {r:>+7.2f}  "
          f"{'FIRE' if osi else ' -  ':>4} {'FIRE' if reaper else ' -  ':>6}")

print("\nBars are terminal server time. OSI evaluates the two bars before the newly")
print("opened H4 bar, so right after the open it sees Friday 16:00 and 20:00.")
