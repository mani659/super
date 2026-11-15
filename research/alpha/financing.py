"""Financing as a first-class input, not an afterthought.

Why this module exists: the first trend screen charged spread but not swap, and reported
SR 0.65 where the broker's real financing brings the same book to 0.48 — 26% of gross
return. Every future strategy arm must pass through here, or its numbers are not
comparable to anything else in this programme.

Units. This broker quotes swap in **points per day** (swap_mode="points"). The conversion
is

    carry_ann = swap_points * tick_size * 365 / price

so a position of notional N costs carry_ann * N per year. Anchor: EURUSDm pays
-5.6 pts/day at 1.1021, which is -1.85%/yr — close to the EUR/USD rate differential,
which is what made the conversion believable in the first place.

Sign convention. Carry keeps the broker's sign (negative = charged to the holder).
`daily_drag` returns a **cost**: positive when financing is charged, so a backtest nets
as `net = gross - spread_cost - financing_drag`. Getting this sign wrong turns a charge
into a subsidy, which is the single easiest way to fabricate an edge here.

Known-answer tests live in `test_financing.py` and were committed before any arm used
this module.
"""
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CSV = os.path.join(HERE, "broker_symbols.csv")

# panel asset -> broker symbol (Exness Standard). Only symbols with a genuine equivalent
# are mapped; anything unmapped gets zero carry, which flatters the strategy.
MAP = {
    "BTC-USD": "BTCUSDm", "ETH-USD": "ETHUSDm",
    "GC=F": "XAUUSDm", "SI=F": "XAGUSDm", "HG=F": "XCUUSDm",
    "CL=F": "USOILm", "NG=F": "XNGUSDm",
    "^GSPC": "US500m", "^NDX": "USTECm", "^GDAXI": "DE30m",
    "^FTSE": "UK100m", "^N225": "JP225m",
    "EURUSD=X": "EURUSDm", "GBPUSD=X": "GBPUSDm", "USDJPY=X": "USDJPYm",
    "AUDUSD=X": "AUDUSDm", "USDCAD=X": "USDCADm", "USDCHF=X": "USDCHFm",
    "DX-Y.NYB": "DXYm",
}

# Beyond this, the "carry" is a unit artefact, not a rate (nat gas comes back at -206%/yr
# and oil shorts at -72%/yr under this broker's point convention). Dropped with a warning
# rather than silently shaping the result.
MAX_ABS_ANNUAL = 0.30


def annual_carry(swap_points, tick_size, price):
    """Swap in points/day -> annual fraction of notional.

    annual = points * tick_size * 365 / price. Contract size cancels because a 1-point
    move is worth tick_size * contract in currency, and notional is price * contract.
    """
    if price is None or price <= 0 or tick_size is None:
        return float("nan")
    return float(swap_points) * float(tick_size) * 365.0 / float(price)


def build_table(path=DEFAULT_CSV):
    """Load the broker snapshot and add/recompute the annual carry columns."""
    df = pd.read_csv(path)
    if "ref_price" not in df.columns:
        raise ValueError("broker table needs a ref_price column")
    for side in ("long", "short"):
        col = f"carry_{side}_ann"
        calc = [
            annual_carry(r.swap_long if side == "long" else r.swap_short,
                         r.tick_size, r.ref_price)
            if r.swap_mode == "points" else float("nan")
            for r in df.itertuples()
        ]
        df[col] = calc
    return df


def carry_map(path=DEFAULT_CSV, mapping=MAP, max_abs=MAX_ABS_ANNUAL):
    """Panel-asset -> (long carry, short carry), annual fractions.

    Returns (carry, dropped). `dropped` is [(panel_sym, long, short)] for entries whose
    rate is implausible and therefore excluded from the book. Callers must print it.
    """
    b = build_table(path).set_index("symbol")
    carry, dropped = {}, []
    for panel_sym, broker_sym in mapping.items():
        if broker_sym not in b.index:
            continue
        cl = float(b.loc[broker_sym, "carry_long_ann"])
        cs = float(b.loc[broker_sym, "carry_short_ann"])
        if pd.isna(cl) or pd.isna(cs):
            continue
        if abs(cl) > max_abs or abs(cs) > max_abs:
            dropped.append((panel_sym, cl, cs))
            continue
        carry[panel_sym] = (cl, cs)
    return carry, dropped


def daily_drag(weights, carry, days=365.0):
    """Per-asset daily financing cost for a weight matrix.

    weights: DataFrame of position weights (long > 0, short < 0).
    carry:   {asset: (carry_long_ann, carry_short_ann)} as returned by carry_map.
    Returns a DataFrame of the same shape; positive = cost, so net = gross - drag.
    Unmapped symbols are charged zero and that is a known optimistic bias.
    """
    long_carry = pd.Series({c: carry.get(c, (0.0, 0.0))[0] for c in weights.columns})
    short_carry = pd.Series({c: carry.get(c, (0.0, 0.0))[1] for c in weights.columns})
    held_long = weights.clip(lower=0.0)
    held_short = -weights.clip(upper=0.0)
    return (held_long * (-long_carry) + held_short * (-short_carry)) / days


def cost_report(weights, carry, days=365.0):
    """Annual financing drag of a book plus the exposure context needed to read it."""
    drag = daily_drag(weights, carry, days)
    per_asset_ann = drag.mean(axis=0, skipna=True) * days
    return {
        "drag_ann": float(drag.mean(axis=1, skipna=True).mean() * days),
        "mean_gross_exposure": float(weights.abs().mean().mean()),
        "long_share": float((weights > 0).sum().sum() / weights.notna().sum().sum()),
        "per_asset_ann": per_asset_sorted(per_asset_ann),
    }


def per_asset_sorted(series):
    return {k: float(v) for k, v in series.sort_values().items()}
