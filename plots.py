"""Produce PNG charts for the WC analysis."""
from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from features import load_all
from fetch import FOCAL

OUT = Path(__file__).parent / "figures"
OUT.mkdir(exist_ok=True)

FOCAL_COLORS = {"FRA": "#1f77b4", "ESP": "#d62728", "GER": "#2ca02c", "ENG": "#9467bd"}
COMPARISON_COLOR = "#888888"
plt.rcParams.update({
    "figure.dpi": 110,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "font.size": 9,
})


def _to_dt(idx):
    return pd.to_datetime(idx)


# ---------- 1) Tournament winner trend ----------

def plot_wc_trend(wc: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(11, 5.5))
    # comparison teams first (faded background)
    for col in wc.columns:
        if col in FOCAL or col == "ITA":
            continue
        s = wc[col].dropna()
        if len(s) < 10:
            continue
        ax.plot(_to_dt(s.index), s.values, color=COMPARISON_COLOR,
                alpha=0.30, lw=0.9, label="_nolegend_")
        # last-point label
        ax.text(_to_dt(s.index[-1]), s.iloc[-1], f" {col}",
                color=COMPARISON_COLOR, fontsize=7, va="center")
    # focal on top
    for f in FOCAL:
        if f not in wc.columns:
            continue
        s = wc[f].dropna()
        ax.plot(_to_dt(s.index), s.values, color=FOCAL_COLORS[f],
                lw=2.2, label=f)
        ax.text(_to_dt(s.index[-1]), s.iloc[-1], f" {f}",
                color=FOCAL_COLORS[f], fontsize=9, fontweight="bold", va="center")
    ax.set_ylabel("P(team wins 2026 WC)")
    ax.set_xlabel("date")
    ax.set_title("Tournament-winner price over the last year (focal teams in color)")
    # trim initial trading-day spike to keep the interesting range readable
    ax.set_ylim(0, 0.22)
    if not wc.empty:
        # start a bit after market open to ignore seed noise
        idx = pd.to_datetime(wc.index)
        ax.set_xlim(idx[5] if len(idx) > 5 else idx[0], idx[-1])
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "1_tournament_trend.png")
    plt.close(fig)


# ---------- 2) Per-team per-game price grid ----------

def plot_per_game(games: list[dict]):
    by_focal = {f: [] for f in FOCAL}
    for g in games:
        if g["focal_team"] in by_focal:
            by_focal[g["focal_team"]].append(g)

    fig, axes = plt.subplots(2, 2, figsize=(14, 9), sharey=True)
    axes = axes.flatten()
    palette = ["#1f77b4", "#ff7f0e", "#2ca02c"]
    for ax, focal in zip(axes, FOCAL):
        games_f = sorted(by_focal[focal], key=lambda g: g["event_ticker"])
        for i, g in enumerate(games_f):
            P = g["prices"].dropna()
            if P.empty:
                continue
            s = P[focal]
            color = palette[i % len(palette)]
            ax.plot(_to_dt(s.index), s.values, color=color, lw=2.0,
                    label=f"vs {g['opponent']}  (today {s.iloc[-1]:.0%})")
            # opponent line, light dashed
            o = g["opponent"]
            if o in P.columns:
                so = P[o]
                ax.plot(_to_dt(so.index), so.values, color=color, lw=0.8,
                        ls="--", alpha=0.40)
        ax.axhline(0.5, color="black", ls=":", lw=0.8, alpha=0.6)
        ax.set_title(f"{focal} — pre-game win probability  (solid: {focal}, dashed: opponent)")
        ax.set_ylim(0, 1)
        ax.legend(loc="lower left", fontsize=8, frameon=False)
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    fig.suptitle("Per-game pre-match prices (solid = focal team, dashed = opponent)",
                 fontsize=11, y=1.00)
    fig.tight_layout()
    fig.savefig(OUT / "2_per_game_prices.png")
    plt.close(fig)


# ---------- 3) Favorite check ----------

def plot_favorite(games: list[dict]):
    by_focal = {f: [] for f in FOCAL}
    for g in games:
        if g["focal_team"] not in by_focal:
            continue
        P = g["prices"].dropna()
        if P.empty:
            continue
        f, o = g["focal_team"], g["opponent"]
        pct_fav = 100.0 * ((P[f] > P[o]) & (P[f] > P["TIE"])).mean()
        pct_50 = 100.0 * (P[f] > 0.5).mean()
        by_focal[f].append((o, pct_fav, pct_50, len(P)))

    fig, axes = plt.subplots(1, 4, figsize=(13, 4), sharey=True)
    for ax, focal in zip(axes, FOCAL):
        rows = sorted(by_focal[focal], key=lambda r: -r[1])
        opps = [r[0] for r in rows]
        pct_fav = [r[1] for r in rows]
        pct_50 = [r[2] for r in rows]
        x = np.arange(len(opps))
        w = 0.38
        ax.bar(x - w/2, pct_fav, w, color=FOCAL_COLORS[focal],
               label="% days favorite")
        ax.bar(x + w/2, pct_50, w, color=FOCAL_COLORS[focal], alpha=0.45,
               label="% days > 50%")
        ax.set_xticks(x)
        ax.set_xticklabels([f"vs {o}" for o in opps], rotation=20)
        ax.set_title(focal)
        ax.set_ylim(0, 105)
        ax.axhline(100, color="black", lw=0.5, alpha=0.4)
        for xi, (pf, p50) in enumerate(zip(pct_fav, pct_50)):
            ax.text(xi - w/2, pf + 1.5, f"{pf:.0f}", ha="center", fontsize=7)
            ax.text(xi + w/2, p50 + 1.5, f"{p50:.0f}", ha="center", fontsize=7)
    axes[0].set_ylabel("% of days")
    axes[0].legend(loc="lower left", fontsize=7, frameon=False)
    fig.suptitle("Has the focal team always been favorite? (across all pre-game days)",
                 y=1.02)
    fig.tight_layout()
    fig.savefig(OUT / "3_favorite_check.png")
    plt.close(fig)


# ---------- 4) Trend summary ----------

def plot_trend_summary(wc: pd.DataFrame):
    teams = FOCAL
    windows = [30, 60, 90, 180]
    data = np.zeros((len(teams), len(windows)))
    for i, t in enumerate(teams):
        s = wc[t].dropna()
        for j, w in enumerate(windows):
            tail = s.tail(w)
            if len(tail) >= 5:
                data[i, j] = (tail.iloc[-1] - tail.iloc[0]) * 100  # pp change
            else:
                data[i, j] = np.nan

    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    x = np.arange(len(teams))
    w = 0.20
    colors = ["#fdae61", "#fee090", "#abd9e9", "#74add1"]
    for j, win in enumerate(windows):
        ax.bar(x + (j - 1.5) * w, data[:, j], w, label=f"{win}d", color=colors[j])
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(teams)
    ax.set_ylabel("change in P(win WC), percentage points")
    ax.set_title("Trend: change in tournament-winner price over recent windows")
    ax.legend(title="lookback", fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(OUT / "4_trend_summary.png")
    plt.close(fig)


# ---------- 5) Similarity heatmap ----------

def plot_similarity(wc: pd.DataFrame):
    # 90-day daily change correlation, all teams shown, focal teams highlighted
    df = wc.tail(90).copy()
    df = df.dropna(axis=1, thresh=int(0.8 * len(df)))
    if df.empty:
        return
    chg = df.diff().dropna()
    corr = chg.corr()
    # reorder: focal first
    cols = [c for c in FOCAL if c in corr.columns]
    cols += [c for c in corr.columns if c not in cols]
    corr = corr.loc[cols, cols]

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-0.6, vmax=0.6, aspect="auto")
    ax.set_xticks(range(len(cols)))
    ax.set_yticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=45, ha="right")
    ax.set_yticklabels(cols)
    for i in range(len(cols)):
        for j in range(len(cols)):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center",
                    fontsize=7,
                    color="white" if abs(v) > 0.35 else "black")
    # box the focal x focal block
    n_focal = sum(1 for c in cols if c in FOCAL)
    ax.add_patch(plt.Rectangle((-0.5, -0.5), n_focal, n_focal,
                               fill=False, edgecolor="black", lw=2))
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="corr of daily price changes")
    ax.set_title("Tournament-winner price movement similarity (90 days)")
    fig.tight_layout()
    fig.savefig(OUT / "5_similarity_heatmap.png")
    plt.close(fig)


# ---------- main ----------

def main():
    data = load_all()
    plot_wc_trend(data["wc_prices"])
    plot_per_game(data["games"])
    plot_favorite(data["games"])
    plot_trend_summary(data["wc_prices"])
    plot_similarity(data["wc_prices"])
    print(f"figures written to {OUT}/")


if __name__ == "__main__":
    main()
