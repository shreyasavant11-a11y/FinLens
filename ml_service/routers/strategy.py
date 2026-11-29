"""
routers/strategy.py  (Member 3)

Endpoints (all under /strategy):
  GET  /assets      dataset tickers, date range, benchmark, crisis catalogue
  POST /live        current prices (yfinance) + portfolio value
  POST /recommend   recommended weights + amounts
  POST /compare     original vs recommended vs equal-weight vs benchmark
  POST /crash       historical crisis replay (+ optional custom window)
  POST /shock       hypothetical market-fall estimate
  POST /dual-risk   recent risk vs crisis-aware risk
"""
from typing import Dict, List, Literal, Optional

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from services import backtester, data_loader, live_prices, optimizer, scenario_engine

router = APIRouter(prefix="/strategy", tags=["strategy"])

MIN_TRAIN_ROWS = 252


# ---------- request models (accept snake_case AND camelCase from Express/React) ----------
class _Base(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Holding(_Base):
    symbol: str
    quantity: float = Field(gt=0)


class StrategyRequest(_Base):
    holdings: List[Holding] = Field(min_length=1)
    investment_amount: Optional[float] = Field(default=None, gt=0)
    risk_preference: Literal["low", "medium", "high"] = "medium"
    start: Optional[str] = None
    end: Optional[str] = None
    max_weight: float = Field(default=0.4, gt=0, le=1)
    use_live_prices: bool = True


class CrashRequest(StrategyRequest):
    scenarios: Optional[List[str]] = None
    custom_start: Optional[str] = None
    custom_end: Optional[str] = None


class ShockRequest(StrategyRequest):
    market_drop: float = Field(default=-0.2, ge=-0.9, le=0.0)


class DualRiskRequest(StrategyRequest):
    recent_years: int = Field(default=2, ge=1, le=10)


# ---------- shared preparation ----------
def _prepare(req: StrategyRequest) -> Dict:
    try:
        prices = data_loader.load_prices()
    except data_loader.DataError as e:
        raise HTTPException(status_code=400, detail=str(e))

    assets, bench, bench_col = data_loader.split_assets_and_benchmark(prices)

    qty: Dict[str, float] = {}
    missing = []
    for h in req.holdings:
        col = data_loader.resolve_symbol(h.symbol, assets.columns)
        if col is None:
            missing.append(h.symbol)
        else:
            qty[col] = qty.get(col, 0.0) + h.quantity
    if missing:
        raise HTTPException(status_code=400, detail={
            "message": f"Symbols not found in the historical dataset: {', '.join(missing)}",
            "available": [str(c) for c in assets.columns][:60]})

    cols = list(qty.keys())
    latest = live_prices.get_latest_prices(cols, assets, req.use_live_prices)
    values = {c: qty[c] * latest[c]["price"] for c in cols}
    total = sum(values.values())
    if total <= 0:
        raise HTTPException(status_code=400, detail="Portfolio value is zero.")
    return {
        "assets": assets, "bench": bench, "bench_col": bench_col, "cols": cols, "qty": qty,
        "latest": latest, "values": values, "total": total,
        "orig_w": {c: values[c] / total for c in cols},
        "base": float(req.investment_amount or total),
    }


def _ts(x: Optional[str], name: str) -> Optional[pd.Timestamp]:
    if not x:
        return None
    try:
        return pd.Timestamp(x)
    except Exception:
        raise HTTPException(status_code=400, detail=f"Invalid {name} date: {x} (use YYYY-MM-DD)")


def _recommend_fn(req: StrategyRequest):
    return lambda rets: optimizer.recommend(rets, req.risk_preference, req.max_weight)["weights"]


def _live_block(ctx: Dict) -> List[Dict]:
    return [{"symbol": c, "quantity": ctx["qty"][c], **ctx["latest"][c],
             "value": ctx["values"][c], "weight": ctx["orig_w"][c]} for c in ctx["cols"]]


# ---------- endpoints ----------
@router.get("/assets")
def assets_info():
    try:
        prices = data_loader.load_prices()
    except data_loader.DataError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {**data_loader.dataset_summary(prices),
            "scenarios": scenario_engine.list_scenarios(prices.index)}


@router.post("/live")
def live(req: StrategyRequest):
    ctx = _prepare(req)
    return {"total_value": ctx["total"], "holdings": _live_block(ctx),
            "sources": sorted({v["source"] for v in ctx["latest"].values()})}


@router.post("/recommend")
def recommend(req: StrategyRequest):
    ctx = _prepare(req)
    rets = ctx["assets"][ctx["cols"]].dropna()
    rets = rets.loc[_ts(req.start, "start"):_ts(req.end, "end")].pct_change().dropna()
    if len(rets) < 60:
        raise HTTPException(status_code=400, detail="Need at least 60 common trading days to optimise.")
    opt = optimizer.recommend(rets, req.risk_preference, req.max_weight)
    w = opt["weights"]

    cur = pd.Series(ctx["orig_w"]).reindex(rets.columns)
    cov = rets.cov().values * 252
    cur_vol = float((cur.values @ cov @ cur.values) ** 0.5)
    cur_ret = float((rets.mean() * 252 * cur).sum())

    rows = []
    for c in ctx["cols"]:
        price = ctx["latest"][c]["price"]
        amt = w[c] * ctx["base"]
        rows.append({
            "symbol": c, "price": price, "price_source": ctx["latest"][c]["source"],
            "current_weight": ctx["orig_w"][c], "recommended_weight": w[c],
            "current_value": ctx["values"][c], "recommended_amount": amt,
            "change_amount": amt - ctx["values"][c],
            "recommended_shares": int(amt // price) if price > 0 else 0,
        })
    return {
        "risk_preference": req.risk_preference, "investment_amount": ctx["base"],
        "fit_period": {"start": rets.index[0].strftime("%Y-%m-%d"), "end": rets.index[-1].strftime("%Y-%m-%d")},
        "recommended": {"expected_return": opt["expected_return"], "expected_vol": opt["expected_vol"],
                        "method": opt["method"], "converged": opt["converged"]},
        "current": {"expected_return": cur_ret, "expected_vol": cur_vol},
        "allocation": rows,
        "note": "Weights are fitted on past data (in-sample). Expected figures describe history, not the future. "
                "This is analysis, not investment advice.",
    }


@router.post("/compare")
def compare(req: StrategyRequest):
    ctx = _prepare(req)
    common = ctx["assets"][ctx["cols"]].dropna()
    if len(common) < 60:
        raise HTTPException(status_code=400, detail="Holdings share fewer than 60 common trading days.")
    idx = common.index

    start, end = _ts(req.start, "start"), _ts(req.end, "end")
    if start is not None:
        eval_start = start
    elif len(idx) >= 600:
        eval_start = idx[int(len(idx) * 0.6)]   # fit on first 60%, test on last 40%
    else:
        eval_start = idx[0]
    eval_end = end if end is not None else idx[-1]

    train = common.loc[: eval_start - pd.Timedelta(days=1)]
    out_of_sample = len(train) >= MIN_TRAIN_ROWS
    fit_rets = (train if out_of_sample else common.loc[eval_start:eval_end]).pct_change().dropna()
    if len(fit_rets) < 60:
        raise HTTPException(status_code=400, detail="Not enough data in the fit window.")

    opt = optimizer.recommend(fit_rets, req.risk_preference, req.max_weight)
    try:
        result = backtester.compare_strategies(ctx["assets"], ctx["bench"], ctx["orig_w"], opt["weights"],
                                               eval_start, eval_end, ctx["base"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {
        **result,
        "recommended_weights": opt["weights"], "original_weights": ctx["orig_w"],
        "risk_preference": req.risk_preference, "investment_amount": ctx["base"],
        "fit_period": {"start": fit_rets.index[0].strftime("%Y-%m-%d"), "end": fit_rets.index[-1].strftime("%Y-%m-%d")},
        "out_of_sample": out_of_sample,
        "benchmark_name": ctx["bench_col"],
        "note": ("Recommended weights were fitted on data BEFORE the evaluation period (out-of-sample)."
                 if out_of_sample else
                 "Not enough earlier history, so weights were fitted on the same period they are tested on "
                 "(in-sample); treat the recommended result as optimistic."),
        "live": _live_block(ctx),
    }


@router.post("/crash")
def crash(req: CrashRequest):
    ctx = _prepare(req)
    full = ctx["assets"][ctx["cols"]].dropna()
    if len(full) < 60:
        raise HTTPException(status_code=400, detail="Holdings share fewer than 60 common trading days.")
    fn = _recommend_fn(req)
    default_reco = fn(full.pct_change().dropna())
    custom = {"start": req.custom_start, "end": req.custom_end} if req.custom_start and req.custom_end else None
    if custom:
        _ts(req.custom_start, "customStart"); _ts(req.custom_end, "customEnd")
    results = scenario_engine.run_crisis_replay(
        ctx["assets"], ctx["bench"], ctx["cols"], ctx["orig_w"], ctx["base"], fn, default_reco,
        req.scenarios, custom)
    return {"investment_amount": ctx["base"], "benchmark_name": ctx["bench_col"],
            "scenarios": results, "live": _live_block(ctx),
            "disclaimer": "Historical replay of what happened, applied to your current holdings. "
                          "It does not predict that the same event will happen again."}


@router.post("/shock")
def shock(req: ShockRequest):
    ctx = _prepare(req)
    try:
        return scenario_engine.hypothetical_shock(ctx["assets"], ctx["bench"], ctx["cols"],
                                                  ctx["orig_w"], ctx["base"], req.market_drop)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/dual-risk")
def dual_risk(req: DualRiskRequest):
    ctx = _prepare(req)
    try:
        return scenario_engine.dual_regime_risk(ctx["assets"], ctx["cols"], ctx["orig_w"], req.recent_years)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
