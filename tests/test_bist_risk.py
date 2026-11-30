import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from bist_risk import cli
from bist_risk import data as D
from bist_risk.metrics import compute_metrics, risk_tiers
from bist_risk.report import END, START, results_markdown, update_readme


def flat_then_drop() -> pd.DataFrame:
    idx = pd.bdate_range("2025-01-01", periods=100)
    a = np.linspace(100, 200, 100)          # steady rise, no drawdown
    b = np.r_[np.full(50, 100.0), np.full(50, 50.0)]  # one 50% drop
    return pd.DataFrame({"AAA.IS": a, "BBB.IS": b}, index=idx)


class TickerTests(unittest.TestCase):
    def test_normalize_adds_suffix_and_dedupes(self):
        self.assertEqual(D.normalize_tickers("garan, BIMAS.IS,garan"), ["GARAN.IS", "BIMAS.IS"])

    def test_default_tickers(self):
        self.assertEqual(len(D.normalize_tickers(None)), 10)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            D.normalize_tickers(" , ")


class MetricTests(unittest.TestCase):
    def test_drawdown_and_sharpe(self):
        m = compute_metrics(flat_then_drop(), rf=0.0).set_index("ticker")
        self.assertAlmostEqual(m.loc["AAA.IS", "max_drawdown"], 0.0, places=9)
        self.assertAlmostEqual(m.loc["BBB.IS", "max_drawdown"], -0.5, places=9)
        self.assertGreater(m.loc["AAA.IS", "sharpe"], 0)
        self.assertLess(m.loc["BBB.IS", "sharpe"], 0)

    def test_rf_lowers_sharpe(self):
        p = D.synthetic(["X.IS", "Y.IS"]).prices
        low = compute_metrics(p, 0.0).set_index("ticker")["sharpe"]
        high = compute_metrics(p, 0.5).set_index("ticker")["sharpe"]
        self.assertTrue((high < low).all())

    def test_tiers_any_size(self):
        self.assertEqual(list(risk_tiers(pd.Series([0.3, 0.1]))), [5, 3])
        tiers = risk_tiers(pd.Series(np.arange(10.0)))
        self.assertEqual(sorted(set(tiers)), [1, 2, 3, 4, 5])


class DataTests(unittest.TestCase):
    def test_missing_ticker_raises(self):
        with self.assertRaises(D.DataError):
            D._clean(flat_then_drop(), ["AAA.IS", "ZZZ.IS"])

    def test_too_short_raises(self):
        with self.assertRaises(D.DataError):
            D._clean(flat_then_drop().iloc[:10], ["AAA.IS"])

    def test_csv_round_trip_keeps_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = D.PriceData(flat_then_drop(), "yfinance", downloaded_at="2026-11-30 10:00 UTC")
            path = Path(tmp) / "prices.csv"
            D.save_csv(src, path)
            meta = json.loads(path.with_suffix(".json").read_text())
            self.assertEqual(meta["source"], "yfinance")
            back = D.load_csv(path)
            self.assertEqual(back.source, "yfinance")
            self.assertEqual(back.downloaded_at, "2026-11-30 10:00 UTC")
            self.assertEqual(len(back.prices), 100)


class ReportTests(unittest.TestCase):
    def test_synthetic_is_flagged(self):
        d = D.synthetic(["X.IS", "Y.IS"])
        md = results_markdown(compute_metrics(d.prices, 0.36), d, 0.36, "test")
        self.assertIn("synthetic data", md.lower())

    def test_update_readme_replaces_only_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "README.md"
            p.write_text(f"intro\n{START}\nold\n{END}\noutro\n")
            self.assertTrue(update_readme(p, f"{START}\nnew\n{END}"))
            self.assertEqual(p.read_text(), f"intro\n{START}\nnew\n{END}\noutro\n")


class CliTests(unittest.TestCase):
    def test_download_failure_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(cli.D, "load_yfinance", side_effect=D.DataError("blocked")):
            rc = cli.main(["--out", tmp, "--no-plots"])
            self.assertEqual(rc, 1)
            self.assertFalse((Path(tmp) / "summary.csv").exists())

    def test_csv_run_with_plots(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv = Path(tmp) / "p.csv"
            D.save_csv(D.PriceData(flat_then_drop(), "yfinance"), csv)
            rc = cli.main(["--prices-csv", str(csv), "--out", tmp, "--rf", "0.1"])
            self.assertEqual(rc, 0)
            for name in ["summary.csv", "dashboard.png", "sharpe_ratio.png"]:
                self.assertTrue((Path(tmp) / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
