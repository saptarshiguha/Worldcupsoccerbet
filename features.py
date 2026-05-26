"""Load cached candles into tidy pandas frames.

Outputs (returned by load_all):
  wc_prices    : DataFrame, index=date, columns=fifa_code, values=close price
  wc_volume    : DataFrame, same shape, values=daily volume
  games        : list of GameSeries dicts:
      {
        'event_ticker', 'title', 'teams' (sorted list of FIFA codes),
        'focal_team'  : the focal team in this match,
        'opponent'    : the non-focal, non-TIE team,
        'prices'      : DataFrame, index=date, cols={focal, opponent, 'TIE'}
        'volumes'     : DataFrame, same shape
      }
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

from fetch import (
    BASE, CACHE, FOCAL, WC_SERIES, GAME_SERIES, FIFA_TO_ISO, ISO_TO_FIFA,
)


def _candle_close(c: dict) -> Optional[float]:
    """Return prevailing close price in dollars (0..1).

    Priority: traded close, then carried-over previous, then bid/ask mid.
    On no-trade days only `previous_dollars` is set, which is the right
    "what does the market think today" answer.
    """
    p = c.get("price", {})
    for key in ("close_dollars", "previous_dollars", "mean_dollars"):
        v = p.get(key)
        if v is not None:
            try:
                return float(v)
            except (ValueError, TypeError):
                pass
    # bid/ask mid as last resort
    try:
        ask = float(c.get("yes_ask", {}).get("close_dollars"))
        bid = float(c.get("yes_bid", {}).get("close_dollars"))
        return (ask + bid) / 2.0
    except (ValueError, TypeError):
        return None


def _candle_volume(c: dict) -> float:
    v = c.get("volume_fp")
    try:
        return float(v) if v is not None else 0.0
    except (ValueError, TypeError):
        return 0.0


def _load_candles(series_ticker: str, market_ticker: str, period_interval: int = 1440) -> list[dict]:
    """Read all cached candle files for this market and merge."""
    path = f"/series/{series_ticker}/markets/{market_ticker}/candlesticks"
    key_prefix = path + "?"
    kind = CACHE / f"candles_{period_interval}m"
    all_candles: list[dict] = []
    if not kind.exists():
        return all_candles
    for p in kind.iterdir():
        # filename is `safe__hash.json` where safe is from the URL key.
        # We match on URL path inside the file by content rather than filename.
        try:
            d = json.loads(p.read_text())
        except Exception:
            continue
        if not isinstance(d, dict) or "candlesticks" not in d:
            continue
        candles = d["candlesticks"]
        if not candles:
            continue
        # Need to check if these candles are for our market. The cache doesn't
        # store the URL inside the json, so we re-derive from filename.
        # safe-prefix in filename comes from cache key derived from path + sorted params.
        # We embed market_ticker in the path so it shows up in the filename.
        if market_ticker not in p.name:
            continue
        all_candles.extend(candles)
    # dedupe and sort
    seen = set()
    uniq = []
    for c in all_candles:
        k = c.get("end_period_ts")
        if k in seen:
            continue
        seen.add(k)
        uniq.append(c)
    uniq.sort(key=lambda x: x.get("end_period_ts", 0))
    return uniq


def _series_from_candles(candles: list[dict]) -> pd.DataFrame:
    rows = []
    for c in candles:
        ts = c.get("end_period_ts")
        if ts is None:
            continue
        d = datetime.fromtimestamp(ts, tz=timezone.utc).date()
        close = _candle_close(c)
        vol = _candle_volume(c)
        rows.append({"date": d, "close": close, "volume": vol})
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.dropna(subset=["close"]).drop_duplicates("date", keep="last")
    df = df.sort_values("date").set_index("date")
    return df


def load_wc_prices() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (prices, volumes) frames indexed by date, columns are FIFA codes."""
    manifest = json.loads((CACHE / "manifest.json").read_text())
    prices, volumes = {}, {}
    for m in manifest["tournament"]["markets"]:
        candles = _load_candles(WC_SERIES, m["ticker"])
        df = _series_from_candles(candles)
        if df.empty:
            continue
        prices[m["team"]] = df["close"]
        volumes[m["team"]] = df["volume"]
    P = pd.DataFrame(prices).sort_index()
    V = pd.DataFrame(volumes).sort_index()
    return P, V


def load_games() -> list[dict]:
    manifest = json.loads((CACHE / "manifest.json").read_text())
    out = []
    for g in manifest["games"]:
        teams = g["teams"]
        focal_team = next((t for t in teams if t in FOCAL), None)
        if focal_team is None:
            continue
        opp = next((t for t in teams if t != focal_team and t != "TIE"), None)
        prices, volumes = {}, {}
        for m in g["markets"]:
            candles = _load_candles(GAME_SERIES, m["ticker"])
            df = _series_from_candles(candles)
            if df.empty:
                continue
            prices[m["team"]] = df["close"]
            volumes[m["team"]] = df["volume"]
        if not prices:
            continue
        P = pd.DataFrame(prices).sort_index()
        V = pd.DataFrame(volumes).sort_index()
        out.append({
            "event_ticker": g["event_ticker"],
            "title": g["title"],
            "teams": teams,
            "focal_team": focal_team,
            "opponent": opp,
            "prices": P,
            "volumes": V,
        })
    return out


def load_all():
    P, V = load_wc_prices()
    games = load_games()
    return {"wc_prices": P, "wc_volume": V, "games": games}


if __name__ == "__main__":
    d = load_all()
    print("WC prices:", d["wc_prices"].shape)
    print(d["wc_prices"].tail(3))
    print()
    print(f"games: {len(d['games'])}")
    for g in d["games"]:
        print(f"  {g['event_ticker']} {g['focal_team']} vs {g['opponent']}: prices={d['games'][0]['prices'].shape}")
