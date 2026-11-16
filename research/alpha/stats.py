"""Statistics for strategy research, with multiple-testing control.

Everything here exists to answer one question honestly: given how many things
were tried, is this Sharpe ratio distinguishable from the best of N coin flips?

  sharpe / stderr / block bootstrap CI   -> the naive read
  deflated_sharpe (Bailey & Lopez de Prado) -> corrects for N trials, skew, kurtosis
  pbo_cscv (combinatorially symmetric CV)  -> probability the IS-best config is
                                              below-median out of sample
"""
import itertools
import math
from statistics import NormalDist

import numpy as np
import pandas as pd

N01 = NormalDist()


def sharpe(rets, periods=252):
    r = np.asarray(rets, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 3 or r.std(ddof=1) == 0:
        return 0.0
    return float(r.mean() / r.std(ddof=1) * math.sqrt(periods))


def stderr_sr(sr, n):
    """Lo (2002) standard error of a Sharpe ratio."""
    if n < 3:
        return float("nan")
    return math.sqrt((1 + 0.5 * sr ** 2) / n)


def block_bootstrap_ci(rets, block=21, draws=4000, periods=252, seed=7):
    r = np.asarray(rets, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < block * 3:
        return (float("nan"), float("nan"))
    nb = n // block
    blocks = r[: nb * block].reshape(nb, block)
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for i in range(draws):
        pick = rng.integers(0, nb, nb)
        s = blocks[pick].ravel()
        out[i] = s.mean() / s.std(ddof=1) * math.sqrt(periods)
    return tuple(np.percentile(out, [2.5, 97.5]))


def block_bootstrap_mean_ci(rets, block=21, draws=4000, periods=252, seed=7):
    """95% CI for the ANNUALISED MEAN return, resampling contiguous blocks.

    `block_bootstrap_ci` above answers a Sharpe question; an alpha test asks a mean
    question ("is the difference positive?"), so it needs the mean's interval. Block
    resampling keeps autocorrelation within the block, which naive iid resampling would
    destroy.
    """
    r = np.asarray(rets, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < block * 3:
        return (float("nan"), float("nan"))
    nb = n // block
    blocks = r[: nb * block].reshape(nb, block)
    rng = np.random.default_rng(seed)
    out = np.empty(draws)
    for i in range(draws):
        pick = rng.integers(0, nb, nb)
        out[i] = blocks[pick].ravel().mean() * periods
    return tuple(np.percentile(out, [2.5, 97.5]))


EULER = 0.5772156649015329


def deflated_sharpe(sr, n_obs, n_trials, skew=0.0, kurt=3.0, periods=252):
    """P(true SR > 0) after correcting for n_trials independent attempts.

    Bailey & Lopez de Prado (2014). `sr` is annualised, n_obs is the number of
    return observations.

    Dimension matters: the estimator's standard error lives on the per-period
    scale (1/sqrt(n)), not on the annualised scale. The expected maximum of
    `n_trials` draws is placed on that same per-period scale, which is why an
    annualised SR of 0.65 with n=8,000 survives 12 trials but would not survive
    a handful of observations.
    """
    if n_obs < 3 or n_trials < 1:
        return float("nan")
    n = n_obs - 1
    # expected max of n_trials standard normals (Euler-Mascheroni form)
    z1 = N01.inv_cdf(1 - 1.0 / max(n_trials, 2))
    z2 = N01.inv_cdf(1 - 1.0 / (max(n_trials, 2) * math.e))
    sr0 = ((1 - EULER) * z1 + EULER * z2) / math.sqrt(n)
    sr_p = sr / math.sqrt(periods)
    var = (1 - skew * sr_p + (kurt - 1) / 4 * sr_p ** 2) / n
    if var <= 0:
        return float("nan")
    return float(N01.cdf((sr_p - sr0) / math.sqrt(var)))


def pbo_cscv(matrix, n_blocks=14, periods=252):
    """Probability of backtest overfitting (Bailey et al., CSCV).

    matrix: T x N array of per-configuration returns (net of costs).
    Returns (pbo, logit_mean). 0.5 = no information, >0.5 = the IS winner is
    usually a loser OOS.
    """
    m = np.asarray(matrix, dtype=float)
    m = m[np.isfinite(m).all(axis=1)]
    T, N = m.shape
    if N < 3 or T < n_blocks * 20:
        return float("nan"), float("nan")
    edges = np.linspace(0, T, n_blocks + 1).astype(int)
    blocks = [m[a:b] for a, b in zip(edges[:-1], edges[1:])]
    half = n_blocks // 2
    below = 0
    total = 0
    logits = []
    for combo in itertools.combinations(range(n_blocks), half):
        is_idx = set(combo)
        is_m = np.vstack([blocks[i] for i in sorted(is_idx)])
        oos_m = np.vstack([blocks[i] for i in range(n_blocks) if i not in is_idx])
        is_sr = is_m.mean(0) / is_m.std(0, ddof=1)
        oos_sr = oos_m.mean(0) / oos_m.std(0, ddof=1)
        best = int(np.nanargmax(is_sr))
        rank = (oos_sr < oos_sr[best]).sum() + 0.5 * (oos_sr == oos_sr[best]).sum()
        rel = float(rank) / N  # 1.0 = best OOS, 0.0 = worst
        total += 1
        if rel < 0.5:
            below += 1
        rel = min(max(rel, 1e-6), 1 - 1e-6)
        logits.append(math.log(rel / (1 - rel)))
    return below / total, float(np.mean(logits))


def max_dd(rets):
    eq = np.cumprod(1 + np.nan_to_num(np.asarray(rets, dtype=float)))
    peak = np.maximum.accumulate(eq)
    return float((eq / peak - 1).min())


def summarise(name, rets, periods=252, n_trials=None, skew=None, kurt=None):
    r = np.asarray(rets, dtype=float)
    r = r[np.isfinite(r)]
    sr = sharpe(r, periods)
    lo, hi = block_bootstrap_ci(r, block=max(5, periods // 12), periods=periods)
    s = pd.Series(r)
    sk = float(s.skew()) if skew is None else skew
    ku = float(s.kurt() + 3) if kurt is None else kurt
    dsr = deflated_sharpe(sr, len(r), n_trials or 1, sk, ku, periods)
    return dict(name=name, n=len(r), sr=sr, lo=lo, hi=hi,
                mean_bp=float(r.mean() * 1e4), vol_ann=float(r.std(ddof=1) * math.sqrt(periods)),
                mdd=max_dd(r), dsr=dsr, t=float(r.mean() / (r.std(ddof=1) / math.sqrt(len(r)))))
