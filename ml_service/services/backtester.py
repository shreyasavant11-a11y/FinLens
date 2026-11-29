"""
backtester.py  (Member 3)

Compares Original vs Recommended vs Equal-weight vs Benchmark over ONE common window,
using buy-and-hold from the start date (no rebalancing), with identical metrics.
"""
import math
import os
from typing import Dict, Optional

import numpy as np
import pandas as pd

TRADING_DAYS = 252
RISK_FREE = float(os.getenv("RISKLENS_RF", 0.065))  # India ~6.5% annual


def _f(x) -> Optional[float]:
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if (math.isnan(x) or math.isinf(x)) else x


def growth_curve(prices: pd.DataFrame, weights: Dict[str, float]) -> pd.Series:
    """Buy-and-hold growth of 1 unit, given starting weights."""
    w = pd.Series(weights).reindex(prices.columns).fillna(0.0)
    norm = prices / prices.iloc[0]
    return (norm * w).sum(axis=1)


def perf_metrics(growth: pd.Series) -> Dict:
    g = growth.dropna()
    if len(g) < 2:
        return {}
    rets = g.pct_change().dropna()
    years = max((g.index[-1] - g.index[0]).days / 365.25, 1e-9)
    total = g.iloc[-1] / g.iloc[0] - 1
    cagr = (1 + total) ** (1 / years) - 1 if total > -1 else -1.0
    vol = rets.std() * math.sqrt(TRADING_DAYS)
    dd = g / g.cummax() - 1
    mdd = dd.min()
    long_enough = years >= 0.5
    sharpe = (cagr - RISK_FREE) / vol if (vol and vol > 0 and long_enough) else None
    calmar = cagr / abs(mdd) if (mdd and mdd < 0 and long_enough) else None
    return {
        "total_return": _f(total),
        "cagr": _f(cagr) if long_enough else None,
        "volatility": _f(vol),
        "max_drawdown": _f(mdd),
        "sharpe": _f(sharpe),
        "calmar": _f(calmar),
        "worst_day": _f(rets.min()),
        "years": _f(years),
    }


def downsample(df: pd.DataFrame, max_points: int = 400) -> pd.DataFrame:
    if len(df) <= max_points:
        return df
    step = math.ceil(len(df) / max_points)
    out = df.iloc[::step]
    if out.index[-1] != df.index[-1]:
        out = pd.concat([out, df.iloc[[-1]]])
    return out


def compare_strategies(
    assets: pd.DataFrame,
    bench: Optional[pd.Series],
    original_w: Dict[str, float],
    reco_w: Dict[str, float],
    start: pd.Timestamp,
    end: pd.Timestamp,
    base_amount: float,
) -> Dict:
    window = assets.loc[start:end].dropna()
    if len(window) < 20:
        raise ValueError("Evaluation window has fewer than 20 common trading days.")
    cols = list(window.columns)
    equal_w = {c: 1.0 / len(cols) for c in cols}

    curves = {
        "original": growth_curve(window, original_w),
        "recommended": growth_curve(window, reco_w),
        "equal_weight": growth_curve(window, equal_w),
    }
    if bench is not None:
        b = bench.reindex(window.index).ffill().dropna()
        if len(b) >= 20:
            curves["benchmark"] = (b / b.iloc[0]).reindex(window.index).ffill()

    frame = pd.DataFrame(curves)
    metrics = {name: perf_metrics(frame[name]) for name in frame.columns}

    scaled = downsample(frame * base_amount)
    points = [{"date": d.strftime("%Y-%m-%d"), **{k: _f(v) for k, v in row.items()}}
              for d, row in scaled.iterrows()]

    ranked = sorted(((n, m.get("sharpe")) for n, m in metrics.items() if m.get("sharpe") is not None),
                    key=lambda t: t[1], reverse=True)
    return {
        "period": {"start": window.index[0].strftime("%Y-%m-%d"),
                   "end": window.index[-1].strftime("%Y-%m-%d"),
                   "trading_days": int(len(window))},
        "metrics": metrics,
        "curves": points,
        "best_risk_adjusted": ranked[0][0] if ranked else None,
        "final_values": {k: _f(frame[k].iloc[-1] * base_amount) for k in frame.columns},
    }
