"""Known-answer tests for financing.py, written before any arm uses the module.

The point is not coverage, it is arithmetic that a human can check on paper:

  EURUSDm pays -5.6 swap points/day. One point on one lot is $1.00, so the long side
  costs $5.60/day = $2,044/yr. On 1 lot that is 2044 / (1.1021 * 100,000) = 1.8546%/yr.

If the conversion, the sign, or the notional is wrong, at least one of these fails.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pandas as pd  # noqa: E402

import financing  # noqa: E402

CHECKS = 0


def ok(cond, msg):
    global CHECKS
    assert cond, msg
    CHECKS += 1


def close(a, b, tol=1e-9, msg=""):
    ok(abs(a - b) <= tol, f"{msg}: {a} != {b} (tol {tol})")


def main():
    # 1. hand-computed annual carry: -5.6 pts/day at 1.1021 -> -1.8546%/yr
    cl = financing.annual_carry(-5.6, 1e-05, 1.1021)
    close(cl, -0.0185464113964, 1e-11, "EURUSDm long carry")

    # 2. the same number in money: 1 lot, 365 days, $5.60/day
    money = cl * 1.1021 * 100_000
    close(money, -2044.0, 1e-6, "EURUSDm 1-lot annual cost")

    # 3. zero swap is exactly zero, not a rounding dust
    ok(financing.annual_carry(0.0, 1e-05, 1.1021) == 0.0, "zero swap")

    # 4. a degenerate price must not raise, it must return nan
    ok(math.isnan(financing.annual_carry(-5.6, 1e-05, 0.0)), "price=0 -> nan")

    # 5. daily drag on a half-weight long EURUSDm
    carry = {"EURUSD=X": (cl, 0.0)}
    weights = pd.DataFrame({"EURUSD=X": [0.5]})
    drag = financing.daily_drag(weights, carry)
    close(float(drag.iloc[0, 0]), 0.5 * abs(cl) / 365.0, 1e-15, "half-weight long drag")
    ok(float(drag.iloc[0, 0]) > 0, "a charged long is a positive cost")

    # 6. the short side of EURUSDm pays nothing on this broker -> zero drag
    short_w = pd.DataFrame({"EURUSD=X": [-0.5]})
    close(float(financing.daily_drag(short_w, carry).iloc[0, 0]), 0.0, 0.0,
         "short side is free")

    # 7. a synthetic charged short: -0.5 weight, -2%/yr -> +drags, same formula
    carry_s = {"X": (0.0, -0.02)}
    w_s = pd.DataFrame({"X": [-0.5]})
    close(float(financing.daily_drag(w_s, carry_s).iloc[0, 0]), 0.5 * 0.02 / 365.0,
          1e-15, "charged short drag")

    # 8. unmapped symbol is charged zero (known optimistic bias, documented)
    w_u = pd.DataFrame({"NOT_A_SYMBOL": [1.0]})
    close(float(financing.daily_drag(w_u, carry).iloc[0, 0]), 0.0, 0.0,
          "unmapped symbol")

    # 9. real table: the implausible unit artefacts are dropped, not used
    real, dropped = financing.carry_map()
    names = {d[0] for d in dropped}
    ok("NG=F" in names, f"nat gas should be dropped as a unit artefact, got {sorted(names)}")
    ok("NG=F" not in real, "dropped symbols must not reach the book")
    ok("EURUSD=X" in real and abs(real["EURUSD=X"][0] - cl) < 1e-6,
       "EURUSDm carry from the real table matches the hand computation")
    ok(all(abs(v[0]) <= financing.MAX_ABS_ANNUAL and abs(v[1]) <= financing.MAX_ABS_ANNUAL
           for v in real.values()), "no surviving carry exceeds the plausibility bound")

    # 10. cost_report agrees with daily_drag (one implementation, not two)
    rep = financing.cost_report(weights, carry)
    close(rep["drag_ann"], float(drag.iloc[0, 0]) * 365.0, 1e-15, "cost_report drag")
    close(rep["mean_gross_exposure"], 0.5, 1e-15, "gross exposure")
    close(rep["long_share"], 1.0, 1e-15, "long share")

    print(f"test_financing: {CHECKS} checks passed")


if __name__ == "__main__":
    main()
