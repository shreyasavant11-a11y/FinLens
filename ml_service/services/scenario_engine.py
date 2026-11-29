"""
scenario_engine.py  (Member 3)  -  Historical Crisis Replay + Dual-Regime Risk

* Crisis replay: applies a named historical window to the user's CURRENT holdings
  (what would this portfolio have done?). This is a replay of the past, not a forecast.
* Hypothetical shock: beta-based estimate of loss for an assumed market fall.
* Dual-regime risk: recent window vs. the full history that includes crises.

Honesty rules built in:
  - If the dataset has no data for a window, the scenario returns status="no_data".
  - Assets that did not exist yet at the window start are excluded and listed.
  - The recommended allocation is re-fitted ONLY on data before the crisis when
    >= 1 year of earlier data exists (out-of-sample); otherwise it is flagged in-sample.
"""
from typing import Callable, Dict, List, Optional

import numpy as np
import pandas as pd

from .backtester import _f, downsample, growth_curve, perf_metrics

TRADING_DAYS = 252

# Approximate Nifty-50 peak-to-trough windows (dates are approximate; results come
# from whatever prices are in the dataset for exactly these dates).
CRISES: Dict[str, Dict] = {
    "covid_crash": {"name": "COVID-19 crash", "start": "2020-02-19", "end": "2020-03-23",
                    "description": "Pandemic sell-off, the fastest fall in modern Indian market history."},
    "gfc_2008": {"name": "Global Financial Crisis", "start": "2008-01-08", "end": "2009-03-09",
                 "description": "Lehman collapse and global credit freeze."},
    "demonetisation": {"name": "Demonetisation shock", "start": "2016-11-08", "end": "2016-12-26",
                       "description": "Cash withdrawal announcement; a short, domestic shock."},
    "ilfs_2018": {"name": "IL&FS credit crunch", "start": "2018-08-28", "end": "2018-10-26",
                  "description": "NBFC liquidity scare and mid-cap sell-off."},
    "rate_hike_2022": {"name": "2022 rate-hike sell-off", "start": "2021-10-19", "end": "2022-06-17",
                       "description": "Global inflation and aggressive rate hikes."},
}


def renorm(weights: Dict[str, float], keep: List[str]) -> Dict[str, float]:
    sub = {c: float(weights.get(c, 0.0)) for c in keep}
    total = sum(sub.values())
    if total <= 0:
        return {c: 1.0 / len(keep) for c in keep}
    return {c: v / total for c, v in sub.items()}


def list_scenarios(index: pd.DatetimeIndex) -> List[Dict]:
    out = []
    for key, m in CRISES.items():
        s, e = pd.Timestamp(m["start"]), pd.Timestamp(m["end"])
        available = index[0] <= s + pd.Timedelta(days=7) and index[-1] >= e - pd.Timedelta(days=7)
        out.append({"key": key, **m, "available": bool(available)})
    return out


def _window_stats(wd: pd.DataFrame, w: Dict[str, float], base: float) -> Dict:
    g = growth_curve(wd, w)
    total = g.iloc[-1] / g.iloc[0] - 1
    dd = g / g.cummax() - 1
    return {
        "return": _f(total),
        "max_drawdown": _f(dd.min()),
        "worst_day": _f(g.pct_change().min()),
        "loss_amount": _f(base * total),
        "final_value": _f(base * (1 + total)),
        "trough_date": g.idxmin().strftime("%Y-%m-%d"),
    }, g


def _replay_one(key: str, meta: Dict, assets: pd.DataFrame, bench: Optional[pd.Series],
                cols: List[str], orig_w: Dict[str, float], base: float,
                recommend_fn: Callable[[pd.DataFrame], Dict[str, float]],
                default_reco_w: Dict[str, float]) -> Dict:
    result = {"key": key, "name": meta["name"], "description": meta.get("description", ""),
              "start": meta["start"], "end": meta["end"]}
    start, end = pd.Timestamp(meta["start"]), pd.Timestamp(meta["end"])

    if assets.index[0] > start + pd.Timedelta(days=7) or assets.index[-1] < end - pd.Timedelta(days=7):
        return {**result, "status": "no_data",
                "message": f"Dataset covers {assets.index[0]:%Y-%m-%d} to {assets.index[-1]:%Y-%m-%d}, "
                           f"which does not include this period."}

    win_all = assets.loc[start:end]
    if len(win_all) < 5:
        return {**result, "status": "no_data", "message": "Fewer than 5 trading days in this window."}

    first_day = win_all.index[0]
    avail = [c for c in cols if assets[c].first_valid_index() is not None
             and assets[c].first_valid_index() <= first_day]
    excluded = [c for c in cols if c not in avail]
    if not avail:
        return {**result, "status": "no_data",
                "message": "None of your holdings have price history for this period."}

    wd = assets.loc[start:end, avail].dropna()
    orig = renorm(orig_w, avail)
    coverage = float(sum(orig_w.get(c, 0.0) for c in avail))
    base_full = base
    base = base * coverage  # rupee figures cover only the part of the portfolio that has data

    # Recommended weights: re-fit on data BEFORE the crisis when possible (out-of-sample).
    train = assets.loc[: start - pd.Timedelta(days=1), avail].dropna()
    if len(train) >= TRADING_DAYS + 1:
        reco = renorm(recommend_fn(train.pct_change().dropna()), avail)
        out_of_sample = True
    else:
        reco = renorm(default_reco_w, avail)
        out_of_sample = False
    equal = {c: 1.0 / len(avail) for c in avail}

    stats_o, g_o = _window_stats(wd, orig, base)
    stats_r, g_r = _window_stats(wd, reco, base)
    stats_e, g_e = _window_stats(wd, equal, base)

    curves = {"original": g_o, "recommended": g_r, "equal_weight": g_e}
    bench_stats = None
    if bench is not None:
        b = bench.loc[start:end].dropna()
        if len(b) >= 5:
            gb = (b / b.iloc[0]).reindex(wd.index).ffill()
            curves["benchmark"] = gb
            dd_b = gb / gb.cummax() - 1
            bench_stats = {"return": _f(gb.iloc[-1] - 1), "max_drawdown": _f(dd_b.min()),
                           "loss_amount": _f(base * (gb.iloc[-1] - 1))}

    # Asset-level losses
    assets_rows = []
    for c in avail:
        ser = wd[c]
        ret = ser.iloc[-1] / ser.iloc[0] - 1
        mdd = (ser / ser.cummax() - 1).min()
        assets_rows.append({
            "symbol": c, "weight_original": _f(orig[c]), "weight_recommended": _f(reco[c]),
            "return": _f(ret), "max_drawdown": _f(mdd),
            "loss_amount": _f(orig[c] * base * ret),
        })
    assets_rows.sort(key=lambda r: r["loss_amount"] if r["loss_amount"] is not None else 0)

    # Diversification check: did the portfolio fall less than its parts on average?
    avg_asset_mdd = sum(orig[c] * (assets_rows_by(assets_rows, c)["max_drawdown"] or 0) for c in avail)
    port_mdd = stats_o["max_drawdown"] or 0
    div_benefit = None
    if avg_asset_mdd < 0:
        div_benefit = _f(1 - abs(port_mdd) / abs(avg_asset_mdd))

    # Recovery time (original portfolio): days from trough until value regains the pre-crisis level
    recovery_days = None
    rest = assets.loc[first_day:, avail].dropna()
    if len(rest) > 2:
        g_rest = growth_curve(rest, orig)
        trough = g_o.idxmin()
        after = g_rest.loc[trough:]
        back = after[after >= 1.0]
        if len(back):
            recovery_days = int((back.index[0] - trough).days)

    # Plain-English insights
    insights = []
    r_o = stats_o["return"] or 0
    insights.append(f"Your current holdings would have lost {abs(r_o):.1%} "
                    f"(about ₹{abs(stats_o['loss_amount'] or 0):,.0f}) between {wd.index[0]:%d %b %Y} and {wd.index[-1]:%d %b %Y}."
                    if r_o < 0 else
                    f"Your current holdings would have gained {r_o:.1%} over this window.")
    if bench_stats and bench_stats["return"] is not None:
        diff = (r_o - bench_stats["return"]) * 100
        insights.append(f"The benchmark moved {bench_stats['return']:.1%}; your portfolio did "
                        f"{abs(diff):.1f} percentage points {'better' if diff > 0 else 'worse'}.")
    diff_r = ((stats_r["return"] or 0) - r_o) * 100
    insights.append(f"The recommended allocation would have ended {abs(diff_r):.1f} percentage points "
                    f"{'better' if diff_r > 0 else 'worse'} than your current mix"
                    f"{' (weights fitted only on pre-crisis data)' if out_of_sample else ' (weights fitted on full history, so this is optimistic)'}.")
    worst = assets_rows[0]
    total_loss = sum(r["loss_amount"] or 0 for r in assets_rows)
    if total_loss < 0 and (worst["loss_amount"] or 0) / total_loss > 0.4:
        insights.append(f"{worst['symbol']} caused {(worst['loss_amount'] / total_loss):.0%} of the loss; "
                        f"concentration, not only the market, drove the result.")
    if div_benefit is not None:
        if div_benefit < 0.1:
            insights.append("Diversification did little here: your holdings fell almost together.")
        else:
            insights.append(f"Diversification reduced the worst drawdown by about {div_benefit:.0%} "
                            f"compared with the average single holding.")
    if recovery_days is not None:
        insights.append(f"After the low, it took about {recovery_days} days to regain the starting value.")
    else:
        insights.append("The starting value had not been regained within the dataset after the low.")
    if excluded:
        insights.append(f"Excluded (no price history yet): {', '.join(excluded)}. "
                        f"Figures cover only {coverage:.0%} of your portfolio (about ₹{base:,.0f} of ₹{base_full:,.0f}).")

    frame = downsample(pd.DataFrame(curves) * base, 300)
    return {
        **result, "status": "ok",
        "trading_days": int(len(wd)),
        "coverage_pct": _f(coverage),
        "excluded_assets": excluded,
        "recommended_out_of_sample": out_of_sample,
        "original": stats_o, "recommended": stats_r, "equal_weight": stats_e, "benchmark": bench_stats,
        "diversification_benefit": div_benefit,
        "recovery_days": recovery_days,
        "assets": assets_rows,
        "curves": [{"date": d.strftime("%Y-%m-%d"), **{k: _f(v) for k, v in row.items()}}
                   for d, row in frame.iterrows()],
        "insights": insights,
    }


def assets_rows_by(rows: List[Dict], symbol: str) -> Dict:
    return next(r for r in rows if r["symbol"] == symbol)


def run_crisis_replay(assets, bench, cols, orig_w, base, recommend_fn, default_reco_w,
                      scenario_keys: Optional[List[str]] = None,
                      custom: Optional[Dict[str, str]] = None) -> List[Dict]:
    scenarios = {}
    keys = list(CRISES.keys()) if scenario_keys is None else scenario_keys
    for k in keys:
        if k in CRISES:
            scenarios[k] = CRISES[k]
    if custom and custom.get("start") and custom.get("end"):
        scenarios["custom"] = {"name": "Custom window", "start": custom["start"], "end": custom["end"],
                               "description": "User-selected historical window."}
    return [_replay_one(k, m, assets, bench, cols, orig_w, base, recommend_fn, default_reco_w)
            for k, m in scenarios.items()]


def hypothetical_shock(assets: pd.DataFrame, bench: Optional[pd.Series], cols: List[str],
                       orig_w: Dict[str, float], base: float, market_drop: float) -> Dict:
    """Beta-based estimate: asset loss ~ beta * market_drop (market_drop e.g. -0.2)."""
    rets = assets[cols].pct_change().dropna(how="all")
    if bench is not None:
        mkt = bench.pct_change().reindex(rets.index)
        proxy = "benchmark"
    else:
        mkt = rets.mean(axis=1)
        proxy = "equal-weight average of your holdings"
    df = rets.copy()
    df["__m"] = mkt
    df = df.dropna()
    if len(df) < 60:
        raise ValueError("Not enough overlapping history to estimate betas (need 60+ days).")
    var_m = df["__m"].var()
    rows, port = [], 0.0
    for c in cols:
        beta = float(df[c].cov(df["__m"]) / var_m) if var_m > 0 else 1.0
        est = max(-1.0, beta * market_drop)
        port += orig_w[c] * est
        rows.append({"symbol": c, "beta": _f(beta), "estimated_return": _f(est),
                     "estimated_loss_amount": _f(orig_w[c] * base * est)})
    return {"market_drop": market_drop, "market_proxy": proxy,
            "portfolio_estimated_return": _f(port),
            "portfolio_estimated_loss_amount": _f(base * port),
            "assets": rows,
            "note": "Linear beta estimate from past data. Real crashes are rarely this tidy; "
                    "treat it as a rough sensitivity, not a forecast."}


def _regime_stats(rets: pd.DataFrame, w: Dict[str, float]) -> Dict:
    wv = pd.Series(w).reindex(rets.columns).fillna(0.0)
    pr = rets @ wv  # constant weights, daily rebalanced
    g = (1 + pr).cumprod()
    var95 = pr.quantile(0.05)
    return {
        "start": rets.index[0].strftime("%Y-%m-%d"), "end": rets.index[-1].strftime("%Y-%m-%d"),
        "trading_days": int(len(pr)),
        "annual_volatility": _f(pr.std() * np.sqrt(TRADING_DAYS)),
        "max_drawdown": _f((g / g.cummax() - 1).min()),
        "var_95_daily": _f(var95),
        "cvar_95_daily": _f(pr[pr <= var95].mean()),
        "worst_day": _f(pr.min()),
    }


def dual_regime_risk(assets: pd.DataFrame, cols: List[str], orig_w: Dict[str, float],
                     recent_years: int = 2) -> Dict:
    common = assets[cols].dropna()
    rets = common.pct_change().dropna()
    if len(rets) < 60:
        raise ValueError("Not enough common history for dual-regime analysis (need 60+ days).")
    recent_start = rets.index[-1] - pd.DateOffset(years=recent_years)
    recent = rets.loc[recent_start:]
    full = rets
    same = len(recent) >= len(full) - 5

    rs, fs = _regime_stats(recent, orig_w), _regime_stats(full, orig_w)
    included = [m["name"] for m in CRISES.values()
                if pd.Timestamp(m["start"]) >= full.index[0] and pd.Timestamp(m["end"]) <= full.index[-1]]
    ratio = _f(fs["annual_volatility"] / rs["annual_volatility"]) if rs["annual_volatility"] else None
    if same:
        msg = "The dataset is no longer than the recent window, so both views are identical."
    elif ratio and ratio > 1.25:
        msg = (f"Crisis-aware volatility is {ratio:.2f}x the recent figure. The recent window looks calmer "
               f"than your portfolio's full history, so downside may be understated.")
    elif ratio and ratio < 0.8:
        msg = "Recent volatility is higher than the long-run figure; the current period is unusually turbulent."
    else:
        msg = "Recent and crisis-aware volatility are similar; recent risk is a fair summary of history."
    return {"recent": {**rs, "label": f"Recent ({recent_years}y)"},
            "crisis_aware": {**fs, "label": "Full history incl. stress periods"},
            "volatility_ratio": ratio, "crises_in_window": included, "same_window": bool(same),
            "message": msg}
