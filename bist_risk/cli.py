"""Command line interface: bist-risk --tickers GARAN,BIMAS --rf 0.36"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from . import data as D
from .metrics import compute_metrics
from .plots import plot_all
from .report import caption, results_markdown, update_readme

# TCMB policy rate (one-week repo), cut from 37% to 36% in October 2026.
# Update when the rate changes, or pass --rf.
DEFAULT_RF = 0.36
DEFAULT_RF_NOTE = "TCMB one-week repo policy rate, as of Nov 2026"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="bist-risk",
        description="Volatility, Sharpe ratio, max drawdown and risk tiers for BIST stocks.")
    p.add_argument("--tickers", help="Comma-separated tickers; .IS is added if missing "
                   "(default: 10 BIST blue chips).")
    p.add_argument("--rf", type=float, default=DEFAULT_RF,
                   help=f"Annual risk-free rate as a decimal (default {DEFAULT_RF}, {DEFAULT_RF_NOTE}).")
    p.add_argument("--years", type=float, default=2.0, help="Look-back window in years (default 2).")
    p.add_argument("--start", help="Start date YYYY-MM-DD (overrides --years).")
    p.add_argument("--end", help="End date YYYY-MM-DD (default today).")
    p.add_argument("--prices-csv", help="Load prices from a saved CSV instead of downloading.")
    p.add_argument("--save-prices", help="Save downloaded prices to this CSV (plus a .json metadata file).")
    p.add_argument("--synthetic", action="store_true",
                   help="Use labelled synthetic prices (demo/testing only).")
    p.add_argument("--out", default="results", help="Output folder for summary.csv and charts.")
    p.add_argument("--no-plots", action="store_true", help="Skip chart generation.")
    p.add_argument("--update-readme", metavar="README",
                   help="Rewrite the results section between RESULTS markers in this file.")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    tickers = D.normalize_tickers(args.tickers)
    rf_note = DEFAULT_RF_NOTE if args.rf == DEFAULT_RF else "user-supplied"

    try:
        if args.synthetic:
            data = D.synthetic(tickers)
        elif args.prices_csv:
            data = D.load_csv(args.prices_csv, tickers if args.tickers else None)
        else:
            end = pd.Timestamp(args.end) if args.end else pd.Timestamp.today().normalize()
            start = (pd.Timestamp(args.start) if args.start
                     else end - pd.Timedelta(days=round(365.25 * args.years)))
            data = D.load_yfinance(tickers, start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))
    except (D.DataError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        print("No results written. Use --prices-csv for offline data, or --synthetic for a "
              "labelled demo.", file=sys.stderr)
        return 1

    if args.save_prices and data.source != "synthetic":
        D.save_csv(data, args.save_prices)

    m = compute_metrics(data.prices, args.rf)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    m.to_csv(out / "summary.csv", index=False, float_format="%.6f")

    for note in data.notes:
        print(f"[!] {note}")
    print(f"Source: {data.source} | {data.start} to {data.end} | "
          f"{len(data.prices)} trading days | rf={args.rf:.2%}")
    show = m[["ticker", "annual_return", "annual_vol", "sharpe", "max_drawdown", "risk_tier"]].copy()
    for c in ["annual_return", "annual_vol", "max_drawdown"]:
        show[c] = (show[c] * 100).round(1)
    show["sharpe"] = show["sharpe"].round(2)
    print(show.to_string(index=False))

    if not args.no_plots:
        plot_all(m, args.rf, caption(data, args.rf), out)
    if args.update_readme:
        changed = update_readme(args.update_readme,
                                results_markdown(m, data, args.rf, rf_note, fig_dir=args.out))
        print(f"README {'updated' if changed else 'unchanged'}: {args.update_readme}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
