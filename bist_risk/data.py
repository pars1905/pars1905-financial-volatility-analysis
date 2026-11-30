"""Price loading: Yahoo Finance, a saved CSV snapshot, or clearly labelled synthetic data."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

DEFAULT_TICKERS = [
    "GARAN.IS", "AKBNK.IS", "THYAO.IS", "EREGL.IS", "BIMAS.IS",
    "ASELS.IS", "KCHOL.IS", "SAHOL.IS", "SISE.IS", "TUPRS.IS",
]

NAMES = {
    "GARAN.IS": ("Garanti BBVA", "Banking"),
    "AKBNK.IS": ("Akbank", "Banking"),
    "THYAO.IS": ("Turkish Airlines", "Transport"),
    "EREGL.IS": ("Eregli Demir-Celik", "Steel"),
    "BIMAS.IS": ("BIM Magazalar", "Retail"),
    "ASELS.IS": ("Aselsan", "Defense"),
    "KCHOL.IS": ("Koc Holding", "Holding"),
    "SAHOL.IS": ("Sabanci Holding", "Holding"),
    "SISE.IS": ("Sisecam", "Glass"),
    "TUPRS.IS": ("Tupras", "Energy"),
}


class DataError(RuntimeError):
    """Raised when real market data cannot be loaded."""


@dataclass
class PriceData:
    prices: pd.DataFrame
    source: str  # "yfinance", "csv" or "synthetic"
    downloaded_at: str | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def start(self) -> str:
        return self.prices.index.min().strftime("%Y-%m-%d")

    @property
    def end(self) -> str:
        return self.prices.index.max().strftime("%Y-%m-%d")


def normalize_tickers(raw: str | list[str] | None) -> list[str]:
    """Accept 'GARAN,bimas.is' style input; add the .IS suffix when missing."""
    if raw is None:
        return list(DEFAULT_TICKERS)
    items = raw.split(",") if isinstance(raw, str) else raw
    out: list[str] = []
    for item in items:
        t = item.strip().upper()
        if not t:
            continue
        if "." not in t:
            t += ".IS"
        if t not in out:
            out.append(t)
    if not out:
        raise ValueError("No tickers given.")
    return out


def _clean(prices: pd.DataFrame, tickers: list[str], min_rows: int = 60) -> pd.DataFrame:
    prices = prices.sort_index().dropna(how="all")
    missing = [t for t in tickers if t not in prices.columns or prices[t].dropna().empty]
    if missing:
        raise DataError(f"No price data for: {', '.join(missing)}")
    prices = prices[tickers].ffill().dropna()
    if len(prices) < min_rows:
        raise DataError(f"Only {len(prices)} common trading days; need at least {min_rows}.")
    return prices


def load_yfinance(tickers: list[str], start: str, end: str) -> PriceData:
    try:
        import yfinance as yf
    except ImportError as exc:  # pragma: no cover
        raise DataError("yfinance is not installed (pip install yfinance).") from exc
    def fetch(batch: list[str]) -> pd.DataFrame:
        # threads=False avoids yfinance's "database is locked" cache errors.
        raw = yf.download(batch, start=start, end=end, progress=False,
                          auto_adjust=True, threads=False)
        if raw is None or raw.empty:
            return pd.DataFrame()
        if isinstance(raw.columns, pd.MultiIndex):
            close = raw["Close"]
        else:
            close = raw[["Close"]].rename(columns={"Close": batch[0]})
        close.index = pd.to_datetime(close.index).tz_localize(None)
        return close.dropna(axis=1, how="all")

    try:
        prices = fetch(tickers)
        for _ in range(2):  # retry tickers that came back empty, one at a time
            missing = [t for t in tickers if t not in prices.columns]
            for t in missing:
                one = fetch([t])
                if not one.empty:
                    prices = one if prices.empty else prices.join(one, how="outer")
    except Exception as exc:  # pragma: no cover - network dependent
        raise DataError(f"Yahoo Finance download failed: {exc}") from exc
    if prices.empty:
        raise DataError("Yahoo Finance returned no data (network blocked or tickers invalid).")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return PriceData(_clean(prices, tickers), "yfinance", downloaded_at=now)


def load_csv(path: str | Path, tickers: list[str] | None = None) -> PriceData:
    path = Path(path)
    prices = pd.read_csv(path, index_col=0, parse_dates=True)
    tickers = tickers or list(prices.columns)
    meta_path = path.with_suffix(".json")
    downloaded_at = None
    source = "csv"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        downloaded_at = meta.get("downloaded_at")
        source = meta.get("source", "csv")
    return PriceData(_clean(prices, tickers), source, downloaded_at=downloaded_at)


def save_csv(data: PriceData, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data.prices.round(6).to_csv(path, index_label="date")
    meta = {
        "source": data.source,
        "downloaded_at": data.downloaded_at,
        "start": data.start,
        "end": data.end,
        "tickers": list(data.prices.columns),
        "price_type": "adjusted close (auto_adjust=True)",
    }
    path.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")


def synthetic(tickers: list[str], days: int = 504, seed: int = 19051905) -> PriceData:
    """Deterministic fake prices for demos and tests. Never presented as market data."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end="2026-01-02", periods=days)
    market = rng.normal(0.0008, 0.014, days)
    cols = {}
    for t in tickers:
        mu = rng.uniform(0.0004, 0.0012)
        sigma = rng.uniform(0.016, 0.030)
        beta = rng.uniform(0.7, 1.3)
        r = mu + beta * market + rng.normal(0.0, sigma, days)
        cols[t] = 100.0 * np.exp(np.cumsum(r))
    return PriceData(pd.DataFrame(cols, index=dates), "synthetic",
                     notes=["SYNTHETIC DATA: results are not real market results."])
