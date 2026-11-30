# 📊 BIST Volatility & Risk Analysis (`bist-risk`)

> Annualized volatility, Sharpe ratio, maximum drawdown and a 5-tier relative risk score for Borsa Istanbul (BIST) stocks, computed from real Yahoo Finance prices and refreshed automatically every month.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python) ![pandas](https://img.shields.io/badge/pandas-2.0-150458?logo=pandas) ![yfinance](https://img.shields.io/badge/data-yfinance-orange) ![BIST](https://img.shields.io/badge/market-BIST-003087)
[![Tests](https://github.com/pars1905/pars1905-financial-volatility-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/pars1905/pars1905-financial-volatility-analysis/actions/workflows/tests.yml)
[![Refresh market data](https://github.com/pars1905/pars1905-financial-volatility-analysis/actions/workflows/refresh-data.yml/badge.svg)](https://github.com/pars1905/pars1905-financial-volatility-analysis/actions/workflows/refresh-data.yml)

---

## 📌 Overview

The tool answers four questions for any basket of BIST stocks:

- Which stocks offer the best risk-adjusted returns (Sharpe ratio)?
- How does each stock rank on the volatility-return trade-off?
- How deep was each stock's worst peak-to-trough fall (maximum drawdown)?
- Which relative risk tier (1–5) does each stock fall into?

By default it analyses 10 BIST blue chips over the last two years. The results below are **generated from the data, not written by hand**: a GitHub Action downloads fresh prices on the 2nd of each month, saves a snapshot to [`data/prices.csv`](data/prices.csv), redraws the charts and rewrites this section.

## 📈 Latest results

<!-- RESULTS:START -->

_Waiting for the first automated data refresh._

<!-- RESULTS:END -->

---

## 🚀 Usage

```bash
git clone https://github.com/pars1905/pars1905-financial-volatility-analysis.git
cd pars1905-financial-volatility-analysis
pip install -e .

bist-risk                                   # 10 default blue chips, last 2 years
bist-risk --tickers GARAN,BIMAS,THYAO       # any tickers; .IS is added automatically
bist-risk --rf 0.40 --years 3               # custom risk-free rate and window
bist-risk --start 2024-01-01 --end 2025-12-31
bist-risk --prices-csv data/prices.csv      # offline, from the saved snapshot
```

Outputs go to `results/` (`summary.csv` plus five charts). `python -m bist_risk` and `python financial_volatility_analysis.py` work the same way.

If Yahoo Finance cannot be reached, the tool **stops with an error instead of silently inventing data**. For a demo without network access, `--synthetic` produces clearly labelled fake prices; charts and output are marked "SYNTHETIC DATA".

## 🧮 Methodology

| Metric | Formula |
|---|---|
| Daily return | `r_t = P_t / P_{t−1} − 1` on adjusted close prices |
| Annualized return | `mean(r) × 252` |
| CAGR | `(P_end / P_start)^(1 / years) − 1` |
| Annualized volatility | `std(r) × √252` |
| Sharpe ratio | `(annualized return − rf) / annualized volatility` |
| Maximum drawdown | `min(cumulative / running peak − 1)` |
| Risk tier (1–5) | Volatility rank split into five equal groups; 1 = lowest, 5 = highest. Tiers are **relative** to the basket analysed. |

**Risk-free rate:** the default is **36%**, the TCMB one-week repo policy rate as of November 2026 (cut from 37% in October 2026). Pass `--rf` to use another rate, e.g. a government bond yield. Note that Sharpe ratios in a high-rate, high-inflation market are very sensitive to this choice.

## ⚠️ Limitations

- Prices come from Yahoo Finance and may contain gaps or errors; dividends and splits are reflected through adjusted prices.
- Returns are in nominal Turkish lira; with high inflation, nominal returns overstate real gains.
- Past volatility does not predict future volatility.

## 💡 Domain background

This project builds on professional experience constructing quantitative scoring methodologies and processing 1,000+ TEFAS fund records. The 5-tier classification mirrors the idea behind fund risk-rating frameworks, applied here as a relative ranking of stocks.

## 📁 Repository structure

```
bist_risk/             Package: data loading, metrics, charts, report, CLI
tests/                 Unit tests (offline, no network needed)
data/prices.csv        Latest real price snapshot (+ prices.json metadata)
results/               summary.csv and charts from the latest run
.github/workflows/     tests.yml, refresh-data.yml (monthly real-data refresh)
```

## ⚠️ Disclaimer

For educational purposes only. Not investment advice.

## 👤 Author

**Osman Manay** — Applied Economist & Financial Analyst
[LinkedIn](https://linkedin.com/in/osman-m-48b3171ba) · [GitHub](https://github.com/pars1905)
