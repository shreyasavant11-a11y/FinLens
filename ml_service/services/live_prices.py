"""
live_prices.py  (Member 3)

CURRENT prices via yfinance. If Yahoo is unreachable (offline, rate-limited, bad ticker)
we fall back to the last price in the historical dataset and say so in the response,
so the API never crashes because of the network.
"""
import logging
import time
from typing import Dict, List

import pandas as pd

logging.getLogger("yfinance").setLevel(logging.CRITICAL)

_CACHE: Dict[str, tuple] = {}
_TTL_SECONDS = 60


def _fallback(symbol: str, prices: pd.DataFrame) -> dict:
    ser = prices[symbol].dropna()
    price = float(ser.iloc[-1])
    prev = float(ser.iloc[-2]) if len(ser) > 1 else price
    return {
        "price": price,
        "prev_close": prev,
        "change_pct": (price / prev - 1) if prev else 0.0,
        "source": "dataset",
        "as_of": ser.index[-1].strftime("%Y-%m-%d"),
    }


def _fetch_yfinance(symbols: List[str]) -> Dict[str, dict]:
    import yfinance as yf  # imported lazily so the app still starts without it

    data = yf.download(symbols, period="7d", interval="1d", auto_adjust=True,
                       progress=False, threads=True)
    if data is None or len(data) == 0:
        return {}
    close = data["Close"]
    if isinstance(close, pd.Series):
        close = close.to_frame(symbols[0])
    out = {}
    for s in symbols:
        if s not in close.columns:
            continue
        ser = close[s].dropna()
        if ser.empty:
            continue
        price = float(ser.iloc[-1])
        prev = float(ser.iloc[-2]) if len(ser) > 1 else price
        out[s] = {
            "price": price,
            "prev_close": prev,
            "change_pct": (price / prev - 1) if prev else 0.0,
            "source": "yfinance",
            "as_of": ser.index[-1].strftime("%Y-%m-%d"),
        }
    return out


def get_latest_prices(symbols: List[str], dataset_prices: pd.DataFrame, use_live: bool = True) -> Dict[str, dict]:
    """symbols must be dataset column names. Returns {symbol: {price, prev_close, change_pct, source, as_of}}."""
    result: Dict[str, dict] = {}
    if use_live:
        now = time.time()
        missing = []
        for s in symbols:
            hit = _CACHE.get(s)
            if hit and now - hit[0] < _TTL_SECONDS:
                result[s] = hit[1]
            else:
                missing.append(s)
        if missing:
            try:
                fetched = _fetch_yfinance(missing)
                for s, v in fetched.items():
                    _CACHE[s] = (now, v)
                    result[s] = v
            except Exception:
                pass  # network problems -> fall back below
    for s in symbols:
        if s not in result:
            result[s] = _fallback(s, dataset_prices)
    return result
