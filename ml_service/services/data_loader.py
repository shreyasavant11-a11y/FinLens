"""
data_loader.py  (Member 3 - Strategy & Crisis Lab)

Loads the HISTORICAL price dataset from CSV (the file Member 2 / the dataset provides).
Accepts either:
  WIDE  : Date, RELIANCE.NS, TCS.NS, ..., ^NSEI
  LONG  : Date, Ticker, Adj Close   (yfinance-style export)

Everything is cleaned into one wide DataFrame: date index, one column per ticker.
"""
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import List, Optional

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = Path(os.getenv("RISKLENS_DATA_PATH", ROOT / "sample_data" / "historical_prices.csv"))
BENCHMARK_NAME = os.getenv("RISKLENS_BENCHMARK", "^NSEI")

_DATE_NAMES = {"date", "datetime", "timestamp", "day"}
_TICKER_NAMES = {"ticker", "symbol", "stock", "asset"}
_PRICE_PRIORITY = ["adj close", "adjclose", "adjusted close", "close", "price"]


class DataError(Exception):
    """Raised for any problem with the dataset; routers turn it into HTTP 400."""


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(name).strip().lower()).strip()


def _find_col(columns, wanted_names) -> Optional[str]:
    for c in columns:
        if _norm(c) in wanted_names:
            return c
    return None


def _find_price_col(columns) -> Optional[str]:
    normed = {_norm(c): c for c in columns}
    for key in _PRICE_PRIORITY:
        if key in normed:
            return normed[key]
    return None


@lru_cache(maxsize=1)
def load_prices() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise DataError(
            f"Historical dataset not found at {DATA_PATH}. Put the CSV at "
            f"sample_data/historical_prices.csv or set RISKLENS_DATA_PATH."
        )

    raw = pd.read_csv(DATA_PATH)
    raw.columns = [str(c).strip() for c in raw.columns]
    date_col = _find_col(raw.columns, _DATE_NAMES) or raw.columns[0]
    ticker_col = _find_col(raw.columns, _TICKER_NAMES)
    price_col = _find_price_col(raw.columns)

    if ticker_col and price_col:  # long format -> pivot
        raw[ticker_col] = raw[ticker_col].astype(str).str.strip()
        raw[price_col] = pd.to_numeric(raw[price_col], errors="coerce")
        raw[date_col] = pd.to_datetime(raw[date_col], errors="coerce")
        raw = raw.dropna(subset=[date_col])
        df = raw.pivot_table(index=date_col, columns=ticker_col, values=price_col, aggfunc="last")
    else:  # wide format
        raw[date_col] = pd.to_datetime(raw[date_col], errors="coerce")
        raw = raw.dropna(subset=[date_col]).set_index(date_col)
        df = raw.apply(pd.to_numeric, errors="coerce")

    df.index.name = "Date"
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(axis=1, how="all")
    df = df.ffill()  # fills gaps only; leading NaNs (late-listed stocks) stay NaN
    df = df.where(df > 0)  # prices must be positive
    df = df.dropna(axis=1, how="all")

    if df.shape[0] < 30 or df.shape[1] < 1:
        raise DataError("Dataset is too small: need at least 30 dated rows and 1 ticker column.")
    return df


def get_benchmark_column(prices: pd.DataFrame) -> Optional[str]:
    """Return the benchmark column name if present in the dataset, else None."""
    upper = {str(c).upper(): c for c in prices.columns}
    if BENCHMARK_NAME.upper() in upper:
        return upper[BENCHMARK_NAME.upper()]
    for c in prices.columns:
        u = str(c).upper()
        if any(k in u for k in ("NSEI", "NIFTY", "SENSEX", "GSPC", "BSESN")):
            return c
    return None


def split_assets_and_benchmark(prices: pd.DataFrame):
    bench_col = get_benchmark_column(prices)
    if bench_col:
        return prices.drop(columns=[bench_col]), prices[bench_col], bench_col
    return prices, None, None


def resolve_symbol(symbol: str, columns) -> Optional[str]:
    """Match a user symbol ('tcs', 'TCS.NS') to a dataset column, case/suffix tolerant."""
    s = str(symbol).strip().upper()
    by_upper = {str(c).upper(): c for c in columns}
    if s in by_upper:
        return by_upper[s]
    for suffix in (".NS", ".BO"):
        if s + suffix in by_upper:
            return by_upper[s + suffix]
        if s.endswith(suffix) and s[: -len(suffix)] in by_upper:
            return by_upper[s[: -len(suffix)]]
    return None


def dataset_summary(prices: pd.DataFrame) -> dict:
    assets, bench, bench_col = split_assets_and_benchmark(prices)
    return {
        "tickers": [str(c) for c in assets.columns],
        "benchmark": bench_col,
        "start": prices.index[0].strftime("%Y-%m-%d"),
        "end": prices.index[-1].strftime("%Y-%m-%d"),
        "rows": int(prices.shape[0]),
        "first_valid": {str(c): prices[c].first_valid_index().strftime("%Y-%m-%d") for c in prices.columns},
    }
