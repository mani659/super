"""Beta-book weights, BETA1b construction. NOT A DEPLOYABLE PRODUCT. No orders, no MT5.

Measured:  docs/V2_BETA1B_TEST_2026-11-18.md  (D25)
           +0.79%/yr, 2.7% vol, MDD -6.2%, CI [-0.23%, +1.29%] -> condition 1 FAILS.
           At the same volatility a static hold of the same 17 earns +1.49%/yr (SR 0.55).
           The book is therefore not traded: see docs/V2_OWNER_DECISION_2026-11-14.md D25.

Why keep the module at all: the BETA1 rule (union-calendar row shifts, /number-of-available)
was measured at +3.74%/yr and is WRONG - it held 9.4 of 17 assets per day. If this module kept
that rule, someone would eventually run the superseded book under the validated name. It now
implements the corrected construction and says, in the docstring, that the result does not earn.
The shadow and the tests pin it so the discrepancy cannot come back as "slippage".

Construction (SPECS_BETA1b, frozen f2252bd):
  * each asset uses its OWN session series (no union-calendar row shifts, no forward-fill);
  * signal: close / close 60 own sessions ago > 1 (long-only);
  * vol: stdev of the last 60 own-session returns, requiring >= 45 observations;
  * sub-book weight = signal * min(0.10 / vol, 2.0);
  * portfolio weight = sub-book weight / 17, ALWAYS 17 - never the number of available assets.
    A missing asset leaves the book under-allocated; it is never relevered.

Lag: the position held from the next session is computed from the last completed close
(decision at close t, position from t+1). That is what BETA1b measured.

Units: `target_weights` returns PORTFOLIO weights (sum of |w| = gross exposure, ~0.44x NAV at
the measured sizing). The sub-book weight is 17 * portfolio_weight.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

LOOKBACK = 60          # own sessions for the trend signal
VOL_WIN = 60           # own-session returns for the volatility estimate
MIN_OBS = 45           # holidays are tolerated, not fabricated
TARGET = 0.10          # annualised vol target per asset
CAP = 2.0              # max per-asset sub-book weight
PERIODS_D = 252        # session-based vol estimate
N_ASSETS = 17          # FIXED divisor (SPECS_BETA1b section 2)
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


def _asset_weight(series: pd.Series) -> float:
    """Sub-book weight for one asset from its own completed closes. 0.0 if not tradeable."""
    s = series.dropna().sort_index()
    if len(s) < LOOKBACK + 1:
        return 0.0
    rets = s.pct_change().iloc[-VOL_WIN:]
    if int(rets.count()) < MIN_OBS:
        return 0.0
    vol = float(rets.std(ddof=1)) * math.sqrt(PERIODS_D)
    if not math.isfinite(vol) or vol < 0.0:
        return 0.0
    # A zero-vol series gives the cap, not a skipped asset: min(0.10/0, 2.0) = 2.0.
    size = CAP if vol == 0.0 else min(TARGET / vol, CAP)
    signal = 1.0 if float(s.iloc[-1]) / float(s.iloc[-1 - LOOKBACK]) - 1.0 > 0.0 else 0.0
    return signal * size


def target_weights(closes: pd.DataFrame, hold_date) -> pd.Series:
    """Portfolio weights to hold from `hold_date`, from closes strictly before it.

    `closes` must contain the 17 UNIVERSE columns (extra columns are ignored). Rows may contain
    holes: each asset is evaluated on its own sessions, exactly as BETA1b measured. Rows on or
    after `hold_date` are discarded, so this cannot see the day it trades into.
    """
    missing = [c for c in UNIVERSE if c not in closes.columns]
    if missing:
        raise ValueError(f"closes missing universe columns: {missing}")

    panel = closes.loc[:, list(UNIVERSE)].sort_index()
    prior = panel.loc[panel.index < pd.Timestamp(hold_date)]
    if len(prior) < max(VOL_WIN + 1, LOOKBACK + 2):
        raise ValueError(f"need >= {max(VOL_WIN + 1, LOOKBACK + 2)} prior sessions, "
                         f"got {len(prior)}")

    raw = pd.Series({c: _asset_weight(prior[c]) for c in UNIVERSE}, dtype=float)
    return (raw / N_ASSETS).reindex(list(UNIVERSE), fill_value=0.0).astype(float)


def crypto_share_of_exposure(weights: pd.Series) -> float:
    """Crypto share of gross exposure, printed every rebalance (SPECS_BETA1 condition 5)."""
    total = float(weights.abs().sum())
    if total == 0.0:
        return 0.0
    return float(weights.reindex(list(CRYPTO)).abs().sum() / total)
