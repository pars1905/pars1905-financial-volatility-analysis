"""Risk and return metrics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import NAMES

TRADING_DAYS = 252

TIER_LABELS = {1: "Very low", 2: "Low", 3: "Medium", 4: "High", 5: "Very high"}


def risk_tiers(vol: pd.Series, n_tiers: int = 5) -> pd.Series:
    """Relative tiers 1..n by volatility rank; works for any number of tickers."""
    pct = vol.rank(method="first", pct=True)
    return np.ceil(pct * n_tiers).clip(1, n_tiers).astype(int)


def compute_metrics(prices: pd.DataFrame, rf: float) -> pd.DataFrame:
    returns = prices.pct_change().dropna()
    years = len(returns) / TRADING_DAYS

    annual_return = returns.mean() * TRADING_DAYS
    annual_vol = returns.std() * np.sqrt(TRADING_DAYS)
    cagr = (prices.iloc[-1] / prices.iloc[0]) ** (1 / years) - 1
    cum = (1 + returns).cumprod()
    max_dd = (cum / cum.cummax() - 1).min()

    df = pd.DataFrame({
        "ticker": prices.columns,
        "name": [NAMES.get(t, (t, ""))[0] for t in prices.columns],
        "sector": [NAMES.get(t, (t, ""))[1] for t in prices.columns],
        "annual_return": annual_return.values,
        "cagr": cagr.values,
        "annual_vol": annual_vol.values,
        "sharpe": ((annual_return - rf) / annual_vol).values,
        "max_drawdown": max_dd.values,
    })
    df["risk_tier"] = risk_tiers(df["annual_vol"]).values
    return df.sort_values("annual_vol").reset_index(drop=True)
