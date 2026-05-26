"""Fetch Kalshi market data for World Cup analysis.

Two series matter:
  KXMENWORLDCUP - tournament winner (one event 'KXMENWORLDCUP-26', many markets)
  KXWCGAME      - per-game (one event per upcoming WC group-stage match)

No matches have been played yet. Each market has daily candles from
market-open through today (typically 100-365 days).

Focal teams: FRA, ESP, GER, ENG.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Optional

import requests

BASE = "https://api.elections.kalshi.com/trade-api/v2"
CACHE = Path(__file__).parent / "cache"
CACHE.mkdir(exist_ok=True)

FOCAL = ["FRA", "ESP", "GER", "ENG"]
WC_SERIES = "KXMENWORLDCUP"
GAME_SERIES = "KXWCGAME"

# Comparison set for tournament-winner: top contenders besides the focal four.
COMPARISON_TEAMS = ["BRA", "ARG", "POR", "NED", "BEL", "CRO", "URU", "USA"]

# WC tournament-winner markets use 2-letter ISO codes, per-game uses 3-letter FIFA.
# Map FIFA -> ISO for our teams.
FIFA_TO_ISO = {
    "FRA": "FR", "ESP": "ES", "GER": "DE", "ENG": "GB",
    "BRA": "BR", "ARG": "AR", "POR": "PT", "NED": "NL",
    "BEL": "BE", "CRO": "HR", "URU": "UY", "USA": "US",
    "ITA": "IT",
}
ISO_TO_FIFA = {v: k for k, v in FIFA_TO_ISO.items()}

SESSION = requests.Session()
SESSION.headers["User-Agent"] = "wc-analysis/0.1"


def _cache_path(kind: str, key: str) -> Path:
    sub = CACHE / kind
    sub.mkdir(exist_ok=True)
    h = hashlib.sha1(key.encode()).hexdigest()[:16]
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in key)[:80]
    return sub / f"{safe}__{h}.json"


def _get(path: str, params: Optional[dict] = None, kind: str = "misc") -> dict:
    params = params or {}
    key = path + "?" + "&".join(f"{k}={v}" for k, v in sorted(params.items()))
    cp = _cache_path(kind, key)
    if cp.exists():
        return json.loads(cp.read_text())
    url = BASE + path
    for attempt in range(4):
        try:
            r = SESSION.get(url, params=params, timeout=30)
            if r.status_code == 429:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            data = r.json()
            cp.write_text(json.dumps(data))
            time.sleep(0.05)
            return data
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def fetch_events(series_ticker: str) -> list[dict]:
    out: list[dict] = []
    cursor = ""
    while True:
        params: dict = {
            "series_ticker": series_ticker,
            "limit": 200,
            "with_nested_markets": "true",
        }
        if cursor:
            params["cursor"] = cursor
        d = _get("/events", params=params, kind=f"events_{series_ticker}")
        out.extend(d.get("events", []))
        cursor = d.get("cursor", "")
        if not cursor:
            break
    return out


def fetch_candles(series_ticker: str, market_ticker: str,
                  start_ts: int, end_ts: int,
                  period_interval: int) -> list[dict]:
    """period_interval in minutes. Chunks defensively against API caps."""
    max_pts = 1000
    chunk = period_interval * 60 * max_pts
    all_candles: list[dict] = []
    t = start_ts
    while t < end_ts:
        chunk_end = min(t + chunk, end_ts)
        d = _get(
            f"/series/{series_ticker}/markets/{market_ticker}/candlesticks",
            params={
                "start_ts": t,
                "end_ts": chunk_end,
                "period_interval": period_interval,
            },
            kind=f"candles_{period_interval}m",
        )
        all_candles.extend(d.get("candlesticks", []))
        t = chunk_end + 1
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


def find_focal_games(events: list[dict]) -> list[dict]:
    """Pick events where at least one focal team has a market."""
    keep = []
    for ev in events:
        teams = set()
        for m in ev.get("markets", []):
            tail = m.get("ticker", "").split("-")[-1]
            if len(tail) == 3 and tail.isalpha() and tail != "TIE":
                teams.add(tail)
        if teams & set(FOCAL):
            ev = dict(ev)
            ev["_teams"] = sorted(teams)
            keep.append(ev)
    return keep


def fetch_all() -> dict:
    """Pull tournament-winner + focal-game candles. Writes manifest.json."""
    manifest: dict = {
        "focal": FOCAL,
        "comparison": COMPARISON_TEAMS,
        "tournament": {},
        "games": [],
    }

    now = int(time.time())
    one_year_ago = now - 400 * 86400

    # --- Tournament winner ---
    wc_events = fetch_events(WC_SERIES)
    print(f"[wc] events={len(wc_events)}")
    if not wc_events:
        raise RuntimeError("no WC events")
    wc_ev = wc_events[0]  # only one: KXMENWORLDCUP-26
    manifest["tournament"]["event_ticker"] = wc_ev.get("event_ticker")
    markets = wc_ev.get("markets", [])
    print(f"[wc] markets={len(markets)}")
    interesting_iso = {FIFA_TO_ISO[t] for t in (set(FOCAL) | set(COMPARISON_TEAMS) | {"ITA"}) if t in FIFA_TO_ISO}
    wc_market_list = []
    for m in markets:
        mt = m.get("ticker", "")
        iso = mt.split("-")[-1]
        if iso not in interesting_iso:
            continue
        fifa = ISO_TO_FIFA.get(iso, iso)
        try:
            candles = fetch_candles(WC_SERIES, mt, one_year_ago, now, period_interval=1440)
            print(f"  [wc-candles] {fifa} ({iso}): {len(candles)} daily pts")
            wc_market_list.append({"ticker": mt, "team": fifa, "iso": iso, "n_candles": len(candles)})
        except requests.HTTPError as e:
            print(f"  [wc-candles] {mt} FAIL: {e}")
    manifest["tournament"]["markets"] = wc_market_list

    # --- Per-game ---
    game_events = fetch_events(GAME_SERIES)
    print(f"[games] series events={len(game_events)}")
    focal_games = find_focal_games(game_events)
    print(f"[games] focal games={len(focal_games)}")
    for ev in focal_games:
        et = ev.get("event_ticker")
        game_meta = {
            "event_ticker": et,
            "title": ev.get("title", ""),
            "teams": ev["_teams"],
            "markets": [],
        }
        for m in ev.get("markets", []):
            mt = m.get("ticker", "")
            team = mt.split("-")[-1]
            try:
                candles = fetch_candles(GAME_SERIES, mt, one_year_ago, now, period_interval=1440)
                print(f"  [game-candles] {et} {team}: {len(candles)}")
                game_meta["markets"].append({"ticker": mt, "team": team, "n_candles": len(candles)})
            except requests.HTTPError as e:
                print(f"  [game-candles] {mt} FAIL: {e}")
        manifest["games"].append(game_meta)

    (CACHE / "manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
    print(f"[done] wrote manifest: {len(wc_market_list)} WC markets, {len(manifest['games'])} games")
    return manifest


if __name__ == "__main__":
    fetch_all()
