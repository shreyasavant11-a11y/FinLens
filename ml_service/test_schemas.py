from pydantic import ValidationError
from schemas import RiskRequest, RiskResponse

# 1. Valid request (matches the team's agreed format)
req = RiskRequest(**{
    "holdings": [
        {"symbol": "reliance.ns", "quantity": 10},
        {"symbol": "TCS.NS", "quantity": 5},
    ],
    "investment_amount": 100000,
    "risk_preference": "Moderate",
    "period": "1y",
    "benchmark": "^NSEI",
})
print("REQUEST OK:", req.model_dump())

# 2. Valid response
resp = RiskResponse(
    risk_level="Medium",
    portfolio_value=100000,
    annualized_volatility=0.20,
    max_drawdown=-0.15,
    sharpe_ratio=0.85,
    risk_contributors=[{"symbol": "RELIANCE.NS", "contribution": 0.6}],
    explanation=["Portfolio volatility is moderate."],
)
print("RESPONSE OK:")
print(resp.model_dump_json(indent=2))

# 3. Bad inputs must be rejected
for label, bad in [
    ("negative quantity", lambda: RiskRequest(holdings=[{"symbol": "TCS.NS", "quantity": -5}])),
    ("empty holdings", lambda: RiskRequest(holdings=[])),
    ("bad risk_level", lambda: RiskResponse(
        risk_level="Extreme", portfolio_value=1, annualized_volatility=0.1,
        max_drawdown=-0.1, sharpe_ratio=1)),
]:
    try:
        bad()
        print(f"FAIL: {label} was accepted")
    except ValidationError:
        print(f"OK: {label} rejected")