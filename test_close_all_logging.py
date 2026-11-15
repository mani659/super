"""Regression test: formatting a closed position must not require optional fields.

On 2026-11-16 01:05 the flatten job closed USDJPYm, then died formatting the result
because OrderSendResult has no `.profit` attribute. Four of five tickets were left
open with no job running. This test pins the formatter against a minimal result
object, which is what the MT5 API actually returns.
"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tools.close_all as ca  # noqa: E402


def main():
    pos = SimpleNamespace(ticket=2767490611, symbol="GBPUSDm", profit=-2.91)
    res = SimpleNamespace(price=1.32304, deal=2554379138)   # no .profit, as in MT5
    line = ca.describe_close(pos, res)
    assert "CLOSED #2767490611" in line, line
    assert "GBPUSDm" in line, line
    assert "1.32304" in line, line
    assert "profit_at_snapshot -2.91" in line, line

    # an even barer object (no deal at all) must still format
    res2 = SimpleNamespace(price=48.7)
    line2 = ca.describe_close(pos, res2)
    assert "deal ?" in line2, line2

    print("test_close_all_logging: 2 checks passed")


if __name__ == "__main__":
    main()
