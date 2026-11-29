"""
optimizer.py  (Member 3)

Recommends portfolio weights from historical daily returns.
Mean-variance utility:   maximise  w.mu - 0.5 * lambda * w'Sigma w
  lambda is set by the user's risk preference (low = very risk averse).
Constraints: long-only, weights sum to 1, per-asset cap (diversification).
Expected returns are shrunk toward the cross-asset mean to reduce estimation noise.
"""
from typing import Dict

import numpy as np
import pandas as pd
from scipy.optimize import minimize

TRADING_DAYS = 252
RISK_AVERSION = {"low": 8.0, "medium": 3.0, "high": 1.0}


def recommend(returns: pd.DataFrame, risk: str = "medium", max_weight: float = 0.4) -> Dict:
    """returns: DataFrame of daily simple returns (no NaN). Returns weights + in-sample stats."""
    cols = list(returns.columns)
    n = len(cols)
    if n == 0:
        raise ValueError("No assets to optimise.")
    if n == 1:
        return {"weights": {cols[0]: 1.0}, "expected_return": float(returns.iloc[:, 0].mean() * TRADING_DAYS),
                "expected_vol": float(returns.iloc[:, 0].std() * np.sqrt(TRADING_DAYS)),
                "method": "single_asset", "converged": True}

    mu_raw = returns.mean().values * TRADING_DAYS
    mu = 0.5 * mu_raw + 0.5 * mu_raw.mean()  # shrinkage
    cov = returns.cov().values * TRADING_DAYS + 1e-8 * np.eye(n)
    lam = RISK_AVERSION.get(str(risk).lower(), 3.0)
    cap = min(1.0, max(float(max_weight), 1.0 / n + 1e-3))  # cap must allow sum(w)=1

    def objective(w):
        return -(w @ mu - 0.5 * lam * w @ cov @ w)

    w0 = np.full(n, 1.0 / n)
    res = minimize(objective, w0, method="SLSQP", bounds=[(0.0, cap)] * n,
                   constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1.0}],
                   options={"maxiter": 300, "ftol": 1e-10})
    converged = bool(res.success)
    w = res.x if converged else w0
    w = np.clip(w, 0.0, cap)
    w[w < 0.005] = 0.0          # drop dust positions
    w = w / w.sum()

    return {
        "weights": {c: float(x) for c, x in zip(cols, w)},
        "expected_return": float(w @ mu_raw),
        "expected_vol": float(np.sqrt(w @ cov @ w)),
        "method": f"mean_variance(lambda={lam}, cap={cap:.2f})",
        "converged": converged,
    }
