#!/usr/bin/env python3
"""
backtest_grid_delay.py — CAB Standalone RESEARCH / BACKTEST ONLY.
===============================================================
Offline event study for TWO ideas only (no Zone Recovery,
no opposite-side hedge):

  A) GRID Theory 1 — delayed first live entry at current "addon depth"
  B) INV ADX>60   — delayed entry (~1h and/or simple LTF confirm)

NEVER touches live logic: no imports from strat_*.py / main.py /
config.py (config.py is currently unimportable anyway — bare
`XAGUSDm` on line 6 raises NameError; reported, not fixed here).
Production definitions are vendored as exact offline ports
(see OFFLINE PORTS section) and cross-checked by --validate.

Usage:
  python backtest_grid_delay.py [--symbols XAUUSDm,BTCUSDm] [--start 2025-03-01]
      [--end 2026-09-24] [--theory both|grid|inv] [--depth 1.0] [--skip-adx 30]
      [--sensitivity] [--csv-dir PATH] [--events PATH] [--out DIR]
      [--terminal PATH] [--validate]

Outputs (default --out cab/research/out relative to this file):
  grid_theory1_events.csv, inv_delay_events.csv,
  grid_theory1_sensitivity.csv, summary.md
"""

import argparse
import csv
import math
import os
import statistics
import sys
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# PARAMETERS (CLI-overridable; defaults mirror production)
# ---------------------------------------------------------------------------
FALLBACK_SYMBOLS = ['XAUUSDm', 'BTCUSDm', 'ETHUSDm', 'USTECm', 'USOILm',
                    'EURUSDm', 'GBPUSDm', 'USDJPYm', 'EURGBPm', 'AUDNZDm',
                    'XAGUSDm']
CAB_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS - Copy (2)\terminal64.exe"

ATR_PERIOD = 14          # config.ATR_PERIOD
ATR_MULT_SL = 2.5        # config.ATR_MULT_SL (notional risk unit)
ADX_PERIOD = 14
GRID_ADX_MAX = 30        # grid regime gate (strat_grid)
GRID_KILL_ADX = 35       # grid kill switch
INV_ADX_MIN = 60         # inversion regime gate (strat_inversion)
INV_VALID_ADX = 55       # B1/B2 "still valid" floor (study choice, documented)
HOLD_H_GRID = 48         # max hold, grid sims (hours)
HOLD_H_INV = 12          # max hold, inversion sims (hours)
REAPER_R = -0.5          # inversion REAPER trigger R
REAPER_BODY_FRAC = 0.5   # config.REAPER_BODY_ATR_FRACTION (× H1 ATR)
HARVESTER_R = 2.0        # inversion HARVESTER trigger R
PROTECTOR_R = 1.0        # inversion PROTECTOR arm R (BE floor, no buffer)
DEPTHS = (0.75, 1.0, 1.25)
SKIPS = (30, 35)

H4_SEC, H1_SEC, M15_SEC = 14400, 3600, 900


def _need(name):
    try:
        return __import__(name)
    except ImportError:
        print(f"FATAL: need package '{name}' (pip install {name})")
        sys.exit(2)


# ---------------------------------------------------------------------------
# OFFLINE PORTS — exact production math on closed-bar DataFrames.
# Prod reference: cab/shared_utils.py get_atr / get_adx_directional /
#   check_h4_inversion / check_exhaustion_filter; cab/strat_grid.py
#   addon spacing + exits; cab/strat_inversion.py REAPER/HARVESTER/
#   H1_STRUCT_INVALID. Prod evaluates on data INCLUDING the forming
# bar; the study uses CLOSED bars only (documented deviation).
# ---------------------------------------------------------------------------
def atr_series(df, period=ATR_PERIOD):
    pd = _need('pandas')
    np = _need('numpy')
    prev = df['close'].shift(1)
    tr = np.maximum(df['high'] - df['low'],
                    np.maximum((df['high'] - prev).abs(),
                               (df['low'] - prev).abs()))
    return tr.rolling(window=period).mean()


def adx_series(df, period=ADX_PERIOD):
    pd = _need('pandas')
    np = _need('numpy')
    up = df['high'] - df['high'].shift(1)
    down = df['low'].shift(1) - df['low']
    pdm = np.where((up > down) & (up > 0), up, 0.0)
    mdm = np.where((down > up) & (down > 0), down, 0.0)
    prev = df['close'].shift(1)
    tr = np.maximum(df['high'] - df['low'],
                    np.maximum((df['high'] - prev).abs(),
                               (df['low'] - prev).abs()))
    tr_s = pd.Series(tr, index=df.index).rolling(window=period).sum()
    pdm_s = pd.Series(pdm, index=df.index).rolling(window=period).sum()
    mdm_s = pd.Series(mdm, index=df.index).rolling(window=period).sum()
    safe_tr = tr_s.replace(0, np.nan)
    pdi = 100 * (pdm_s / safe_tr)
    mdi = 100 * (mdm_s / safe_tr)
    dx = 100 * ((pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan))
    return dx.rolling(window=period).mean()


def inversion_at(o, h, l, c, i):
    """Exact port of check_h4_inversion on closed bars: c1=bars[i],
    c2=bars[i-1]. Returns 'BULLISH' / 'BEARISH' / None."""
    c1o, c1h, c1l, c1c = o[i], h[i], l[i], c[i]
    c2o, c2h, c2l, c2c = o[i - 1], h[i - 1], l[i - 1], c[i - 1]
    if c1c > c1o and c2c < c2o and c1c > c2h:
        return "BULLISH"
    if c1c < c1o and c2c > c2o and c1c < c2l:
        return "BEARISH"
    return None


def wick_rejection(o, h, l, c, is_buy):
    """Exact port of check_exhaustion_filter for one closed bar."""
    rng = h - l
    if rng <= 0:
        return False
    if is_buy:
        return (h - max(o, c)) / rng > 0.5
    return (min(o, c) - l) / rng > 0.5


# ---------------------------------------------------------------------------
# DATA
# ---------------------------------------------------------------------------
def fetch_symbol(mt5, symbol, start, end):
    """Fetch H4/M15/H1 as DataFrames with datetime 'time'. Raises on gaps."""
    pd = _need('pandas')
    out = {}
    for tf, name in ((mt5.TIMEFRAME_H4, 'h4'), (mt5.TIMEFRAME_M15, 'm15'),
                     (mt5.TIMEFRAME_H1, 'h1')):
        rates = mt5.copy_rates_range(symbol, tf, start, end)
        if rates is None or len(rates) < 60:
            raise RuntimeError(f"{symbol} {name}: only "
                               f"{0 if rates is None else len(rates)} bars")
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        out[name] = df.sort_values('time').reset_index(drop=True)
    return out


def load_csv_symbol(csv_dir, symbol):
    """CSV input mode. Files: {SYMBOL}_H4.csv etc. Columns:
    time,open,high,low,close. time = 'YYYY-MM-DD HH:MM:SS'."""
    pd = _need('pandas')
    out = {}
    for name in ('H4', 'M15', 'H1'):
        p = os.path.join(csv_dir, f"{symbol}_{name}.csv")
        if not os.path.exists(p):
            raise RuntimeError(f"missing {p}")
        df = pd.read_csv(p)
        need = {'time', 'open', 'high', 'low', 'close'}
        if not need.issubset(set(df.columns)):
            raise RuntimeError(f"{p}: need columns {sorted(need)}")
        df['time'] = pd.to_datetime(df['time'])
        out[name.lower()] = df.sort_values('time').reset_index(drop=True)
    return out


class SymData:
    """Precomputed closed-bar series + as-of lookups for one symbol."""

    def __init__(self, dfs):
        np = _need('numpy')
        pd = _need('pandas')
        self.np = np
        self.h4 = dfs['h4']
        self.m15 = dfs['m15']
        self.h1 = dfs['h1']
        for k in ('h4', 'm15', 'h1'):
            d = self.__dict__[k]
            # Unit-proof epoch seconds: astype(int) is unit-dependent
            # (s/us/ns across pandas versions), floor-division is not.
            self.__dict__[k + '_t'] = (
                (d['time'] - pd.Timestamp("1970-01-01"))
                // pd.Timedelta("1s")).values.astype('int64')
            for col in ('open', 'high', 'low', 'close'):
                self.__dict__[f"{k}_{col[0]}"] = d[col].values.astype(float)
        self.h4_adx = adx_series(self.h4).values
        self.h4_atr = atr_series(self.h4).values
        self.h1_atr = atr_series(self.h1).values
        self.t0 = self.h4_t[0]
        self.t1 = self.h4_t[-1]

    def h4_closed_idx(self, t):
        """Index of last H4 bar with open_time + 14400 <= t."""
        return int(self.np.searchsorted(self.h4_t, t - H4_SEC, side='right')) - 1

    def h1_closed_idx(self, t):
        return int(self.np.searchsorted(self.h1_t, t - H1_SEC, side='right')) - 1

    def m15_range(self, t_from_excl, t_to_incl):
        """M15 row indices with open time in (t_from_excl, t_to_incl]."""
        lo = int(self.np.searchsorted(self.m15_t, t_from_excl, side='right'))
        hi = int(self.np.searchsorted(self.m15_t, t_to_incl, side='right')) - 1
        return lo, hi


# ---------------------------------------------------------------------------
# THEORY 1 — GRID delayed depth entry
# ---------------------------------------------------------------------------
def grid_events(sd):
    """Events: inversion + H4 ADX<30 on closed H4 bar (scan from idx 30)."""
    evs = []
    n = len(sd.h4)
    for i in range(30, n - 1):  # exclude forming bar
        a = sd.h4_adx[i]
        if math.isnan(a) or a >= GRID_ADX_MAX:
            continue
        d = inversion_at(sd.h4_o, sd.h4_h, sd.h4_l, sd.h4_c, i)
        if not d:
            continue
        atr = sd.h4_atr[i]
        if not (atr > 0) or math.isnan(atr):
            continue
        evs.append({"i": i, "direction": d,
                    "signal_time": int(sd.h4_t[i]) + H4_SEC,
                    "signal_price": float(sd.h4_c[i]),
                    "atr": float(atr), "adx": float(a)})
    return evs


def _adv(buy, sig_price, low, high):
    return sig_price - low if buy else high - sig_price


def classify_and_simulate_grid(sd, ev, depth_mult, skip):
    """One (depth, skip) combo. Returns dict with outcome + both sims."""
    buy = ev["direction"] == "BULLISH"
    sig, atr = ev["signal_price"], ev["atr"]
    risk = atr * ATR_MULT_SL
    t_end = ev["signal_time"] + HOLD_H_GRID * 3600
    lo, hi = sd.m15_range(ev["signal_time"], t_end)
    outcome, t_depth, depth_price, adx_depth = "SKIP_NO_DEPTH", None, None, None
    for j in range(lo, min(hi + 1, len(sd.m15_t))):
        t = int(sd.m15_t[j])
        ci = sd.h4_closed_idx(t)
        a = sd.h4_adx[ci] if ci >= 0 else float('nan')
        if not math.isnan(a) and a >= skip:
            outcome = "SKIP_ADX"
            break
        if _adv(buy, sig, sd.m15_l[j], sd.m15_h[j]) >= depth_mult * atr:
            outcome, t_depth = "ENTER_DEPTH", t
            depth_price = float(sd.m15_c[j])
            adx_depth = None if math.isnan(a) else float(a)
            break
    res = {"outcome_class": outcome, "t_depth": t_depth,
           "depth_price": depth_price, "adx_at_depth": adx_depth}
    if outcome == "ENTER_DEPTH":
        res.update(_sim_theory1(sd, ev, buy, sig, atr, risk, t_depth,
                                depth_price, depth_mult))
    else:
        res.update({k: None for k in
                    ("theory1_R_sl", "theory1_R_atr", "theory1_mae", "theory1_mfe", "theory1_exit")})
    res.update(_sim_live(sd, ev, buy, sig, atr, risk, depth_mult, skip))
    return res


def _track(buy, entry, risk, lo, hi):
    mae = (entry - lo) / risk if buy else (hi - entry) / risk
    mfe = (hi - entry) / risk if buy else (entry - lo) / risk
    return mae, mfe


def _sim_theory1(sd, ev, buy, sig, atr, risk, t_depth, entry, depth_mult):
    """ENTER_DEPTH sim from t_depth (no BASE leg). Exits: VWAP-proxy
    (signal touch) / ADX>35 kill / 48h hold. Kill checked first."""
    t_end = t_depth + HOLD_H_GRID * 3600
    lo, hi = sd.m15_range(t_depth, t_end)
    mae = mfe = 0.0
    for j in range(lo, min(hi + 1, len(sd.m15_t))):
        t = int(sd.m15_t[j])
        ci = sd.h4_closed_idx(t)
        a = sd.h4_adx[ci] if ci >= 0 else float('nan')
        m1, m2 = _track(buy, entry, risk, sd.m15_l[j], sd.m15_h[j])
        mae, mfe = max(mae, m1), max(mfe, m2)
        if not math.isnan(a) and a > GRID_KILL_ADX:
            px = float(sd.m15_c[j])
            r = ((px - entry) if buy else (entry - px)) / risk
            return {"theory1_R_sl": r, "theory1_R_atr": r * ATR_MULT_SL,
                    "theory1_mae": mae, "theory1_mfe": mfe, "theory1_exit": "ADX_KILL"}
        touch = sd.m15_h[j] >= sig if buy else sd.m15_l[j] <= sig
        if touch:
            r = ((sig - entry) if buy else (entry - sig)) / risk
            return {"theory1_R_sl": r, "theory1_R_atr": r * ATR_MULT_SL,
                    "theory1_mae": mae, "theory1_mfe": mfe, "theory1_exit": "VWAP_PROXY"}
    j = min(hi, len(sd.m15_t) - 1)
    px = float(sd.m15_c[j]) if hi >= lo else entry
    r = ((px - entry) if buy else (entry - px)) / risk
    return {"theory1_R_sl": r, "theory1_R_atr": r * ATR_MULT_SL,
            "theory1_mae": mae, "theory1_mfe": mfe, "theory1_exit": "MAX_HOLD"}


def _sim_live(sd, ev, buy, sig, atr, risk, depth_mult, skip):
    """LIVE baseline: BASE at signal + optional first addon at depth.
    Exits: ADX>35 kill / VWAP-target (band-aware) / 48h hold."""
    legs = [sig]
    addon = False
    t_end = ev["signal_time"] + HOLD_H_GRID * 3600
    lo, hi = sd.m15_range(ev["signal_time"], t_end)
    mae = mfe = 0.0
    for j in range(lo, min(hi + 1, len(sd.m15_t))):
        t = int(sd.m15_t[j])
        ci = sd.h4_closed_idx(t)
        a = sd.h4_adx[ci] if ci >= 0 else float('nan')
        atr_now = sd.h4_atr[ci] if ci >= 0 else atr
        n = len(legs)
        vwap = sum(legs) / n
        for px_entry in legs:
            m1, m2 = _track(buy, px_entry, risk, sd.m15_l[j], sd.m15_h[j])
            mae, mfe = max(mae, m1), max(mfe, m2)
        if not math.isnan(a) and a > GRID_KILL_ADX:
            return _live_out(sd, buy, legs, risk, float(sd.m15_c[j]),
                             mae, mfe, "ADX_KILL", addon)
        if math.isnan(a):
            tgt = None
        elif a < GRID_ADX_MAX:
            tgt = vwap + 0.5 * atr_now if buy else vwap - 0.5 * atr_now
        elif a <= GRID_KILL_ADX:
            tgt = vwap  # escape-hatch band: 10pt offset immaterial, use VWAP
        else:
            tgt = None
        if tgt is not None:
            hit = sd.m15_h[j] >= tgt if buy else sd.m15_l[j] <= tgt
            if hit:
                return _live_out(sd, buy, legs, risk, tgt,
                                 mae, mfe, "VWAP_TARGET", addon)
        if (not addon and not math.isnan(a) and a < skip
                and _adv(buy, sig, sd.m15_l[j], sd.m15_h[j]) >= depth_mult * atr):
            legs.append(float(sd.m15_c[j]))
            addon = True
    j = min(hi, len(sd.m15_t) - 1)
    px = float(sd.m15_c[j]) if hi >= lo else sig
    return _live_out(sd, buy, legs, risk, px, mae, mfe, "MAX_HOLD", addon)


def _live_out(sd, buy, legs, risk, px, mae, mfe, reason, addon):
    pnl = sum(((px - e) if buy else (e - px)) for e in legs)
    r = pnl / (len(legs) * risk)
    return {"live_R_sl": r, "live_R_atr": r * ATR_MULT_SL,
            "live_mae": mae, "live_mfe": mfe, "live_exit": reason,
            "addon_fired": addon}


# ---------------------------------------------------------------------------
# THEORY 2 — INV ADX>60 delayed entry
# ---------------------------------------------------------------------------
def inv_events(sd):
    evs = []
    n = len(sd.h4)
    for i in range(30, n - 1):
        a = sd.h4_adx[i]
        if math.isnan(a) or a <= INV_ADX_MIN:
            continue
        d = inversion_at(sd.h4_o, sd.h4_h, sd.h4_l, sd.h4_c, i)
        if not d:
            continue
        atr = sd.h4_atr[i]
        if not (atr > 0) or math.isnan(atr):
            continue
        evs.append({"i": i, "direction": d,
                    "signal_time": int(sd.h4_t[i]) + H4_SEC,
                    "signal_price": float(sd.h4_c[i]),
                    "atr": float(atr), "adx": float(a)})
    return evs


def _h1_against(sd, t, buy):
    """REAPER port: last closed H1 bar against dir AND body > 0.5x H1 ATR."""
    ci = sd.h1_closed_idx(t)
    if ci < 0:
        return False
    o, h, l, c = sd.h1_o[ci], sd.h1_h[ci], sd.h1_l[ci], sd.h1_c[ci]
    atr = sd.h1_atr[ci]
    if math.isnan(atr) or atr <= 0:
        return False
    against = (c < o) if buy else (c > o)
    return bool(against and abs(c - o) > REAPER_BODY_FRAC * atr)


def _h1_struct_invalid(sd, t, buy, px):
    """Port of H1_STRUCT_INVALID: M15 close beyond last-4-closed-H1 extreme."""
    ci = sd.h1_closed_idx(t)
    if ci < 3:
        return False
    if buy:
        return bool(px < min(sd.h1_l[ci - 3:ci + 1]))
    return bool(px > max(sd.h1_h[ci - 3:ci + 1]))


def _sim_inv(sd, ev, buy, entry, entry_time):
    """Mirror of manage_inversion_positions exits: REAPER / HARVESTER /
    H1_STRUCT_INVALID / PROTECTOR-BE (no buffer) / 12h hold.
    Per-bar priority in that order; protector arms silently at R>=1."""
    risk = ev["atr"] * ATR_MULT_SL
    t_end = entry_time + HOLD_H_INV * 3600
    lo, hi = sd.m15_range(entry_time, t_end)
    mae = mfe = 0.0
    be_armed = False
    for j in range(lo, min(hi + 1, len(sd.m15_t))):
        t = int(sd.m15_t[j])
        o, h, l, c = (sd.m15_o[j], sd.m15_h[j], sd.m15_l[j], sd.m15_c[j])
        m1, m2 = _track(buy, entry, risk, l, h)
        mae, mfe = max(mae, m1), max(mfe, m2)
        r = ((c - entry) if buy else (entry - c)) / risk
        if r <= REAPER_R and _h1_against(sd, t, buy):
            return {"R": r, "exit": "REAPER", "mae": mae, "mfe": mfe}
        if r >= HARVESTER_R and wick_rejection(o, h, l, c, buy):
            return {"R": r, "exit": "HARVESTER", "mae": mae, "mfe": mfe}
        if _h1_struct_invalid(sd, t, buy, c):
            return {"R": r, "exit": "STRUCT_INVALID", "mae": mae, "mfe": mfe}
        if be_armed and ((buy and l <= entry) or (not buy and h >= entry)):
            return {"R": 0.0, "exit": "PROTECTOR_BE",
                    "mae": mae, "mfe": mfe}
        if r >= PROTECTOR_R:
            be_armed = True
    j = min(hi, len(sd.m15_t) - 1)
    px = float(sd.m15_c[j]) if hi >= lo else entry
    r = ((px - entry) if buy else (entry - px)) / risk
    return {"R": r, "exit": "MAX_HOLD", "mae": mae, "mfe": mfe}


def inv_variants(sd, ev):
    """B0 baseline / B1 +1h if ADX>=55 / B2 +1h + M15 alignment."""
    buy = ev["direction"] == "BULLISH"
    out = {}
    b0 = _sim_inv(sd, ev, buy, ev["signal_price"], ev["signal_time"])
    out["b0"] = b0
    t_chk = ev["signal_time"] + 3600
    lo, hi = sd.m15_range(t_chk - M15_SEC, t_chk + M15_SEC * 2)
    chk = None
    for j in range(lo, min(hi + 1, len(sd.m15_t))):
        if int(sd.m15_t[j]) >= t_chk:
            chk = j
            break
    if chk is None:
        out["b1"] = {"status": "SKIP_NO_DATA"}
        out["b2"] = {"status": "SKIP_NO_DATA"}
        return out
    ci = sd.h4_closed_idx(int(sd.m15_t[chk]))
    a = sd.h4_adx[ci] if ci >= 0 else float('nan')
    if math.isnan(a) or a < INV_VALID_ADX:
        out["b1"] = {"status": "SKIP_ADX", "adx": None if math.isnan(a) else float(a)}
    else:
        px = float(sd.m15_c[chk])
        s = _sim_inv(sd, ev, buy, px, int(sd.m15_t[chk]))
        s["status"] = "ENTER"
        out["b1"] = s
    aligned = ((sd.m15_c[chk] > sd.m15_o[chk]) if buy
               else (sd.m15_c[chk] < sd.m15_o[chk]))
    if out["b1"].get("status") == "ENTER" and aligned:
        px = float(sd.m15_c[chk])
        s = _sim_inv(sd, ev, buy, px, int(sd.m15_t[chk]))
        s["status"] = "ENTER"
        out["b2"] = s
    else:
        out["b2"] = {"status": "SKIP_NO_CONFIRM"
                     if out["b1"].get("status") == "ENTER" else "SKIP_ADX"}
    return out


# ---------------------------------------------------------------------------
# VALIDATION — pandas ports vs independent manual-loop recomputation
# ---------------------------------------------------------------------------
def run_validate(sd_by_sym):
    np = _need('numpy')
    ok = True
    for sym, sd in list(sd_by_sym.items())[:3]:
        n = len(sd.h4)
        i = n - 5
        o, h, l, c = sd.h4_o, sd.h4_h, sd.h4_l, sd.h4_c
        # manual TR/ATR
        trs = [max(h[k] - l[k], abs(h[k] - c[k - 1]), abs(l[k] - c[k - 1]))
               for k in range(1, i + 1)]
        atr_m = sum(trs[-14:]) / 14
        atr_p = float(sd.h4_atr[i])
        # manual ADX (loop version of the same rolling math)
        ups = [h[k] - h[k - 1] for k in range(1, i + 1)]
        dns = [l[k - 1] - l[k] for k in range(1, i + 1)]
        pdm = [u if (u > d and u > 0) else 0.0 for u, d in zip(ups, dns)]
        mdm = [d if (d > u and d > 0) else 0.0 for u, d in zip(ups, dns)]
        dxs = []
        for k in range(13, len(trs)):
            s_tr = sum(trs[k - 13:k + 1])
            s_p = sum(pdm[k - 13:k + 1])
            s_m = sum(mdm[k - 13:k + 1])
            if s_tr <= 0 or (s_p + s_m) <= 0:
                dxs.append(float('nan'))
                continue
            dxs.append(100 * abs(s_p / s_tr - s_m / s_tr)
                       / ((s_p + s_m) / s_tr))
        adx_m = sum(v for v in dxs[-14:] if not math.isnan(v)) / 14
        adx_p = float(sd.h4_adx[i])
        inv_p = inversion_at(o, h, l, c, i)
        # brute-force inversion recheck
        c1 = (o[i], h[i], l[i], c[i])
        c2 = (o[i - 1], h[i - 1], l[i - 1], c[i - 1])
        inv_b = ("BULLISH" if c1[3] > c1[0] and c2[3] < c2[0] and c1[3] > c2[1]
                 else "BEARISH" if c1[3] < c1[0] and c2[3] > c2[0] and c1[3] < c2[2]
                 else None)
        good = (abs(atr_m - atr_p) < 1e-6 and abs(adx_m - adx_p) < 1e-6
                and inv_p == inv_b)
        print(f"  validate {sym}: ATR {atr_m:.5f}/{atr_p:.5f} "
              f"ADX {adx_m:.4f}/{adx_p:.4f} inv {inv_p} -> "
              f"{'PASS' if good else 'FAIL'}")
        ok = ok and good
    return ok


# ---------------------------------------------------------------------------
# OUTPUTS
# ---------------------------------------------------------------------------
GRID_COLS = ["symbol", "signal_time", "direction", "signal_price", "h4_atr",
             "adx_at_signal", "depth_mult", "skip_thresh", "t_depth",
             "depth_price", "adx_at_depth", "outcome_class",
             "theory1_R_sl", "theory1_R_atr", "theory1_mae", "theory1_mfe",
             "theory1_exit", "live_R_sl", "live_R_atr", "live_mae",
             "live_mfe", "live_exit", "addon_fired"]
INV_COLS = ["symbol", "signal_time", "direction", "signal_price", "h4_atr",
            "adx_at_signal", "b0_R", "b0_exit", "b0_mae", "b0_mfe",
            "b0_big", "b1_status", "b1_R", "b1_exit", "b2_status", "b2_R",
            "b2_exit"]


def fmt_ts(t):
    return datetime.utcfromtimestamp(int(t)).strftime("%Y-%m-%d %H:%M") \
        if t else ""


def summarize(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return {"n": 0}
    w = sum(1 for v in vals if v > 0)
    return {"n": len(vals), "mean": round(statistics.mean(vals), 4),
            "median": round(statistics.median(vals), 4),
            "p_le_neg1": round(sum(1 for v in vals if v <= -1)
                               / len(vals), 4),
            "p_gt_0": round(w / len(vals), 4)}


def main():
    ap = argparse.ArgumentParser(description="CAB delay-entry event study")
    ap.add_argument("--symbols", default=",".join(FALLBACK_SYMBOLS))
    ap.add_argument("--start", default="2025-03-01")
    ap.add_argument("--end", default=datetime.now().strftime("%Y-%m-%d"))
    ap.add_argument("--theory", default="both", choices=["both", "grid", "inv"])
    ap.add_argument("--depth", type=float, default=1.0)
    ap.add_argument("--skip-adx", type=float, default=30.0)
    ap.add_argument("--sensitivity", action="store_true")
    ap.add_argument("--csv-dir", default=None)
    ap.add_argument("--events", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--terminal", default=CAB_TERMINAL)
    ap.add_argument("--validate", action="store_true")
    args = ap.parse_args()

    base = os.path.dirname(os.path.abspath(__file__))
    out_dir = args.out or os.path.join(base, "out")
    os.makedirs(out_dir, exist_ok=True)
    symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
    start = datetime.strptime(args.start, "%Y-%m-%d")
    end = datetime.strptime(args.end, "%Y-%m-%d") + timedelta(days=1)

    # optional production-signal event list: symbol,signal_time,direction
    event_filter = {}
    if args.events:
        with open(args.events, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    ts = datetime.strptime(r["signal_time"].strip(),
                                           "%Y-%m-%d %H:%M")
                except (ValueError, KeyError):
                    continue
                event_filter.setdefault(r["symbol"].strip(), []).append(
                    (int(ts.timestamp()), r.get("direction", "").strip().upper()))

    # ---- data ----
    sd_by_sym, coverage = {}, {}
    if args.csv_dir:
        for sym in symbols:
            try:
                sd_by_sym[sym] = SymData(load_csv_symbol(args.csv_dir, sym))
                d = sd_by_sym[sym]
                coverage[sym] = (str(d.h4['time'].iloc[0])[:10],
                                 str(d.h4['time'].iloc[-1])[:10],
                                 len(d.h4))
            except Exception as e:
                coverage[sym] = (f"SKIP: {e}", "", 0)
        mt5 = None
    else:
        mt5 = _need('MetaTrader5')
        if not mt5.initialize(path=args.terminal, timeout=15000):
            print("MT5 initialize failed — use --csv-dir CSV mode. See README.")
            sys.exit(3)
        for sym in symbols:
            try:
                sd_by_sym[sym] = SymData(fetch_symbol(mt5, sym, start, end))
                d = sd_by_sym[sym]
                coverage[sym] = (str(d.h4['time'].iloc[0])[:10],
                                 str(d.h4['time'].iloc[-1])[:10],
                                 len(d.h4))
            except Exception as e:
                coverage[sym] = (f"SKIP: {e}", "", 0)
        mt5.shutdown()

    if args.validate:
        print("VALIDATION (pandas ports vs manual loops):")
        print("  ALL PASS" if run_validate(sd_by_sym) else "  FAILURES PRESENT")

    combos = ([(args.depth, args.skip_adx)] if not args.sensitivity
              else [(d, s) for d in DEPTHS for s in SKIPS])

    grid_rows, inv_rows, sens_rows = [], [], []
    for sym, sd in sd_by_sym.items():
        filt = event_filter.get(sym)
        # THEORY 1
        if args.theory in ("both", "grid"):
            evs = grid_events(sd)
            if filt:
                keep = []
                for ev in evs:
                    for (ft, fd) in filt:
                        if abs(ev["signal_time"] - ft) <= H4_SEC and \
                                (not fd or fd in (ev["direction"],
                                                  "BULLISH" if ev["direction"] == "BULLISH" else "BEARISH")):
                            keep.append(ev)
                            break
                evs = keep
            for ev in evs:
                for (dm, sk) in combos:
                    r = classify_and_simulate_grid(sd, ev, dm, sk)
                    grid_rows.append({
                        "symbol": sym,
                        "signal_time": fmt_ts(ev["signal_time"]),
                        "direction": "BUY" if ev["direction"] == "BULLISH" else "SELL",
                        "signal_price": round(ev["signal_price"], 5),
                        "h4_atr": round(ev["atr"], 5),
                        "adx_at_signal": round(ev["adx"], 2),
                        "depth_mult": dm, "skip_thresh": sk,
                        "t_depth": fmt_ts(r["t_depth"]),
                        "depth_price": (round(r["depth_price"], 5)
                                        if r["depth_price"] else ""),
                        "adx_at_depth": (round(r["adx_at_depth"], 2)
                                         if r["adx_at_depth"] is not None else ""),
                        "outcome_class": r["outcome_class"],
                        **{k: ("" if r[k] is None else round(r[k], 4))
                           for k in ("theory1_R_sl", "theory1_R_atr",
                                     "theory1_mae", "theory1_mfe")},
                        "theory1_exit": r["theory1_exit"] or "",
                        **{k: ("" if r[k] is None else round(r[k], 4))
                           for k in ("live_R_sl", "live_R_atr",
                                     "live_mae", "live_mfe")},
                        "live_exit": r["live_exit"],
                        "addon_fired": r["addon_fired"]})
        # THEORY 2
        if args.theory in ("both", "inv"):
            evs = inv_events(sd)
            if filt:
                keep = []
                for ev in evs:
                    for (ft, fd) in filt:
                        if abs(ev["signal_time"] - ft) <= H4_SEC and \
                                (not fd or fd == ev["direction"]):
                            keep.append(ev)
                            break
                evs = keep
            for ev in evs:
                v = inv_variants(sd, ev)
                b0 = v["b0"]
                row = {
                    "symbol": sym,
                    "signal_time": fmt_ts(ev["signal_time"]),
                    "direction": "BUY" if ev["direction"] == "BULLISH" else "SELL",
                    "signal_price": round(ev["signal_price"], 5),
                    "h4_atr": round(ev["atr"], 5),
                    "adx_at_signal": round(ev["adx"], 2),
                    "b0_R": round(b0["R"], 4), "b0_exit": b0["exit"],
                    "b0_mae": round(b0["mae"], 4),
                    "b0_mfe": round(b0["mfe"], 4),
                    "b0_big": b0["mfe"] >= 1.5}
                for tag in ("b1", "b2"):
                    s = v[tag]
                    row[tag + "_status"] = s.get("status", "")
                    row[tag + "_R"] = (round(s["R"], 4)
                                       if s.get("status") == "ENTER" else "")
                    row[tag + "_exit"] = (s.get("exit", "")
                                          if s.get("status") == "ENTER" else "")
                inv_rows.append(row)

    # ---- sensitivity aggregates (grid) ----
    if args.sensitivity and args.theory in ("both", "grid"):
        for (dm, sk) in combos:
            sub = [r for r in grid_rows
                   if r["depth_mult"] == dm and r["skip_thresh"] == sk]
            ent = [r for r in sub if r["outcome_class"] == "ENTER_DEPTH"]
            t1 = [r["theory1_R_sl"] for r in ent if r["theory1_R_sl"] != ""]
            lv = [r["live_R_sl"] for r in sub if r["live_R_sl"] != ""]
            s_t = summarize(t1)
            s_l = summarize(lv)
            sens_rows.append({
                "depth": dm, "skip": sk, "events": len(sub),
                "n_enter": len(ent),
                "kill_rate": (round(sum(1 for r in ent
                                        if r["theory1_exit"] == "ADX_KILL")
                                    / len(ent), 4)) if ent else None,
                "vwap_rate": (round(sum(1 for r in ent
                                        if r["theory1_exit"] == "VWAP_PROXY")
                                    / len(ent), 4)) if ent else None,
                "t1_mean_R": (round(s_t["mean"], 4)
                              if s_t.get("mean") is not None else None),
                "live_mean_R": (round(s_l["mean"], 4)
                                if s_l.get("mean") is not None else None)})

    # ---- write CSVs ----
    def write_csv(name, cols, rows):
        with open(os.path.join(out_dir, name), "w", newline="",
                  encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    if args.theory in ("both", "grid"):
        write_csv("grid_theory1_events.csv", GRID_COLS,
                  [r for r in grid_rows
                   if r["depth_mult"] == args.depth
                   and r["skip_thresh"] == args.skip_adx] if args.sensitivity
                  else grid_rows)
        if args.sensitivity:
            with open(os.path.join(out_dir, "grid_theory1_sensitivity.csv"),
                      "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(sens_rows[0].keys()))
                w.writeheader()
                w.writerows(sens_rows)
    if args.theory in ("both", "inv"):
        write_csv("inv_delay_events.csv", INV_COLS, inv_rows)

    # ---- summary.md ----
    L = []
    A = L.append
    A("# Delay-Entry Event Study — Summary")
    A(f"Generated: {datetime.now():%Y-%m-%d %H:%M} | "
      f"window {args.start} → {args.end} | symbols: {', '.join(symbols)}")
    A(f"Params: depth={args.depth} skip={args.skip_adx} "
      f"hold_grid={HOLD_H_GRID}h hold_inv={HOLD_H_INV}h "
      f"risk_unit=H4_ATR×{ATR_MULT_SL}")
    A("")
    A("## Data coverage (H4)")
    for sym in symbols:
        c = coverage.get(sym, ("n/a", "", 0))
        A(f"- {sym}: {c[0]} → {c[1]} ({c[2]} H4 bars)")
    A("")
    if args.theory in ("both", "grid"):
        base = [r for r in grid_rows
                if r["depth_mult"] == args.depth
                and r["skip_thresh"] == args.skip_adx] if args.sensitivity \
            else grid_rows
        A(f"## A) GRID Theory 1 (depth={args.depth} skip={args.skip_adx})")
        A(f"Events: {len(base)}")
        for oc in ("SKIP_ADX", "SKIP_NO_DEPTH", "ENTER_DEPTH"):
            n = sum(1 for r in base if r["outcome_class"] == oc)
            A(f"- {oc}: {n}")
        ent = [r for r in base if r["outcome_class"] == "ENTER_DEPTH"]
        for ex in ("ADX_KILL", "VWAP_PROXY", "MAX_HOLD"):
            n = sum(1 for r in ent if r["theory1_exit"] == ex)
            A(f"- ENTER exit {ex}: {n}")
        t1 = [r["theory1_R_sl"] for r in ent if r["theory1_R_sl"] != ""]
        lv = [r["live_R_sl"] for r in base if r["live_R_sl"] != ""]
        s_t, s_l = summarize(t1), summarize(lv)
        A("")
        A("| metric | Live (BASE[+addon]) | Theory1 (depth-only) |")
        A("|---|---|---|")
        for k in ("n", "mean", "median", "p_le_neg1", "p_gt_0"):
            A(f"| {k} | {s_l.get(k, 'n/a')} | {s_t.get(k, 'n/a')} |")
        A(f"| addon_fired (live) | "
          f"{sum(1 for r in base if r['addon_fired'])} / {len(base)} | — |")
        A("")
        if sens_rows:
            A("### Sensitivity (depth × skip)")
            A("| depth | skip | events | n_enter | kill_rate | vwap_rate | "
              "t1_mean_R | live_mean_R |")
            for s in sens_rows:
                A(f"| {s['depth']} | {s['skip']} | {s['events']} | "
                  f"{s['n_enter']} | {s['kill_rate']} | {s['vwap_rate']} | "
                  f"{s['t1_mean_R']} | {s['live_mean_R']} |")
            A("")
    if args.theory in ("both", "inv"):
        A("## B) INV ADX>60 delayed entry")
        A(f"Events: {len(inv_rows)}")
        for tag, name in (("b0", "B0 signal"), ("b1", "B1 +1h ADX>=55"),
                          ("b2", "B2 +1h + M15 align")):
            if tag == "b0":
                vals = [r["b0_R"] for r in inv_rows]
            else:
                vals = [r[tag + "_R"] for r in inv_rows
                        if r[tag + "_R"] != ""]
            s = summarize(vals)
            sk = sum(1 for r in inv_rows
                     if str(r.get(tag + "_status", "")).startswith("SKIP")) \
                if tag != "b0" else 0
            exits = {}
            for r in inv_rows:
                e = r.get(tag + "_exit", "") if tag != "b0" else r["b0_exit"]
                if e:
                    exits[e] = exits.get(e, 0) + 1
            A(f"- {name}: n={s.get('n', 0)} skipped={sk} "
              f"E[R]={s.get('mean', 'n/a')} exits={exits}")
        big = [r for r in inv_rows if r["b0_big"]]
        for tag in ("b1", "b2"):
            missed = sum(1 for r in big if r[tag + "_R"] == "")
            A(f"- {tag} miss rate on B0 big winners (MFE>=1.5R, n={len(big)}): "
              f"{missed}/{len(big)}")
        A("")
    A("## Limitations (see README)")
    A("- Closed-bar only; no spread/commission; entries at bar closes.")
    A("- Theory1 VWAP target is a PROXY (return to signal_price, buffer 0).")
    A("- PROTECTOR/trailing omitted in Inv sim (REAPER/HARVESTER/STRUCT ported).")
    A("- Escape-hatch band uses exact VWAP (10pt offset immaterial).")
    with open(os.path.join(out_dir, "summary.md"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")

    # ---- console ----
    print(f"events grid={len(grid_rows)} inv={len(inv_rows)} -> {out_dir}")
    _txt = open(os.path.join(out_dir, "summary.md"),
                encoding="utf-8").read()
    try:
        print(_txt)
    except UnicodeEncodeError:
        print(_txt.encode("ascii", errors="replace").decode("ascii"))


if __name__ == "__main__":
    main()
