# World Cup 2026 — Kalshi market analysis

Snapshot date: **2026-05-25** (16 days before kickoff on June 11)
Focal teams: France, Spain, Germany, England
Data: Kalshi public API. Two series:
- `KXMENWORLDCUP-26` — tournament winner (one market per nation, daily candles, ~375 days)
- `KXWCGAME` — per-game group-stage match markets (daily candles, ~100 days each)

No matches have been played; this is all pre-tournament market pricing.

---

## Top line

| Team | P(win WC) today | Today's rank | 60-day change | 180-day change |
|------|-----------------|--------------|---------------|----------------|
| France | **17.5%** | 1 | **+5.5 pp** | +3.5 pp |
| Spain  | 16.8% | 2 | -0.2 pp | -1.2 pp |
| England | 11.1% | 4 | -0.9 pp | -1.9 pp |
| Germany | 5.1%  | 11 | -0.9 pp | -1.9 pp |

For context: Brazil 9.5%, Portugal 10.1%, Argentina 9.1%, Netherlands 3.4%. Italy is at ~0% — its market closed on 2026-04-01 after Italy failed to qualify. **France is the consensus favorite**, narrowly edging Spain, both well clear of the next tier.

## Q1 — Has each focal team always been favorite in every game it played?

"Played" = priced in markets so far (no game has actually kicked off yet). For each focal team's three group games, we measured: on what fraction of pre-game trading days was the focal team's market the highest of {focal, opponent, tie}?

![](figures/3_favorite_check.png)

| Team | vs (weakest opp) | vs (mid opp) | vs (toughest opp) |
|------|-------------------|---------------|----------------------|
| France  | SEN — favorite 100% / >50% 100% | IRQ — 100% / 100% (3d only) | NOR — favorite **90%**, >50% only **65%** |
| Spain   | CPV — 100% / 100% | KSA — 100% / 92% | URU — favorite only **38%**, >50% only **75%** |
| Germany | CUW — 100% / 100% | CIV — 92% / 92% | ECU — 89% / 88% |
| England | CRO — 100% / 100% | GHA — 96% / 95% | PAN — 95% / 95% |

Direct answers:
- **France** has been the favorite on essentially every day in all three of its games, but vs Norway the market has *not* always priced France above 50% — only 65% of days. Currently FRA-NOR sits at 62/18/41 (FRA win / NOR win / draw).
- **Spain** has been priced *below* Uruguay more than half the time in their head-to-head market — only 38% of days as the favorite. Spain-Uruguay is a coin flip.
- **Germany** has been favorite in all games, but for the toughest two (Côte d'Ivoire, Ecuador) only ~90% of days — early pricing was more uncertain.
- **England** is the most consistently-priced favorite, ≥95% on all three games.

So: **not "always favorite in every game" for any of the four.** France is the closest, with one wobble vs Norway. Spain has a genuine 50/50 game vs Uruguay.

## Q2 — Have the odds kept rising? Or steady (controlling for opponent)?

![](figures/2_per_game_prices.png)

The key insight: per-game prices have *not* moved uniformly across the three games of any team. The control-for-opponent question is best read off the chart by looking at slope-of-each-line within a team's panel.

Per-game trend (slope of focal-team price in percentage-points per day, across the full ~100-day window):

| Team | vs weakest | vs mid | vs toughest |
|------|------------|--------|-------------|
| France  | SEN  +0.02 pp/d (flat) | IRQ — n/a (3d) | NOR **+0.16 pp/d** ↑ (rose 44%→62%) |
| Spain   | CPV  +0.01 pp/d (flat) | KSA **+0.19 pp/d** ↑ (44%→88%) | URU +0.03 pp/d (44%→62%) |
| Germany | CUW  +0.01 pp/d (flat) | CIV **+0.05 pp/d** ↑ | ECU **+0.07 pp/d** ↑ |
| England | CRO ~flat at 54% | GHA flat at 73% | PAN +0.04 pp/d (mild ↑) |

Pattern: prices vs *weak* opponents (CPV, CUW, SEN) have been **steady** near the ceiling (~70-95%). Prices vs *strong* opponents (NOR, URU, KSA-as-mid) **rose substantially**, by 15-44 percentage points. In every focal team's case the rise is concentrated in their tough match.

So controlling for opponent:
- **France's odds against Senegal have stayed steady ~70%.**
- **France's odds against Norway have steadily risen from a coin-flip seed to 62%.** That is the dominant FRA-direction story, and matches the +5.5pp move on the tournament-winner market — both consistent with "the market has grown more confident in France over the last 2-3 months."
- **Spain has *not* trended on its WC-winner price**, but its KSA per-game market re-priced dramatically (44%→88%) once the early uncertainty resolved. This is initial-seed price discovery, not a fundamental shift.

A useful diagnostic, slope of the **(focal − opponent) spread**:

| Game | Initial spread | Today spread | Spread slope |
|------|----------------|--------------|--------------|
| FRA vs NOR | +0.00 | +0.44 | **+0.29 pp/d** ↑↑ |
| FRA vs SEN | +0.60 | +0.58 | flat |
| ESP vs URU | +0.00 | +0.20 | +0.33 pp/d ↑ |
| ESP vs KSA | +0.00 | +0.82 | +1.06 pp/d ↑↑↑ |
| GER vs ECU | +0.00 | +0.46 | +0.16 pp/d ↑ |
| GER vs CIV | +0.00 | +0.46 | +0.33 pp/d ↑ |

## Q3 — Is a country trending?

![](figures/4_trend_summary.png)
![](figures/1_tournament_trend.png)

| Team | 30d | 60d | 90d | 180d | Verdict |
|------|-----|-----|-----|------|---------|
| **France** | flat | **+5.5 pp** | **+5.5 pp** | +3.5 pp | **Strongly trending up.** The bulk of the rise happened in early April (around 2026-04-05). Has since plateaued at ~17.5%. |
| Spain   | flat | flat | -1.2 pp | -1.2 pp | Steady. Has been the market leader for most of the year; just got passed by France. |
| England | -0.5 | -0.9 | -0.9 | -1.9 | Mild downtrend, gradual. |
| Germany | -0.6 | -0.9 | -0.9 | -1.9 | Mild downtrend; dropped from ~14% a year ago to 5% today — long-term down, near-term stable. |
| (Portugal) | +2.1 | +1.1 | +1.1 | +0.1 | Trending up, now 4th-most-likely in this set. |

The single most striking trend in this data is **France's April 2026 step-change**: a jump from ~13% to ~18% over about a week, then plateau. That move accounts for nearly all of France's 60-day change.

## Q4 — Who is each focal team's closest competitor?

Two senses of "closest": **closest in price level today**, and **most similar in how the price has moved** (correlation of daily changes over 90 days).

![](figures/5_similarity_heatmap.png)

| Focal | Closest in level | Closest in trajectory (90d Δ corr) |
|-------|------------------|------------------------------------|
| France  | Spain (0.7 pp gap) | **Germany** (corr 0.12) — though *all* correlations to FRA are weak ~0.0-0.12 |
| Spain   | France | Brazil (0.26), USA (0.37), England (0.22) |
| Germany | Brazil (4.4 pp) | **Argentina** (0.26), Netherlands (0.19), England (0.21) |
| England | Spain (5.7 pp), Portugal (1.0 pp) | **USA** (0.27), Spain (0.22), Germany (0.21) |

Reading the heatmap:
- The **focal-team block** (top-left 4x4) shows weak correlations among the four. France in particular has near-zero correlation with all the others — it moved on its own.
- ESP-ENG-GER show modest positive correlation with each other (~0.2) — these three drift together more than France does.
- **France's move was idiosyncratic**: the +5.5 pp jump in April did *not* come at the expense of Spain or England (their correlations to France in changes are 0.01 and 0.05). It came at the expense of the "rest of the field" — Portugal, Brazil, etc.

### So who is France's closest competitor?

It depends what you mean:
- **By current price**, Spain (16.8% vs 17.5%) — they're a hair's breadth apart at the top of the board, and have been alternating leadership for the past two months.
- **By how the market has moved**, no one — France's trajectory is uncorrelated with the rest. The market re-rated France on its own.

The honest single-name answer: **Spain**. Same tier, same fanbase of buyers, same recent passing back-and-forth at the top of the market. But the recent action says France's narrative is independent of Spain's.

## Open questions / caveats

1. We do not have *intraday* data — these are daily candles. Hourly granularity would let us see whether moves cluster around specific events (squad announcement, friendly results) or are gradual.
2. Per-game markets opened later (most around 2026-02-05) than the WC-winner market (May 2025). Each per-game series is ~100 days; this is informative but not deep.
3. The big France move in April lines up roughly with the resolution of squad-list and friendly results — but we have no event-aligned data to confirm.
4. All markets are still pre-tournament; no settled outcomes. Statements about "favorite" mean *market-implied favorite*, not actual results.

## Files

- `figures/1_tournament_trend.png` — yearlong WC-winner price chart
- `figures/2_per_game_prices.png` — per-team per-game grid
- `figures/3_favorite_check.png` — % of days as favorite in each focal game
- `figures/4_trend_summary.png` — recent-window change in WC-winner price
- `figures/5_similarity_heatmap.png` — 90-day correlation of daily price changes
- `results/*.csv` — numeric tables behind every chart

To regenerate from scratch: `python3 fetch.py && python3 analyze.py && python3 plots.py`
