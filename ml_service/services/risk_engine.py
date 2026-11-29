from typing import Dict

import numpy as np
import pandas as pd

TRADING_DAYS = 252
RISK_FREE_RATE = 0.065   # assumption: annual risk-free rate used for Sharpe ratio


def _check_inputs(prices: pd.DataFrame, quantities: Dict[str, float]) -> None:
    if prices.empty:
        raise ValueError("Price table is empty")
    missing = [s for s in quantities if s not in prices.columns]
    if missing:
        raise ValueError(f"Prices missing for: {missing}")
    if len(prices) < 3:
        raise ValueError("Need at least 3 price rows to compute risk")


def portfolio_value(prices: pd.DataFrame, quantities: Dict[str, float]) -> float:
    """Current value = sum(quantity * latest price)."""
    latest = prices.iloc[-1]
    return float(sum(q * latest[s] for s, q in quantities.items()))


def portfolio_weights(prices: pd.DataFrame, quantities: Dict[str, float]) -> pd.Series:
    """Weight of each holding by current market value (sums to 1)."""
    latest = prices.iloc[-1]
    values = pd.Series({s: q * latest[s] for s, q in quantities.items()})
    return values / values.sum()


def asset_returns(prices: pd.DataFrame, symbols) -> pd.DataFrame:
    """Daily simple returns for the given symbols."""
    return prices[list(symbols)].pct_change().dropna()


def portfolio_returns(returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """Daily portfolio return = weighted sum of asset returns."""
    return returns[weights.index].dot(weights)


def annualized_volatility(daily: pd.Series) -> float:
    return float(daily.std(ddof=1) * np.sqrt(TRADING_DAYS))


def max_drawdown(daily: pd.Series) -> float:
    """Worst peak-to-trough fall of the portfolio, as a negative fraction."""
    growth = pd.concat([pd.Series([1.0]), (1 + daily.reset_index(drop=True)).cumprod()],
                       ignore_index=True)
    drawdown = growth / growth.cummax() - 1
    return float(drawdown.min())


def sharpe_ratio(daily: pd.Series, risk_free: float = RISK_FREE_RATE) -> float:
    vol = annualized_volatility(daily)
    if vol == 0:
        return 0.0
    ann_return = float(daily.mean() * TRADING_DAYS)
    return (ann_return - risk_free) / vol

def risk_contributions(returns: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """Each asset's share of total portfolio variance (sums to 1)."""
    cov = returns[weights.index].cov() * TRADING_DAYS
    w = weights.values
    port_var = float(w @ cov.values @ w)
    if port_var <= 0:
        return weights.copy()          # no variance: fall back to weights
    marginal = cov.values @ w
    return pd.Series(w * marginal / port_var, index=weights.index)


def correlation_matrix(returns: pd.DataFrame, symbols) -> pd.DataFrame:
    return returns[list(symbols)].corr().fillna(0.0)


def average_correlation(corr: pd.DataFrame):
    """Mean of the off-diagonal correlations. None if only one asset."""
    n = len(corr)
    if n < 2:
        return None
    off_diag_sum = corr.values.sum() - n          # remove the diagonal of 1s
    return float(off_diag_sum / (n * (n - 1)))


def compute_portfolio_metrics(prices: pd.DataFrame, quantities: Dict[str, float]) -> dict:
    """Core metrics. `prices` may include extra columns (e.g. the benchmark);
    only the symbols in `quantities` are used."""
    _check_inputs(prices, quantities)

    weights = portfolio_weights(prices, quantities)
    rets = asset_returns(prices, weights.index)
    port = portfolio_returns(rets, weights)

    contrib = risk_contributions(rets, weights).sort_values(ascending=False)
    corr = correlation_matrix(rets, weights.index)

    return {
        "portfolio_value": portfolio_value(prices, quantities),
        "weights": weights.to_dict(),
        "annualized_return": float(port.mean() * TRADING_DAYS),
        "annualized_volatility": annualized_volatility(port),
        "max_drawdown": max_drawdown(port),
        "sharpe_ratio": sharpe_ratio(port),
        "risk_contributors": [
            {"symbol": s, "contribution": float(c)} for s, c in contrib.items()
        ],
        "correlation": corr.round(4).to_dict(),
        "average_correlation": average_correlation(corr),
    }

   