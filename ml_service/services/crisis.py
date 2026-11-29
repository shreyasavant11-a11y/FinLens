from typing import Dict, List

import pandas as pd

from services.market_data import load_prices
from services.risk_classifier import _load_bundle
from services.risk_engine import annualized_volatility, max_drawdown, portfolio_weights

CRISES = {
    "2008 financial crisis": ("2008-01-01", "2009-03-31"),
    "COVID-19 crash": ("2020-01-01", "2020-06-30"),
}
WINDOW = 63   # trading days, same horizon the model's labels use
STEP = 5      # check a new 63-day window every 5 days
LEVEL_ORDER = {"Low": 0, "Medium": 1, "High": 2}


def _level(score: float, cuts) -> str:
    if score <= cuts[0]:
        return "Low"
    if score <= cuts[1]:
        return "Medium"
    return "High"


def crisis_replay(quantities: Dict[str, float]) -> List[dict]:
    cuts = _load_bundle()["score_cuts"]

    prices = load_prices()
    stocks = prices[[c for c in prices.columns if not c.startswith("^")]]
    unknown = [s for s in quantities if s not in stocks.columns]
    if unknown:
        raise ValueError(f"No price data available for: {unknown}")

    weights = portfolio_weights(stocks, quantities)        # today's weights
    port = stocks.pct_change().dropna()[weights.index].dot(weights)

    results = []
    for name, (start, end) in CRISES.items():
        seg = port[start:end]
        if len(seg) < WINDOW:
            continue

        worst_score, worst_end = 0.0, None
        for i in range(0, len(seg) - WINDOW + 1, STEP):
            win = seg.iloc[i:i + WINDOW]
            score = annualized_volatility(win) + abs(max_drawdown(win))
            if score > worst_score:
                worst_score, worst_end = score, win.index[-1]

        results.append({
            "name": name,
            "start": str(seg.index.min().date()),
            "end": str(seg.index.max().date()),
            "total_return": float((1 + seg).prod() - 1),
            "max_drawdown": max_drawdown(seg),
            "annualized_volatility": annualized_volatility(seg),
            "worst_3m_score": float(worst_score),
            "worst_3m_ends": str(worst_end.date()),
            "risk_level": _level(worst_score, cuts),
        })
    return results


def worst_level(scenarios: List[dict]) -> str:
    """Highest risk level across the crisis scenarios."""
    return max((s["risk_level"] for s in scenarios), key=LEVEL_ORDER.get)