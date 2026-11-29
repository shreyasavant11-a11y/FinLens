from typing import List

from fastapi import APIRouter, HTTPException

from schemas import CrisisScenario, RiskContributor, RiskRequest, RiskResponse
from services.crisis import crisis_replay, worst_level
from services.market_data import available_symbols, get_price_history
from services.risk_classifier import build_explanation, classify_portfolio
from services.risk_engine import compute_portfolio_metrics

router = APIRouter(prefix="/risk", tags=["Risk"])


def crisis_explanation(recent_level: str, crisis_level: str, scenarios: List[dict]) -> List[str]:
    lines = []
    for s in scenarios:
        lines.append(
            f"{s['name']} replay with today's weights: total return {s['total_return']:+.0%}, "
            f"worst peak-to-trough fall {abs(s['max_drawdown']):.0%}."
        )
    if recent_level != crisis_level:
        lines.append(
            f"Recent conditions rate {recent_level} risk, but the worst stretch of past "
            f"crises would have rated {crisis_level}."
        )
    else:
        lines.append(f"Both recent conditions and past crisis stretches rate {crisis_level} risk.")
    lines.append(
        "Most portfolios rate High during past crises, so compare the drawdown "
        "figures across scenarios, not just the label."
    )
    return lines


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
        scenarios = crisis_replay(quantities)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e))

    explanation = build_explanation(
        result["risk_level"], result["probabilities"], metrics
    )
    crisis_level = worst_level(scenarios) if scenarios else None
    if scenarios:
        explanation = explanation[:-1] \
            + crisis_explanation(result["risk_level"], crisis_level, scenarios) \
            + explanation[-1:]

    return RiskResponse(
        risk_level=result["risk_level"],
        portfolio_value=metrics["portfolio_value"],
        annualized_volatility=metrics["annualized_volatility"],
        max_drawdown=metrics["max_drawdown"],
        sharpe_ratio=metrics["sharpe_ratio"],
        risk_contributors=[RiskContributor(**c) for c in metrics["risk_contributors"]],
        explanation=explanation,
        risk_probabilities=result["probabilities"],
        crisis_risk_level=crisis_level,
        crisis_scenarios=[CrisisScenario(**s) for s in scenarios],
    )


@router.get("/symbols")
def supported_symbols():
    stocks = [s for s in available_symbols() if not s.startswith("^")]
    return {
        "symbols": stocks,
        "benchmark": "^NSEI",
        "periods": ["1mo", "3mo", "6mo", "1y", "2y", "3y", "5y", "max"],
    }