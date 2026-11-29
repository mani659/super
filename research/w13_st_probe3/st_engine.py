"""
st_engine.py (research/w13_st_probe3) -- READ-ONLY signal replay engine.

signal-code copied VERBATIM from core/supertrend_bot.py (hash
b0519e1d21f18498631aa9d2dc08a757e0487f5e5a678cefa1238b5229226b0d, identical to the
2026-10-11 deployed snapshot).  No SuperTrendBot is instantiated, so the production
logger / logs/supertrend_<SYMBOL>.log is NEVER opened by this module.

calculate_supertrends is provided twice:
  * calculate_supertrends_verbatim  -> the exact pandas loop from the source (audit / equivalence)
  * calculate_supertrends           -> a numpy re-implementation (validated == verbatim) used for speed
Everything else (perform_clustering / check_volume_condition / generate_signal /
_compute_efficiency_ratio) is copied verbatim and only reads df/config.
"""
import numpy as np
import pandas as pd
import talib
from sklearn.cluster import KMeans
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Tuple


@dataclass
class Config:
    # only the fields the signal engine reads (defaults = live effective values)
    symbol: str = "EURUSDm"
    timeframe: int = 30
    atr_period: int = 10
    min_factor: float = 1.0
    max_factor: float = 5.0
    factor_step: float = 0.5
    perf_alpha: float = 10.0
    cluster_choice: str = "Best"
    volume_ma_period: int = 20
    volume_multiplier: float = 1.2


class Engine:
    def __init__(self, cfg: Config):
        self.config = cfg

    # ---------------- verbatim copy (pandas) ----------------
    def calculate_supertrends_verbatim(self, df: pd.DataFrame) -> dict:
        factors = np.arange(
            self.config.min_factor,
            self.config.max_factor + self.config.factor_step,
            self.config.factor_step
        )
        supertrends = {}
        for factor in factors:
            st = pd.DataFrame(index=df.index)
            st["upper"]        = df["hl2"] + (df["atr"] * factor)
            st["lower"]        = df["hl2"] - (df["atr"] * factor)
            st["trend"]        = 0
            st["output"]       = 0.0
            st["perf"]         = 0.0
            st["vol_adj_perf"] = 0.0
            for i in range(1, len(df)):
                prev_trend = st["trend"].iloc[i - 1]
                if df["close"].iloc[i] > st["upper"].iloc[i - 1]:
                    st.at[st.index[i], "trend"] = 1
                elif df["close"].iloc[i] < st["lower"].iloc[i - 1]:
                    st.at[st.index[i], "trend"] = 0
                else:
                    st.at[st.index[i], "trend"] = prev_trend
                cur_trend = st["trend"].iloc[i]
                if cur_trend == 1:
                    new_lower = st["lower"].iloc[i]
                    if prev_trend == 1:
                        new_lower = max(new_lower, st["lower"].iloc[i - 1])
                    st.at[st.index[i], "lower"]  = new_lower
                    st.at[st.index[i], "output"] = new_lower
                else:
                    new_upper = st["upper"].iloc[i]
                    if prev_trend == 0:
                        new_upper = min(new_upper, st["upper"].iloc[i - 1])
                    st.at[st.index[i], "upper"]  = new_upper
                    st.at[st.index[i], "output"] = new_upper
                price_change = df["close"].iloc[i] - df["close"].iloc[i - 1]
                direction    = np.sign(df["close"].iloc[i - 1] - st["output"].iloc[i - 1])
                raw_perf = price_change * direction
                alpha    = 2 / (self.config.perf_alpha + 1)
                st.at[st.index[i], "perf"] = (
                    alpha * raw_perf + (1 - alpha) * st["perf"].iloc[i - 1]
                )
                vol_adj = raw_perf / (1 + df["norm_volatility"].iloc[i])
                st.at[st.index[i], "vol_adj_perf"] = (
                    alpha * vol_adj + (1 - alpha) * st["vol_adj_perf"].iloc[i - 1]
                )
            supertrends[round(float(factor), 2)] = st
        return supertrends

    # ---------------- numpy re-implementation (== verbatim) ----------------
    def _calc_st_np(self, hl2, atr, close, norm_vol, factor):
        n = len(close)
        trend = np.zeros(n, dtype=np.int64)
        upper = hl2 + atr * factor
        lower = hl2 - atr * factor
        output = np.zeros(n)
        perf = np.zeros(n)
        vap = np.zeros(n)
        alpha = 2.0 / (self.config.perf_alpha + 1.0)
        for i in range(1, n):
            pt = trend[i - 1]
            if close[i] > upper[i - 1]:
                trend[i] = 1
            elif close[i] < lower[i - 1]:
                trend[i] = 0
            else:
                trend[i] = pt
            cur = trend[i]
            if cur == 1:
                nl = lower[i]
                if pt == 1:
                    nl = max(nl, lower[i - 1])
                lower[i] = nl; output[i] = nl
            else:
                nu = upper[i]
                if pt == 0:
                    nu = min(nu, upper[i - 1])
                upper[i] = nu; output[i] = nu
            pc = close[i] - close[i - 1]
            direction = np.sign(close[i - 1] - output[i - 1])
            raw = pc * direction
            perf[i] = alpha * raw + (1 - alpha) * perf[i - 1]
            va = raw / (1 + norm_vol[i])
            vap[i] = alpha * va + (1 - alpha) * vap[i - 1]
        return dict(trend=trend, output=output, perf=perf, vol_adj_perf=vap)

    def calculate_supertrends(self, df: pd.DataFrame) -> dict:
        hl2 = df["hl2"].to_numpy(float)
        atr = df["atr"].to_numpy(float)
        close = df["close"].to_numpy(float)
        nv = df["norm_volatility"].to_numpy(float)
        supertrends = {}
        factors = np.arange(self.config.min_factor,
                            self.config.max_factor + self.config.factor_step,
                            self.config.factor_step)
        for factor in factors:
            d = self._calc_st_np(hl2, atr, close, nv, factor)
            supertrends[round(float(factor), 2)] = d
        return supertrends

    # ---------------- verbatim copy ----------------
    def perform_clustering(self, supertrends: dict) -> Tuple[float, float]:
        performances, factors = [], []
        for factor, st in supertrends.items():
            vap = st["vol_adj_perf"]
            vap = np.asarray(vap)[-100:]
            performances.append(vap.mean())
            factors.append(factor)
        perf_arr = np.array(performances).reshape(-1, 1)
        if len(set(performances)) < 3:
            best_idx = int(np.argmax(performances))
            return factors[best_idx], float(perf_arr.max())
        kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
        kmeans.fit(perf_arr)
        sorted_idx   = np.argsort(kmeans.cluster_centers_.flatten())
        cluster_map  = {"Worst": 0, "Average": 1, "Best": 2}
        target_label = sorted_idx[cluster_map[self.config.cluster_choice]]
        cluster_factors = [
            factors[i] for i, lbl in enumerate(kmeans.labels_)
            if lbl == target_label
        ]
        if not cluster_factors:
            best_idx = int(np.argmax(performances))
            return factors[best_idx], float(perf_arr.max())
        return float(np.mean(cluster_factors)), float(
            kmeans.cluster_centers_.flatten()[target_label]
        )

    def check_volume_condition(self, df: pd.DataFrame) -> bool:
        return (
            float(df["tick_volume"].iloc[-1]) >
            float(df["volume_ma"].iloc[-1]) * self.config.volume_multiplier
        )

    def generate_signal(self, df, supertrends, optimal_factor):
        """returns (signal, stage, info) -- verbatim logic, plus stage label."""
        if df is None or len(df) < 200:
            return None, "short_df", {}
        current_st = supertrends[min(supertrends.keys(), key=lambda x: abs(x - optimal_factor))]
        cur_trend  = int(current_st["trend"][-1])
        prev_trend = int(current_st["trend"][-2])
        if not self.check_volume_condition(df):
            return None, "volume", {"cur": cur_trend, "prev": prev_trend}
        if cur_trend > prev_trend:
            return 1, "flip", {"cur": cur_trend, "prev": prev_trend}
        if cur_trend < prev_trend:
            return -1, "flip", {"cur": cur_trend, "prev": prev_trend}
        N = 3
        if len(df) > N + 1:
            last_close = float(df["close"].iloc[-1])
            expected_trend = 1 if cur_trend == 1 else 0
            agreeing_count = sum(
                1 for st in supertrends.values()
                if int(st["trend"][-1]) == expected_trend
            )
            min_agree = max(3, len(supertrends) // 3)
            if agreeing_count >= min_agree:
                if cur_trend == 1:
                    recent_high = float(df["high"].iloc[-(N+1):-1].max())
                    if last_close > recent_high:
                        return 1, "continuation", {"cur": cur_trend, "prev": prev_trend,
                                                   "agree": agreeing_count, "tot": len(supertrends)}
                elif cur_trend == -1:
                    recent_low = float(df["low"].iloc[-(N+1):-1].min())
                    if last_close < recent_low:
                        return -1, "continuation", {"cur": cur_trend, "prev": prev_trend,
                                                    "agree": agreeing_count, "tot": len(supertrends)}
            return None, "continuation", {"cur": cur_trend, "prev": prev_trend,
                                          "agree": agreeing_count, "tot": len(supertrends)}
        return None, "none", {"cur": cur_trend, "prev": prev_trend}

    def _compute_efficiency_ratio(self, df: pd.DataFrame, bars: int) -> float:
        bars = max(2, min(bars, 8))
        if len(df) < bars + 1:
            return 0.5
        closes     = df["close"].iloc[-(bars + 1):].values
        net_move   = abs(closes[-1] - closes[0])
        total_path = float(np.sum(np.abs(np.diff(closes))))
        if total_path == 0:
            return 0.0
        return round(float(np.clip(net_move / total_path, 0.0, 1.0)), 4)


# ---------------- df builder (mirrors get_data indicator block) ----------------
def build_df(bars, last_override, cfg):
    """bars: structured array (time,open,high,low,close,tick_volume). last_override:
    dict with open/high/low/close/tick_volume replacing the LAST bar (the forming bar)."""
    df = pd.DataFrame(bars)
    df["time"] = pd.to_datetime(df["time"], unit="s")
    df.set_index("time", inplace=True)
    if last_override is not None:
        i = df.index[-1]
        for k in ("open", "high", "low", "close", "tick_volume"):
            df.at[i, k] = last_override[k]
    df["hl2"]          = (df["high"] + df["low"]) / 2
    df["atr"]          = talib.ATR(df["high"], df["low"], df["close"],
                                   timeperiod=cfg.atr_period)
    df["volume_ma"]    = df["tick_volume"].rolling(window=cfg.volume_ma_period).mean()
    df["volatility"]   = df["close"].rolling(window=cfg.atr_period).std()
    df["norm_volatility"] = (
        df["volatility"] / df["volatility"].rolling(window=50).mean()
    )
    return df.dropna()
