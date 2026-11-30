"""Charts. Every figure carries the data source, period and risk-free rate."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

BLUE = "#003087"
RED = "#e31937"


def _style() -> None:
    plt.rcParams.update({
        "font.family": "serif", "font.size": 11, "axes.titleweight": "bold",
        "axes.edgecolor": "#222", "axes.linewidth": 0.8,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "grid.color": "#dddddd", "grid.linestyle": "--", "grid.linewidth": 0.5,
    })


def _short(t: str) -> str:
    return t.replace(".IS", "")


def _caption(fig: plt.Figure, caption: str) -> None:
    fig.text(0.99, 0.005, caption, ha="right", va="bottom", fontsize=8, color="#555")


def _save(fig: plt.Figure, out: Path, name: str) -> Path:
    path = out / name
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def _barh(ax, labels, values, colors, fmt, title, xlabel):
    bars = ax.barh(labels, values, color=colors, edgecolor="white")
    for bar, v in zip(bars, values):
        ax.text(v, bar.get_y() + bar.get_height() / 2, f" {fmt.format(v)} ",
                va="center", ha="left" if v >= 0 else "right", fontsize=9)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", alpha=0.4)
    ax.invert_yaxis()


def plot_all(m: pd.DataFrame, rf: float, caption: str, out: Path) -> list[Path]:
    _style()
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    n = len(m)
    h = max(4, 0.45 * n + 2)

    d = m.sort_values("annual_vol")
    fig, ax = plt.subplots(figsize=(10, h))
    _barh(ax, d["ticker"].map(_short), d["annual_vol"] * 100, BLUE, "{:.1f}%",
          "Annualized Volatility", "Volatility (%)")
    _caption(fig, caption)
    paths.append(_save(fig, out, "volatility_comparison.png"))

    d = m.sort_values("sharpe", ascending=False)
    fig, ax = plt.subplots(figsize=(10, h))
    _barh(ax, d["ticker"].map(_short), d["sharpe"],
          [BLUE if s >= 0 else RED for s in d["sharpe"]], "{:.2f}",
          f"Sharpe Ratio (rf = {rf:.0%})", "Sharpe ratio")
    ax.axvline(0, color="#222", linewidth=0.8)
    _caption(fig, caption)
    paths.append(_save(fig, out, "sharpe_ratio.png"))

    fig, ax = plt.subplots(figsize=(10, 7))
    sc = ax.scatter(m["annual_vol"] * 100, m["annual_return"] * 100, c=m["sharpe"],
                    cmap="RdYlBu", s=220, edgecolor=BLUE, linewidth=1.2)
    for _, r in m.iterrows():
        ax.annotate(_short(r["ticker"]), (r["annual_vol"] * 100, r["annual_return"] * 100),
                    xytext=(8, 5), textcoords="offset points", fontsize=9, fontweight="bold")
    ax.axhline(rf * 100, color=RED, linestyle="--", linewidth=1, label=f"Risk-free ({rf:.0%})")
    ax.set_xlabel("Annualized volatility (%)")
    ax.set_ylabel("Annualized return (%)")
    ax.set_title("Risk-Return Profile")
    ax.grid(alpha=0.4)
    ax.legend(loc="best")
    plt.colorbar(sc, ax=ax).set_label("Sharpe ratio")
    _caption(fig, caption)
    paths.append(_save(fig, out, "risk_return.png"))

    d = m.sort_values("max_drawdown")
    fig, ax = plt.subplots(figsize=(10, h))
    _barh(ax, d["ticker"].map(_short), d["max_drawdown"] * 100, RED, "{:.1f}%",
          "Maximum Drawdown", "Drawdown (%)")
    _caption(fig, caption)
    paths.append(_save(fig, out, "drawdown.png"))

    fig, axes = plt.subplots(1, 2, figsize=(16, h), gridspec_kw={"width_ratios": [1, 1.2]})
    d = m.sort_values("annual_vol")
    _barh(axes[0], d["ticker"].map(_short), d["annual_vol"] * 100, BLUE, "{:.1f}%",
          "Annualized Volatility", "Volatility (%)")
    table = m.set_index(m["ticker"].map(_short))[
        ["annual_return", "annual_vol", "sharpe", "max_drawdown", "risk_tier"]].copy()
    for c in ["annual_return", "annual_vol", "max_drawdown"]:
        table[c] *= 100
    table.columns = ["Return %", "Vol %", "Sharpe", "Max DD %", "Tier"]
    # Colour each column on its own scale, oriented so red = riskier / worse.
    risk = table.copy()
    for c in ["Return %", "Sharpe", "Max DD %"]:
        risk[c] = -risk[c]
    span = (risk.max() - risk.min()).replace(0, 1)
    shade = (risk - risk.min()) / span
    labels = table.copy().astype(object)
    for c in ["Return %", "Vol %", "Max DD %"]:
        labels[c] = table[c].map("{:.1f}".format)
    labels["Sharpe"] = table["Sharpe"].map("{:.2f}".format)
    labels["Tier"] = table["Tier"].astype(int).astype(str)
    sns.heatmap(shade, annot=labels.values, fmt="", cmap="RdYlBu_r", ax=axes[1], cbar=False,
                linewidths=0.5, linecolor="white", vmin=0, vmax=1)
    axes[1].set_title("Risk Tiering Matrix")
    axes[1].set_ylabel("")
    fig.suptitle("BIST Volatility Dashboard", fontsize=15, fontweight="bold")
    _caption(fig, caption)
    paths.append(_save(fig, out, "dashboard.png"))
    return paths
