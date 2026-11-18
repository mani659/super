"""Can the funding carry be run inside a funded/prop account?

This is NOT a strategy test and adds no trials to the count. It is a structural
arithmetic probe on data already cached by funding_data.py: given the rule shape
that crypto prop accounts actually publish (static max drawdown + daily loss
limit, both measured on equity including floating P&L), how much of the carry
can an account hold before the rules close it?

Two structures are compared.

  carry   : long spot + short perp, delta-neutral. This is the object measured
            in SPECS_FUNDING.md. It requires a spot leg.
  naked   : short perp only. This is the only thing a perp-only prop account
            can hold. It is not delta-neutral; it is a short-volatility bet on
            funding staying positive.

For each, the probe reports, over rolling 252-day windows:
  - breach rate under a 6% static drawdown and a 3% daily loss (Propr Classic
    1-Step, the loosest published crypto-perp rule set found),
  - the return of the windows that survived,
  - days needed to reach a +10% target for survivors.

Usage:  python research/alpha/prop_account_math.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import funding_data  # noqa: E402

SYMBOLS = ("BTCUSDT", "ETHUSDT")
EXPOSURES = (0.25, 0.50, 0.75, 1.00, 1.25, 2.00)
WINDOW = 252
DD_LIMIT = 0.06      # static, from starting balance
DAILY_LIMIT = 0.03   # single-day equity loss
TARGET = 0.10


def daily_frame(symbol: str) -> pd.DataFrame:
    """One row per UTC day: perp return and funding credited to a short."""
    d = funding_data.load(symbol)

    perp = d["perp"].copy()
    perp["date"] = pd.to_datetime(perp["date"], utc=True).dt.floor("D")
    perp = perp.drop_duplicates("date").set_index("date")["close"].astype(float)
    perp = perp.sort_index()
    ret = perp.pct_change()

    f = d["funding"].copy()
    f["date"] = pd.to_datetime(f["time_utc"], utc=True).dt.floor("D")
    # rate is per interval; a short receives rate when rate > 0
    fund = f.groupby("date")["rate"].sum().astype(float)

    out = pd.concat([ret.rename("r"), fund.rename("f")], axis=1).dropna()
    return out


def run_window(r: np.ndarray, f: np.ndarray, L: float, hedge: bool) -> dict:
    """Walk one window. Returns breach flag, final equity, days to target."""
    equity = 1.0
    peak = 1.0
    for i in range(len(r)):
        day_start = equity
        if hedge:
            # spot long + perp short: only basis noise survives; carry is the funding
            gross = L * f[i]
        else:
            gross = -L * r[i] + L * f[i]
        equity = day_start + gross
        # daily loss limit is measured against the day's starting equity
        if (day_start - equity) >= DAILY_LIMIT:
            return {"breach": True, "equity": equity, "days": np.nan}
        peak = max(peak, equity)
        if equity <= 1.0 - DD_LIMIT:
            return {"breach": True, "equity": equity, "days": np.nan}
        if equity >= 1.0 + TARGET:
            return {"breach": False, "equity": equity, "days": i + 1}
    return {"breach": False, "equity": equity, "days": np.nan}


def simulate_two_stage(r: np.ndarray, f: np.ndarray, L: float, hedge: bool,
                       fee: float = 999.0, split: float = 0.80,
                       capital: float = 100_000.0) -> dict:
    """Evaluation then funded, each up to 252 days, same rules both stages.

    Evaluation: pass on +10%, fail on breach, forfeit the fee.
    Funded: no target; a payout is `split` of the gain if the year is survived,
    zero if breached (breach is permanent and forfeits the account).
    """
    def walk(seg_r, seg_f, target):
        equity = 0.0
        for i in range(len(seg_r)):
            start = equity
            gross = L * seg_f[i] if hedge else (-L * seg_r[i] + L * seg_f[i])
            equity = start + capital * gross
            if (start - equity) >= DAILY_LIMIT * capital:
                return None, i
            if equity <= -DD_LIMIT * capital:
                return None, i
            if target is not None and equity >= target * capital:
                return equity, i
        return equity, len(seg_r) - 1

    # evaluation on the first 252 days, funded stage on the following 252
    gain, _ = walk(r[:WINDOW], f[:WINDOW], TARGET)
    if gain is None:
        return {"passed": False, "payoff": -fee, "funded_survived": False}
    funded_gain, _ = walk(r[WINDOW:2 * WINDOW], f[WINDOW:2 * WINDOW], None)
    if funded_gain is None:
        return {"passed": True, "payoff": -fee, "funded_survived": False}
    return {"passed": True, "payoff": split * funded_gain - fee, "funded_survived": True}


def probe(symbol: str) -> list[dict]:
    df = daily_frame(symbol)
    r = df["r"].to_numpy()
    f = df["f"].to_numpy()

    rows = []
    for hedge in (True, False):
        for L in EXPOSURES:
            res = [run_window(r[s:s + WINDOW], f[s:s + WINDOW], L, hedge)
                   for s in range(0, len(df) - WINDOW + 1)]
            n = len(res)
            breached = sum(1 for x in res if x["breach"])
            hits = [x["days"] for x in res if not np.isnan(x["days"])]
            two = []
            for s in range(0, len(df) - 2 * WINDOW + 1):
                two.append(simulate_two_stage(
                    r[s:s + 2 * WINDOW], f[s:s + 2 * WINDOW], L, hedge))
            rows.append({
                "symbol": symbol,
                "structure": "carry" if hedge else "naked",
                "exposure": L,
                "windows": n,
                "breach_rate": breached / n if n else np.nan,
                "pass_rate": len(hits) / n if n else np.nan,
                "median_days_to_target": float(np.median(hits)) if hits else np.nan,
                "ev_per_eval": float(np.mean([x["payoff"] for x in two])),
            })
    return rows


def tail_table(symbol: str) -> list[dict]:
    """How often does a naked short breach each rule on a single day?"""
    df = daily_frame(symbol)
    r = df["r"].to_numpy()
    rows = []
    for L in EXPOSURES:
        daily_hit = float(np.mean(L * r >= DAILY_LIMIT))
        # a single day that alone exceeds the static drawdown
        dd_hit = float(np.mean(L * r >= DD_LIMIT))
        rows.append({"symbol": symbol, "exposure": L,
                     "days_hit_daily_3pct": daily_hit,
                     "days_hit_dd_6pct": dd_hit})
    return rows


if __name__ == "__main__":
    pd.set_option("display.width", 160)
    out = []
    for s in SYMBOLS:
        out.extend(probe(s))
    res = pd.DataFrame(out)
    print("=== rolling 252-day windows, 6% static DD + 3% daily limit, 10% target ===")
    print(res.to_string(index=False,
                        formatters={"breach_rate": "{:.1%}".format,
                                    "pass_rate": "{:.1%}".format,
                                    "median_days_to_target": "{:.0f}".format,
                                    "ev_per_eval": "{:+,.0f}".format}))

    tails = pd.DataFrame([row for s in SYMBOLS for row in tail_table(s)])
    print("\n=== share of all days on which a naked short alone breaches the rule ===")
    print(tails.to_string(index=False,
                          formatters={"days_hit_daily_3pct": "{:.2%}".format,
                                      "days_hit_dd_6pct": "{:.2%}".format}))

    print("\n=== diagnostic: of the evaluations that pass, how many funded years survive? ===")
    for s in SYMBOLS:
        df = daily_frame(s)
        r, f = df["r"].to_numpy(), df["f"].to_numpy()
        for L in (0.25, 1.00):
            passed = survived = 0
            for st in range(0, len(df) - 2 * WINDOW + 1):
                seg = slice(st, st + 2 * WINDOW)
                one = simulate_two_stage(r[seg], f[seg], L, False)
                if one["passed"]:
                    passed += 1
                    if one["funded_survived"]:
                        survived += 1
            rate = f"{survived / passed:.1%}" if passed else "n/a"
            print(f"  {s} L={L:.2f}: passed {passed:>5}, "
                  f"funded years survived {survived:>5} ({rate})")

