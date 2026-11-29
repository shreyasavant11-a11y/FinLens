from functools import lru_cache
from pathlib import Path
from typing import Dict, List

import joblib
import pandas as pd

from services.features import build_features
from services.market_data import load_prices
from services.risk_engine import RISK_FREE_RATE, portfolio_weights

MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "risk_model.joblib"
LOOKBACK = 252


@lru_cache(maxsize=1)
def _load_bundle() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model file not found: {MODEL_PATH}. Run training/train_final.py first."
        )
    return joblib.load(MODEL_PATH)


def _universe_prices() -> pd.DataFrame:
    """All stock columns (benchmark indices like ^NSEI are excluded)."""
    prices = load_prices()
    return prices[[c for c in prices.columns if not c.startswith("^")]]


def classify_portfolio(quantities: Dict[str, float]) -> dict:
    """Score a portfolio with the trained model using the trailing year of data."""
    bundle = _load_bundle()
    universe = _universe_prices()

    unknown = [s for s in quantities if s not in universe.columns]
    if unknown:
        raise ValueError(f"Model has no data for: {unknown}")

    window = universe.iloc[-(LOOKBACK + 1):]
    if len(window) < LOOKBACK + 1:
        raise ValueError("Not enough price history to score the portfolio")

    rets = window.pct_change().dropna()
    weights = portfolio_weights(window, quantities)
    feats = build_features(rets, weights)

    X = pd.DataFrame([feats])[bundle["feature_columns"]]
    proba = bundle["model"].predict_proba(X)[0]
    probs = {c: float(p) for c, p in zip(bundle["classes"], proba)}
    level = max(probs, key=probs.get)

    return {"risk_level": level, "probabilities": probs, "features": feats}


def build_explanation(level: str, probs: Dict[str, float], metrics: dict) -> List[str]:
    """Readable reasons, written from the actual computed numbers.

    metrics: output of compute_portfolio_metrics (period-based).
    """
    lines = [
        f"The trained model rates this portfolio {level} risk "
        f"(Low {probs['Low']:.0%}, Medium {probs['Medium']:.0%}, High {probs['High']:.0%}). "
        "It judges risk from the last year of prices, relative to 2008-2026 market history."
    ]

    lines.append(
        f"Over the selected period, annualized volatility is "
        f"{metrics['annualized_volatility']:.1%} and the worst peak-to-trough fall "
        f"was {abs(metrics['max_drawdown']):.1%}."
    )

    contributors = metrics["risk_contributors"]
    if contributors:
        top = contributors[0]
        weight = metrics["weights"][top["symbol"]]
        text = (f"{top['symbol']} contributes {top['contribution']:.0%} of portfolio "
                f"risk while making up {weight:.0%} of its value.")
        if top["contribution"] - weight > 0.10:
            text += " It carries more risk than its share of capital."
        lines.append(text)

    avg_corr = metrics["average_correlation"]
    if avg_corr is None:
        lines.append("The portfolio holds a single stock, so there is no diversification.")
    else:
        lines.append(
            f"Holdings have an average correlation of {avg_corr:.2f}; "
            "higher values mean the stocks tend to move together."
        )

    lines.append(
        f"Sharpe ratio is {metrics['sharpe_ratio']:.2f} "
        f"(assuming a {RISK_FREE_RATE:.1%} risk-free rate)."
    )
    lines.append(
        "The risk level comes from a model trained on historical data. "
        "It is not a forecast or financial advice."
    )
    return lines