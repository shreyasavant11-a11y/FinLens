import pandas as pd

from services.risk_engine import (
    annualized_volatility, max_drawdown, sharpe_ratio,
    risk_contributions, correlation_matrix, average_correlation,
)

PORTFOLIO_FEATURES = [
    "vol_1y", "max_dd_1y", "sharpe_1y", "avg_corr",
    "max_risk_contrib", "vol_3m", "ret_3m", "n_assets", "max_weight",
]
MARKET_FEATURES = ["mkt_vol_1y", "mkt_vol_3m", "mkt_ret_3m", "mkt_drawdown"]
FEATURE_COLUMNS = PORTFOLIO_FEATURES + MARKET_FEATURES


def build_features(returns: pd.DataFrame, weights: pd.Series) -> dict:
    """Features for one portfolio.

    returns: daily returns for the FULL universe of stocks over the lookback
             window (about 252 rows). The market features use all columns.
    weights: portfolio weights indexed by symbol, summing to 1
    Used both to build training rows and to score a user's portfolio.
    """
    port = returns[weights.index].dot(weights)
    rc = risk_contributions(returns, weights)
    avg_corr = average_correlation(correlation_matrix(returns, weights.index))
    last3m = port.iloc[-63:]

    # Market regime: equal-weight basket of the whole universe
    market = returns.mean(axis=1)
    mkt_last3m = market.iloc[-63:]
    mkt_growth = (1 + market).cumprod()

    return {
        "vol_1y": annualized_volatility(port),
        "max_dd_1y": max_drawdown(port),
        "sharpe_1y": sharpe_ratio(port),
        "avg_corr": 1.0 if avg_corr is None else avg_corr,
        "max_risk_contrib": float(rc.max()),
        "vol_3m": annualized_volatility(last3m),
        "ret_3m": float((1 + last3m).prod() - 1),
        "n_assets": int(len(weights)),
        "max_weight": float(weights.max()),
        "mkt_vol_1y": annualized_volatility(market),
        "mkt_vol_3m": annualized_volatility(mkt_last3m),
        "mkt_ret_3m": float((1 + mkt_last3m).prod() - 1),
        "mkt_drawdown": float(mkt_growth.iloc[-1] / mkt_growth.max() - 1),
    }