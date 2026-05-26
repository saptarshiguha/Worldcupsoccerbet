"""Answer the user's questions from market price series.

Q1. Has each focal team always been favorite in every game it played?
Q2. Have per-game odds kept rising, or steady (controlling for opponent)?
Q3. Is a country trending? (tournament-winner price slope)
Q4. Who is each focal team's closest competitor by these metrics?

Run:  python3 analyze.py
Writes: results/*.csv  (numeric tables)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from features import load_all
from fetch import FOCAL

RESULTS = Path(__file__).parent / "results"
RESULTS.mkdir(exist_ok=True)


def _slope_per_day(s: pd.Series) -> float:
    s = s.dropna()
    if len(s) < 5:
        return np.nan
    t = pd.to_datetime(s.index)
    x = ((t - t[0]).days).astype(float).values
    return float(np.polyfit(x, s.values, 1)[0])


# ---------------- Q1: favorite check ----------------

def q1_favorite(games: list[dict]) -> pd.DataFrame:
    rows = []
    for g in games:
        P = g["prices"].dropna()
        if P.empty:
            continue
        f, o = g["focal_team"], g["opponent"]
        if f not in P.columns or o not in P.columns or "TIE" not in P.columns:
            continue
        # focal is top market on a given day if its price > both alternatives
        top_vs_opp = P[f] > P[o]
        top_vs_tie = P[f] > P["TIE"]
        favorite = top_vs_opp & top_vs_tie
        # also: focal is above 50% (strict favorite to win outright)
        above_50 = P[f] > 0.5
        rows.append({
            "event": g["event_ticker"],
            "focal": f,
            "opponent": o,
            "n_days": int(len(P)),
            "days_favorite": int(favorite.sum()),
            "pct_days_favorite": round(100.0 * favorite.mean(), 1),
            "days_above_50": int(above_50.sum()),
            "pct_days_above_50": round(100.0 * above_50.mean(), 1),
            "min_focal": round(float(P[f].min()), 3),
            "mean_focal": round(float(P[f].mean()), 3),
            "max_focal": round(float(P[f].max()), 3),
            "today_focal": round(float(P[f].iloc[-1]), 3),
            "today_opp": round(float(P[o].iloc[-1]), 3),
            "today_tie": round(float(P["TIE"].iloc[-1]), 3),
        })
    return pd.DataFrame(rows).sort_values(["focal", "event"])


# ---------------- Q2: per-game trend ----------------

def q2_per_game_trend(games: list[dict]) -> pd.DataFrame:
    rows = []
    for g in games:
        P = g["prices"].dropna()
        if len(P) < 10:
            rows.append({
                "event": g["event_ticker"], "focal": g["focal_team"],
                "opponent": g["opponent"], "n_days": len(P),
                "slope_focal_pp_per_day": np.nan,
                "slope_spread_pp_per_day": np.nan,
                "note": "insufficient history",
            })
            continue
        f, o = g["focal_team"], g["opponent"]
        slope_focal = _slope_per_day(P[f])
        slope_spread = _slope_per_day(P[f] - P[o])
        # also report the first/last as a sanity check
        rows.append({
            "event": g["event_ticker"],
            "focal": f,
            "opponent": o,
            "n_days": int(len(P)),
            "first_focal": round(float(P[f].iloc[0]), 3),
            "last_focal": round(float(P[f].iloc[-1]), 3),
            "slope_focal_pp_per_day": round(slope_focal * 100, 4),  # in percentage points
            "first_spread": round(float((P[f] - P[o]).iloc[0]), 3),
            "last_spread": round(float((P[f] - P[o]).iloc[-1]), 3),
            "slope_spread_pp_per_day": round(slope_spread * 100, 4),
        })
    return pd.DataFrame(rows).sort_values(["focal", "event"])


# ---------------- Q3: tournament-winner trend ----------------

def q3_wc_trend(wc_prices: pd.DataFrame, teams: list[str],
                windows=(30, 60, 90, 180)) -> pd.DataFrame:
    rows = []
    for t in teams:
        if t not in wc_prices.columns:
            continue
        s = wc_prices[t].dropna()
        for w in windows:
            tail = s.tail(w)
            if len(tail) < 5:
                continue
            slope = _slope_per_day(tail)
            rows.append({
                "team": t,
                "window_days": w,
                "level_start": round(float(tail.iloc[0]), 3),
                "level_today": round(float(tail.iloc[-1]), 3),
                "change_pp": round((float(tail.iloc[-1]) - float(tail.iloc[0])) * 100, 2),
                "slope_pp_per_day": round(slope * 100, 4),
            })
    return pd.DataFrame(rows)


# ---------------- Q4: closest competitor ----------------

def q4_closest(wc_prices: pd.DataFrame, focal: str, lookback: int = 90) -> pd.DataFrame:
    df = wc_prices.tail(lookback).copy()
    df = df.dropna(axis=1, thresh=int(0.8 * len(df)))  # keep cols with >=80% data
    if focal not in df.columns:
        return pd.DataFrame()
    base = df[focal]
    rows = []
    base_d = base.diff().dropna()
    for col in df.columns:
        if col == focal:
            continue
        other = df[col]
        # corr of levels
        corr_level = base.corr(other)
        # corr of daily changes (less spurious than levels for stationary trend similarity)
        other_d = other.diff().dropna()
        idx = base_d.index.intersection(other_d.index)
        corr_change = base_d.loc[idx].corr(other_d.loc[idx]) if len(idx) > 5 else np.nan
        # current gap in level
        gap_today = float(base.iloc[-1] - other.iloc[-1])
        rows.append({
            "team": col,
            "level_today": round(float(other.iloc[-1]), 3),
            "gap_today_pp": round(gap_today * 100, 2),
            "corr_change_90d": round(corr_change, 3) if not np.isnan(corr_change) else None,
            "corr_level_90d": round(corr_level, 3) if not np.isnan(corr_level) else None,
        })
    df_out = pd.DataFrame(rows)
    # composite "closeness": small abs(gap) AND high corr_change
    df_out["closeness_score"] = (
        (1 - df_out["gap_today_pp"].abs() / 30.0).clip(lower=0)  # 30pp gap = 0 weight
        * (df_out["corr_change_90d"].fillna(0).clip(lower=0))
    ).round(3)
    return df_out.sort_values("closeness_score", ascending=False)


# ---------------- main ----------------

def main():
    data = load_all()
    wc = data["wc_prices"]
    games = data["games"]

    print("=== Q1: Favorite check per game ===")
    q1 = q1_favorite(games)
    print(q1.to_string(index=False))
    q1.to_csv(RESULTS / "q1_favorite.csv", index=False)

    print("\n=== Q2: Per-game trends ===")
    q2 = q2_per_game_trend(games)
    print(q2.to_string(index=False))
    q2.to_csv(RESULTS / "q2_per_game_trend.csv", index=False)

    print("\n=== Q3: Tournament-winner trend (focal + comparison) ===")
    all_teams = list(wc.columns)
    q3 = q3_wc_trend(wc, all_teams)
    print(q3.to_string(index=False))
    q3.to_csv(RESULTS / "q3_wc_trend.csv", index=False)

    print("\n=== Q4: Closest competitor (90d change correlation) ===")
    closest_summary = {}
    for f in FOCAL:
        print(f"\n  -- {f} --")
        q4 = q4_closest(wc, f, lookback=90)
        print(q4.head(10).to_string(index=False))
        q4.to_csv(RESULTS / f"q4_closest_{f}.csv", index=False)
        if not q4.empty:
            top = q4.iloc[0]
            closest_summary[f] = top["team"]
    (RESULTS / "q4_summary.json").write_text(json.dumps(closest_summary, indent=2))

    print("\nResults written to results/")


if __name__ == "__main__":
    main()
