"""Beta book (CRYPTO-BETA): target weights, exactly as measured. No orders, no MT5.

Frozen spec:  research/alpha/SPECS_BETA1.md (39f7fd1)
Measured:     docs/V2_BETA1_TEST_2026-11-16.md
              +3.74%/yr net, 4.8% vol, MDD -11.9%, 4/4 conditions pass,
              81.5% of net P&L is BTC/ETH, ex-crypto E3 +0.04%/yr.

Why this module exists and why it holds only arithmetic: the next step in the spec is a
10-day shadow that logs intended orders and measures slippage before anything is sent
(SPECS_BETA1 section 6). The shadow must compare against the SAME function that produced the
backtest. A re-implementation inside the runner would be a different book wearing the same name,
and any disagreement would surface as "execution slippage" instead of a bug.

Lag, stated because it is easy to get wrong: the tested arm sets
    w[t] = sign(close[t-2] / close[t-62] - 1) * min(0.10 / vol60[t-1], 2.0)
i.e. the signal is one session older than the spec's prose ("decision at close t-1"). That is
what was measured and it is strictly causal. It is reproduced here rather than "fixed", because
changing it would mean the product is not the book that passed BETA1. Do not tidy it.

Units: `target_weights` returns PORTFOLIO weights (sum of |w| = gross exposure, ~0.44x NAV at
the measured sizing). The backtest's per-asset sub-book weight is `N * portfolio_weight`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LOOKBACK = 60          # sessions for the trend signal
VOL_WIN = 60           # sessions for the volatility estimate
TARGET = 0.10          # annualised vol target per asset
CAP = 2.0              # max per-asset sub-book weight
PERIODS_D = 252
LABEL = "CRYPTO-BETA"

# The 17 instruments of SPECS_BETA1 section 1: broker symbol AND a carry that is a rate.
UNIVERSE = (
    "^GSPC", "^NDX", "^GDAXI", "^FTSE", "^N225",
    "EURUSD=X", "GBPUSD=X", "USDJPY=X", "AUDUSD=X", "USDCAD=X", "USDCHF=X", "DX-Y.NYB",
    "GC=F", "SI=F", "HG=F",
    "BTC-USD", "ETH-USD",
)
CRYPTO = ("BTC-USD", "ETH-USD")

# Exness Standard mapping, identical to research/alpha/financing.py MAP for these 17.
BROKER_SYMBOL = {
    "^GSPC": "US500m", "^NDX": "USTECm", "^GDAXI": "DE30m", "^FTSE": "UK100m", "^N225": "JP225m",
    "EURUSD=X": "EURUSDm", "GBPUSD=X": "GBPUSDm", "USDJPY=X": "USDJPYm", "AUDUSD=X": "AUDUSDm",
    "USDCAD=X": "USDCADm", "USDCHF=X": "USDCHFm", "DX-Y.NYB": "DXYm",
    "GC=F": "XAUUSDm", "SI=F": "XAGUSDm", "HG=F": "XCUUSDm",
    "BTC-USD": "BTCUSDm", "ETH-USD": "ETHUSDm",
}


def target_weights(closes: pd.DataFrame, hold_date) -> pd.Series:
    """Portfolio weights to hold on `hold_date`, from closes strictly before it.

    `closes` must contain the 17 UNIVERSE columns (extra columns are ignored) and be indexed by
    ascending session dates. Rows on or after `hold_date` are discarded, so this cannot see the
    day it trades into.
    """
    missing = [c for c in UNIVERSE if c not in closes.columns]
    if missing:
        raise ValueError(f"closes missing universe columns: {missing}")

    panel = closes.loc[:, list(UNIVERSE)].sort_index()
    prior = panel.loc[panel.index < pd.Timestamp(hold_date)]
    if len(prior) < max(VOL_WIN + 1, LOOKBACK + 2):
        raise ValueError(f"need >= {max(VOL_WIN + 1, LOOKBACK + 2)} prior sessions, "
                         f"got {len(prior)}")

    last = prior.iloc[-1]
    rets = prior.pct_change()
    vol = rets.iloc[-VOL_WIN:].std(ddof=1) * np.sqrt(PERIODS_D)
    with np.errstate(divide="ignore", invalid="ignore"):
        size = (TARGET / vol).clip(upper=CAP)
    signal = np.sign(prior.iloc[-2] / prior.iloc[-2 - LOOKBACK] - 1.0).clip(lower=0.0)

    raw = (signal * size).replace([np.inf, -np.inf], np.nan).dropna()
    if raw.empty:
        return pd.Series(0.0, index=list(UNIVERSE), dtype=float)
    # Equal sub-books: the tested arm averages the N active sub-books each day. Live, all 17
    # have data, so the divisor is the number of instruments with a usable vol estimate.
    return (raw / len(raw)).reindex(list(UNIVERSE), fill_value=0.0).astype(float)


def crypto_share_of_exposure(weights: pd.Series) -> float:
    """Crypto share of gross exposure, printed every rebalance (SPECS_BETA1 condition 5)."""
    total = float(weights.abs().sum())
    if total == 0.0:
        return 0.0
    return float(weights.reindex(list(CRYPTO)).abs().sum() / total)
