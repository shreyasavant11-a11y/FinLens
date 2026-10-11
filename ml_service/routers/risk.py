from fastapi import APIRouter, HTTPException
from services.market_data import available_symbols, get_price_history

from schemas import RiskContributor, RiskRequest, RiskResponse
from services.risk_classifier import build_explanation, classify_portfolio
from services.risk_engine import compute_portfolio_metrics

router = APIRouter(prefix="/risk", tags=["Risk"])


@router.post("/analyze", response_model=RiskResponse)
def analyze_risk(req: RiskRequest):
    # Merge duplicate symbols (the same stock listed twice)
    quantities = {}
    for h in req.holdings:
        quantities[h.symbol] = quantities.get(h.symbol, 0.0) + h.quantity

    try:
        prices = get_price_history(
            list(quantities), period=req.period, benchmark=req.benchmark
        )
        metrics = compute_portfolio_metrics(prices, quantities)
        result = classify_portfolio(quantities)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

    explanation = build_explanation(
        result["risk_level"], result["probabilities"], metrics
    )

    return RiskResponse(
        risk_level=result["risk_level"],
        portfolio_value=metrics["portfolio_value"],
        annualized_volatility=metrics["annualized_volatility"],
        max_drawdown=metrics["max_drawdown"],
        sharpe_ratio=metrics["sharpe_ratio"],
        risk_contributors=[RiskContributor(**c) for c in metrics["risk_contributors"]],
        explanation=explanation,
    )

@router.get("/symbols")
def supported_symbols():
    stocks = [s for s in available_symbols() if not s.startswith("^")]
    return {"symbols": stocks, "benchmark": "^NSEI", "periods": ["1mo", "3mo", "6mo", "1y", "2y", "3y", "5y", "max"]}