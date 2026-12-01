"""Chart-ready tables for the dashboard.

Reads the cleaned CSVs written by src/02_clean_merge.py and builds the small
tables each chart needs. No plotting happens here, so these functions can be
tested with plain pandas.
"""
from pathlib import Path

import numpy as np
import pandas as pd

CLEAN = Path(__file__).parent / "data" / "clean"

FIRST_SEASON = 1980        # the 3-point line arrived in 1979-80
LAST_SEASON = 2026         # the last completed season in the data
LAST_STAR_SEASON = 2025    # the awards file stops here

# Radar chart: label, column, and whether a LOWER value is better.
RADAR_METRICS = [
    ("Scoring", "pts_per36", False),
    ("Efficiency", "ts_percent", False),
    ("Playmaking", "ast_per36", False),
    ("Rebounding", "trb_per36", False),
    ("Steals + blocks", "stocks_per36", False),
    ("3-point volume", "x3pa_per36", False),
    ("Ball security", "tov_rate", True),
]


def load():
    """Read the four cleaned tables."""
    teams = pd.read_csv(CLEAN / "team_seasons.csv")
    league = pd.read_csv(CLEAN / "league_seasons.csv")
    players = pd.read_csv(CLEAN / "player_seasons.csv")
    stars = pd.read_csv(CLEAN / "all_nba_stars.csv")
    return teams, league, players, stars


def league_table(league, teams, players):
    """League averages per season, plus league-wide 2-point and 3-point percentages
    and the points each kind of shot is worth (pps2, pps3).

    Percentages come from summing every player's makes and attempts, so they are
    exact league totals rather than averages of team percentages.
    """
    shots = players.groupby("season")[["x2p", "x2pa", "x3p", "x3pa"]].sum()
    shots["league_x3p_percent"] = shots["x3p"] / shots["x3pa"].replace(0, np.nan)
    shots["league_x2p_percent"] = shots["x2p"] / shots["x2pa"].replace(0, np.nan)
    shots["pps3"] = 3 * shots["league_x3p_percent"]
    shots["pps2"] = 2 * shots["league_x2p_percent"]
    keep = ["league_x3p_percent", "league_x2p_percent", "pps3", "pps2"]
    return league.merge(shots[keep], left_on="season", right_index=True, how="left")


def short_seasons(teams):
    """Seasons shortened by a lockout or the pandemic."""
    return sorted(int(s) for s in teams.loc[teams["short_season"], "season"].unique())


def franchise_options(teams):
    """(name, id) pairs for the franchise dropdown, using each franchise's current name.

    Only franchises with 3-point data (1980 on) are listed, since the chart that uses
    this menu has nothing to show for teams that folded earlier.
    """
    names = teams.loc[teams["x3p_ar"].notna(), ["franchise_id", "franchise_name"]].drop_duplicates().sort_values("franchise_name")
    return [{"label": row.franchise_name, "value": row.franchise_id} for row in names.itertuples()]


def three_point_spread(teams):
    """Per season: the average, spread, lowest and highest team 3-point attempt rate."""
    data = teams[teams["x3p_ar"].notna()]
    spread = data.groupby("season")["x3p_ar"].agg(
        mean="mean", std="std", low="min", high="max").reset_index()
    spread["decade"] = (spread["season"] // 10) * 10
    return spread


def top_two_stars(stars, league):
    """All-NBA first and second team selections with their season stats.

    The third team only exists from 1989, so eras are compared using two teams.
    ts_vs_league is the star's true shooting minus the league's that season, which
    removes the league-wide rise in shooting from the comparison.
    """
    top = stars[stars["in_top_two_teams"] & stars["games_pct"].notna()].copy()
    league_ts = league.set_index("season")["ts_percent"]
    top["ts_vs_league"] = top["ts_percent"] - top["season"].map(league_ts)
    top["decade_label"] = (top["decade"].astype(int).astype(str)) + "s"
    return top


def decade_summary(league, teams, stars):
    """Decade averages used in the written takeaways."""
    lg = league[league["season"] >= FIRST_SEASON].groupby("decade")[
        ["o_rtg", "pace", "x3p_ar", "e_fg_percent", "ts_percent", "tov_percent",
         "league_ft_percent", "league_x3p_percent", "pps3", "pps2"]].mean()
    spread = three_point_spread(teams)
    sp = spread[spread["season"] >= FIRST_SEASON].groupby("decade")[["std", "low", "high"]].mean()
    top = top_two_stars(stars, league)
    st = top[top["season"] >= FIRST_SEASON].groupby("decade")[
        ["games_pct", "ts_percent", "ts_vs_league", "pts_per36", "mpg"]].mean()
    return lg, sp, st


def relative_defense(teams):
    """Each team's defense measured against its own season's league average.

    League-average defensive rating always equals league-average offensive rating
    (every point scored is a point allowed), so raw defensive ratings cannot be
    compared across eras. def_vs_league is points per 100 possessions better than
    that season's average: positive means a better-than-average defense.
    """
    data = teams[(teams["season"] >= FIRST_SEASON) & teams["d_rtg"].notna()].copy()
    data["def_vs_league"] = data.groupby("season")["d_rtg"].transform("mean") - data["d_rtg"]
    data["stocks_per_100"] = data["stl_per_100_poss"] + data["blk_per_100_poss"]
    return data


def defense_summary(rel):
    """Decade averages of per-season defense measures, for the claim 1 text.

    spread:     how far apart team defenses are (standard deviation)
    best:       how much better than average the season's best defense was
    corr_win:   correlation between defense vs league and winning percentage
    stocks:     steals plus blocks per 100 possessions (league average)
    opp_tov:    turnovers forced per 100 plays (league average)
    """
    per_season = rel.groupby("season").agg(
        spread=("def_vs_league", "std"), best=("def_vs_league", "max"),
        stocks=("stocks_per_100", "mean"), opp_tov=("opp_tov_percent", "mean"))
    per_season["corr_win"] = [g["def_vs_league"].corr(g["win_pct"]) for _, g in rel.groupby("season")]
    per_season["decade"] = (per_season.index // 10) * 10
    return per_season.groupby("decade").mean()


def scoring_mix(teams):
    """Per season: league-average points per 100 possessions from free throws, twos and threes,
    plus the foul and free throw rates used in the claim 5 text.

    Values are means over teams, so every team counts equally in every season.
    """
    data = teams[teams["season"] >= FIRST_SEASON].assign(
        pts_ft=teams["ft_per_100_poss"],
        pts_2=2 * teams["x2p_per_100_poss"],
        pts_3=3 * teams["x3p_per_100_poss"])
    mix = data.groupby("season")[["pts_ft", "pts_2", "pts_3", "pts_per_100_poss", "f_tr",
                                  "fta_per_100_poss", "pf_per_100_poss"]].mean().reset_index()
    mix["ft_share"] = mix["pts_ft"] / mix["pts_per_100_poss"]
    mix["decade"] = (mix["season"] // 10) * 10
    return mix


def foul_drawing(players, stars, min_minutes=1000):
    """Free throw attempts per field goal attempt for every player-season with enough minutes.

    all_nba marks All-NBA first and second team seasons, the same star definition as claim 3.
    """
    data = players[(players["season"] >= FIRST_SEASON) & (players["mp"] >= min_minutes)
                   & (players["fga"] > 0)].copy()
    data["ft_rate"] = data["fta"] / data["fga"]
    data["fta_per36"] = data["fta"] / data["mp"] * 36
    top = stars[stars["in_top_two_teams"]]
    picked = set(zip(top["player_id"], top["season"]))
    data["all_nba"] = [(pid, season) in picked for pid, season in zip(data["player_id"], data["season"])]
    data["decade"] = (data["season"] // 10) * 10
    return data


def free_throw_summary(mix, drawing):
    """Decade averages for the claim 5 text: league rates and All-NBA stars."""
    league = mix.groupby("decade")[["f_tr", "pf_per_100_poss", "ft_share"]].mean()
    stars = drawing[drawing["all_nba"]].groupby("decade")[["ft_rate", "fta_per36"]].mean()
    league["star_ft_rate"] = stars["ft_rate"]
    league["star_fta_per36"] = stars["fta_per36"]
    return league


def radar_table(players, stars):
    """Percentile of each All-NBA star within their own season, for the radar chart.

    A percentile compares a player with his peers that year, so players from
    different eras can be put side by side without the era's style dominating.
    """
    data = players[players["qualified"] & (players["season"] >= FIRST_SEASON)].copy()
    data["stocks_per36"] = data["stl_per36"] + data["blk_per36"]
    for label, column, lower_is_better in RADAR_METRICS:
        pct = data.groupby("season")[column].rank(pct=True)
        data[f"pct_{column}"] = 1 - pct if lower_is_better else pct

    keep = stars[stars["in_top_two_teams"] & (stars["season"] >= FIRST_SEASON)][["season", "player_id", "player"]]
    table = keep.merge(data, on=["season", "player_id"], how="inner", suffixes=("", "_p"))
    table["label"] = table["player"] + " (" + table["season"].astype(str) + ")"
    table["key"] = table["player_id"] + "|" + table["season"].astype(str)
    return table.sort_values(["season", "player"], ascending=[False, True])


def explorer_table(players, stars, lo, hi):
    """Player-seasons in a season range, for the sortable table and linked scatter."""
    data = players[(players["season"] >= lo) & (players["season"] <= hi) & (players["mp"] >= 1000)].copy()
    picked = set(zip(stars["player_id"], stars["season"]))
    data["all_nba"] = [(pid, season) in picked for pid, season in zip(data["player_id"], data["season"])]
    data = data.sort_values("pts_per36", ascending=False, kind="mergesort").reset_index(drop=True)
    data["row_id"] = data.index
    return data
