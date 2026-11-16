"""D17 known-answer test: the legacy OSI must require TWO bars against the position.

History, because the numbers matter more than the rule's name:

  * `cab_bot.py` closed a long on the first bearish bar after entry, because the entry
    bar is bullish and `bar2 bullish -> bar1 bearish` is satisfied by a single down
    candle. Measured 2-13 Nov 2026: **37 closes at ~4.00h, 0 winners, -$209.28**, 40% of
    all losses. Fixed there on 14 Nov by requiring `bar2 bearish AND bar1 bearish`.
  * `CABLegacyManager` - which owns magic 999555, i.e. every live CAB ticket - still had
    the original inversion rule. Patching one path did not patch the other (D17).

So this test pins three things:
  1. the exact losing case (bar2 bullish, bar1 bearish, long) must NOT fire;
  2. the corrected rule (two consecutive bars against) must fire;
  3. the once-per-H4-bar guard still works, and a doji never counts as a down bar.

Run: python test_cab_legacy_osi.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import MetaTrader5 as mt5  # noqa: E402

from v2.execution.cab_legacy_manager import (  # noqa: E402
    CABLegacyManager,
    opposite_signal_2bar,
)

CHECKS = 0


def ok(cond, msg):
    global CHECKS
    assert cond, msg
    CHECKS += 1


def bar(open_, close_):
    return {"open": open_, "close": close_}


def old_osi(bar2, bar1, is_buy):
    """The rule as it was: a single inversion. Kept only to show the contrast."""
    b2_up = bar2["close"] > bar2["open"]
    b1_up = bar1["close"] > bar1["open"]
    return (b2_up and not b1_up) if is_buy else ((not b2_up) and b1_up)


def rates(bars):
    return np.array([(1_700_000_000 + i * 14400, b["open"], b["close"])
                     for i, b in enumerate(bars)],
                    dtype=[("time", "i8"), ("open", "f8"), ("close", "f8")])


def three(bar2, bar1, forming=None):
    """copy_rates_from_pos(..., 0, 3) returns [bar-2, bar-1, forming]: the method
    reads index 0 as bar2 and index 1 as bar1, and ignores the forming bar."""
    return rates([bar2, bar1, forming or bar(1.0, 1.0)])


def fake_manager(rates_array):
    class FakeGateway:
        def copy_rates_from_pos(self, symbol, timeframe, start, count):
            return rates_array

    mgr = object.__new__(CABLegacyManager)
    mgr.gateway = FakeGateway()
    mgr._osi_fired_bars = {}
    return mgr


def main():
    bullish = bar(1.1000, 1.1100)
    bearish = bar(1.1100, 1.0900)
    doji = bar(1.1000, 1.1000)

    # ---- the regression: the exact case that produced 37 closes / 0 winners ----
    ok(old_osi(bullish, bearish, is_buy=True) is True,
       "the OLD rule must fire on this case - otherwise the test is not pinning it")
    ok(opposite_signal_2bar(bullish, bearish, is_buy=True) is False,
       "a single down bar after a bullish bar must NOT close a long")

    # ---- the corrected rule ----
    ok(opposite_signal_2bar(bearish, bearish, is_buy=True) is True,
       "two consecutive down bars must close a long")
    ok(opposite_signal_2bar(bearish, bullish, is_buy=True) is False,
       "a down bar followed by an up bar is not an exit")
    ok(opposite_signal_2bar(bullish, bullish, is_buy=True) is False,
       "two up bars must not close a long")

    # ---- shorts are the mirror image, and the old bug was symmetric ----
    ok(old_osi(bearish, bullish, is_buy=False) is True,
       "the OLD rule fired on a single up bar against a short")
    ok(opposite_signal_2bar(bearish, bullish, is_buy=False) is False,
       "a single up bar must NOT close a short")
    ok(opposite_signal_2bar(bullish, bullish, is_buy=False) is True,
       "two consecutive up bars must close a short")
    ok(opposite_signal_2bar(bullish, bearish, is_buy=False) is False,
       "an up bar followed by a down bar is not an exit")

    # ---- doji: cab_bot.py uses explicit bearish/bullish tests, so a doji is neither.
    #      Treating it as "not bullish" would reintroduce a one-bar exit by the back door.
    ok(opposite_signal_2bar(bearish, doji, is_buy=True) is False,
       "a doji must not count as the second down bar")
    ok(opposite_signal_2bar(doji, doji, is_buy=False) is False,
       "two dojis must not close a short")

    # ---- method level: it must actually use the rule, and keep the once-per-bar guard ----
    mgr = fake_manager(three(bullish, bearish))          # the old killer case
    ok(mgr._detect_opposite_signal("X", is_buy=True) is False,
       "the method must not fire on the old single-bar case")

    mgr = fake_manager(three(bearish, bearish))
    ok(mgr._detect_opposite_signal("X", is_buy=True) is True,
       "the method must fire on two consecutive down bars")
    ok(mgr._detect_opposite_signal("X", is_buy=True) is False,
       "the same H4 bar must not fire twice")

    # a new bar (new time) may fire again
    mgr._osi_fired_bars["X"] = -1
    ok(mgr._detect_opposite_signal("X", is_buy=True) is True,
       "a different bar time must be allowed to fire")

    # short side through the method: fires on two up bars, not on one
    ok(fake_manager(three(bullish, bullish))._detect_opposite_signal("X", is_buy=False) is True,
       "two consecutive up bars must close a short through the method")
    ok(fake_manager(three(bearish, bullish))._detect_opposite_signal("X", is_buy=False) is False,
       "one up bar must not close a short through the method")

    print(f"test_cab_legacy_osi: {CHECKS} checks passed")


if __name__ == "__main__":
    main()
