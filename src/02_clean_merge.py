"""Clean the Kaggle NBA tables and merge them with the scraped franchise table.

Inputs  (data/raw):
    Team_Summaries.csv           one row per team per season (plus league average rows)
    Team_Stats_Per_100_Poss.csv  one row per team per season, per-100-possession stats
    Player_Totals.csv            one row per player per team per season
    End_of_Season_Teams.csv      All-NBA, All-Defense and All-Rookie selections
    franchises_scraped.csv       output of 01_scrape_franchises.py

Outputs (data/clean):
    team_seasons.csv     NBA team-seasons with franchise IDs and per-100 stats
    league_seasons.csv   one row per season: league averages
    player_seasons.csv   one row per player per season (traded players de-duplicated)
    all_nba_stars.csv    All-NBA selections joined to each player's season stats
    cleaning_log.txt     what was removed or changed at each step, and why

Seasons are labeled by the year they end, so 1998 means the 1997-98 season.

Usage (from the project root):
    python src/02_clean_merge.py
    python src/02_clean_merge.py --franchises tests/fixture_franchises.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path("data/raw")
CLEAN = Path("data/clean")

# The three-point line was shortened for the 1994-95, 1995-96 and 1996-97 seasons.
SHORT_LINE_SEASONS = (1995, 1996, 1997)

# Basketball Reference abbreviates one team name that the Kaggle files spell out.
NAME_ALIASES = {"NO/Ok. City Hornets": "New Orleans/Oklahoma City Hornets"}

log_lines = []


def log(message):
    """Print a message and keep it for cleaning_log.txt."""
    print(message)
    log_lines.append(message)


def drop_unfinished_season(df, season_games):
    """Remove the newest season if it has barely started.

    The files include the in-progress season, with only a few games played.
    Its rates are far too noisy to compare with full seasons.
    """
    latest = season_games.index.max()
    if season_games[latest] < 41:
        before = len(df)
        df = df[df["season"] != latest].copy()
        log(f"Dropped in-progress season {latest} "
            f"(median {season_games[latest]:.0f} games played): {before - len(df)} rows")
    return df


def attach_franchises(teams, franchises):
    """Add the franchise ID to every team-season.

    The scraped table has no abbreviations, so the join uses the team name and
    the season: a team-season belongs to the era whose name matches and whose
    first-to-last season window contains the season. The window matters because
    a name can repeat (two different franchises were called the Baltimore Bullets).
    """
    eras = franchises.copy()
    eras["team_name"] = eras["team_name"].replace(NAME_ALIASES)
    eras = eras[eras["league"] != "ABA"]  # the Kaggle team table is NBA only

    candidates = teams[["season", "abbreviation", "team"]].merge(
        eras[["team_name", "franchise_id", "first_season", "last_season"]],
        left_on="team", right_on="team_name", how="inner")
    in_window = ((candidates["season"] >= candidates["first_season"])
                 & (candidates["season"] <= candidates["last_season"]))
    candidates = candidates[in_window]

    # Each team-season must match exactly one era.
    counts = candidates.groupby(["season", "abbreviation"]).size()
    assert (counts == 1).all(), f"team-seasons matching several eras: {counts[counts > 1]}"
    teams = teams.merge(candidates[["season", "abbreviation", "franchise_id"]],
                        on=["season", "abbreviation"], how="left", validate="one_to_one")
    missing = teams[teams["franchise_id"].isna()]
    if len(missing) > 0:
        names = sorted(missing["team"].unique())
        raise SystemExit(f"{len(missing)} team-seasons have no franchise match. Names: {names}")

    # Franchise-level columns (all-time totals) joined on the franchise ID.
    totals = franchises[["franchise_id", "franchise_name", "franchise_championships",
                         "franchise_playoff_appearances", "franchise_win_pct"]]
    totals = totals.drop_duplicates("franchise_id")
    teams = teams.merge(totals, on="franchise_id", how="left", validate="many_to_one")
    log(f"Joined franchise IDs on team name and season window: "
        f"{teams['team'].nunique()} team names -> {teams['franchise_id'].nunique()} franchises, "
        f"0 unmatched")
    return teams


def clean_teams(summaries, per100, franchises):
    """Build the team-season table and the league-average table."""
    log(f"Team_Summaries: {len(summaries)} rows, {summaries['season'].nunique()} seasons")

    # League average rows have no team abbreviation. Keep them in their own table.
    is_average = summaries["team"] == "League Average"
    league = summaries[is_average & (summaries["lg"] == "NBA")].copy()
    log(f"Split out {len(league)} NBA 'League Average' rows into their own table")
    teams = summaries[~is_average].copy()

    # Only the NBA. The ABA (1968-76) and BAA (1947-49) are different leagues.
    before = len(teams)
    teams = teams[teams["lg"] == "NBA"].copy()
    log(f"Kept NBA only: removed {before - len(teams)} ABA/BAA rows")

    # A team that folded mid-season (1954-55 Baltimore Bullets) has no record at all.
    empty = teams["w"].isna()
    for _, row in teams[empty].iterrows():
        log(f"Dropped empty row: {row['season']} {row['team']} (no wins or losses recorded)")
    teams = teams[~empty].copy()

    teams["games"] = teams["w"] + teams["l"]
    season_games = teams.groupby("season")["games"].median()
    teams = drop_unfinished_season(teams, season_games)
    league = league[league["season"].isin(teams["season"].unique())]
    season_games = teams.groupby("season")["games"].median()

    teams = attach_franchises(teams, franchises)

    # Per-100-possession stats. Available from 1974 on, so earlier seasons stay empty.
    per100 = per100[(per100["lg"] == "NBA") & per100["abbreviation"].notna()].copy()
    per100 = per100.drop(columns=["lg", "team", "playoffs", "g"])
    before = len(teams)
    teams = teams.merge(per100, on=["season", "abbreviation"], how="left", validate="one_to_one")
    assert len(teams) == before, "merge changed the row count"
    log(f"Merged per-100 stats: {teams['pts_per_100_poss'].notna().sum()} of {len(teams)} "
        f"team-seasons have them (tracking starts 1974)")

    # Derived columns
    teams["win_pct"] = teams["w"] / teams["games"]
    teams["season_games"] = teams["season"].map(season_games)
    teams["short_season"] = (teams["season"] >= 1970) & (teams["season_games"] < 80)
    teams["short_three_line"] = teams["season"].isin(SHORT_LINE_SEASONS)
    teams["decade"] = (teams["season"] // 10) * 10

    # Cross-check: the share of shots that are threes from two different sources.
    from_per100 = teams["x3pa_per_100_poss"] / teams["fga_per_100_poss"]
    gap = (from_per100 - teams["x3p_ar"]).abs().max()
    log(f"Check: three-point attempt rate from two sources differs by at most {gap:.4f}")

    short = sorted(int(s) for s in teams.loc[teams["short_season"], "season"].unique())
    log(f"Flagged shortened seasons (median under 80 games): {short}")

    return teams, league


def add_league_columns(league, players):
    """Add league free-throw percentage, which the league average rows lack."""
    ft = players.groupby("season")[["ft", "fta"]].sum()
    ft["league_ft_percent"] = ft["ft"] / ft["fta"]
    league = league.merge(ft[["league_ft_percent"]], left_on="season", right_index=True, how="left")
    league["decade"] = (league["season"] // 10) * 10
    return league


def clean_players(players, teams):
    """Keep one row per player per season and add rate columns."""
    log(f"Player_Totals: {len(players)} rows")
    before = len(players)
    players = players[players["lg"] == "NBA"].copy()
    log(f"Kept NBA only: removed {before - len(players)} ABA/BAA rows")

    # Drop the in-progress season to match the team tables.
    last_team_season = teams["season"].max()
    before = len(players)
    players = players[players["season"] <= last_team_season].copy()
    log(f"Dropped seasons after {last_team_season}: {before - len(players)} rows")

    # A traded player has one row per team plus a combined row coded '2TM', '3TM', ...
    # Keep the combined row so each player-season is counted once.
    is_total = players["team"].str.match(r"^\dTM$")
    has_total = is_total.groupby([players["season"], players["player_id"]]).transform("any")
    players["n_teams"] = players["team"].str.extract(r"^(\d)TM$")[0].astype(float).fillna(1).astype(int)
    keep = is_total | ~has_total
    log(f"Traded players: {int(is_total.sum())} combined rows found, "
        f"removed {int((~keep).sum())} single-team stint rows")
    players = players[keep].copy()
    players.loc[is_total[keep], "team"] = "multiple"

    dupes = players.duplicated(["season", "player_id"]).sum()
    assert dupes == 0, f"{dupes} duplicate player-seasons remain"
    log(f"Player-seasons after de-duplication: {len(players)} (0 duplicates)")

    # Rate columns computed from totals. Early stats were not recorded, and those
    # cells stay empty rather than being filled with an average.
    shots = players["fga"] + 0.44 * players["fta"]
    players["ts_percent"] = players["pts"] / (2 * shots)
    players["mpg"] = players["mp"] / players["g"]
    for stat in ["pts", "trb", "ast", "stl", "blk", "tov", "x3pa"]:
        players[f"{stat}_per36"] = players[stat] / players["mp"] * 36
    players["tov_rate"] = players["tov"] / (shots + players["tov"])
    players["x3pa_share"] = players["x3pa"] / players["fga"]
    players = players.replace([np.inf, -np.inf], np.nan)

    # Players with few minutes produce extreme percentages. Flag, do not delete.
    players["qualified"] = players["mp"] >= 500
    log(f"Qualified players (500+ minutes): {int(players['qualified'].sum())} of {len(players)}")

    # Share of team games played. Traded players use the league's median games.
    team_games = teams.set_index(["season", "abbreviation"])["games"]
    season_games = teams.groupby("season")["games"].median()
    lookup = pd.MultiIndex.from_arrays([players["season"], players["team"]])
    games_available = pd.Series(team_games.reindex(lookup).to_numpy(), index=players.index)
    games_available = games_available.fillna(players["season"].map(season_games))
    players["team_games"] = games_available
    players["games_pct"] = (players["g"] / players["team_games"]).clip(upper=1.0)
    players["decade"] = (players["season"] // 10) * 10
    return players


def build_stars(awards, players):
    """Join All-NBA selections to each player's season stats."""
    stars = awards[(awards["lg"] == "NBA") & (awards["type"] == "All-NBA")].copy()
    log(f"All-NBA selections (NBA, 1950-{stars['season'].max()}): {len(stars)}")

    # The third team was added in 1989, so only compare eras using the first two teams.
    stars["team_number"] = stars["number_tm"].str[0].astype(int)
    stars["in_top_two_teams"] = stars["team_number"] <= 2

    before = len(stars)
    cols = ["season", "player_id", "team", "g", "mp", "mpg", "pts_per36", "trb_per36",
            "ast_per36", "stl_per36", "blk_per36", "tov_per36", "x3pa_per36", "ts_percent",
            "x3p_percent", "ft_percent", "tov_rate", "games_pct", "pts", "trb", "ast"]
    stars = stars.merge(players[cols], on=["season", "player_id"], how="left", validate="many_to_one")
    assert len(stars) == before
    missing = stars["g"].isna().sum()
    log(f"Joined stars to player stats: {len(stars) - missing} matched, {missing} unmatched")
    stars["decade"] = (stars["season"] // 10) * 10
    return stars.drop(columns=["lg"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--franchises", default=str(RAW / "franchises_scraped.csv"))
    args = parser.parse_args()

    summaries = pd.read_csv(RAW / "Team_Summaries.csv")
    per100 = pd.read_csv(RAW / "Team_Stats_Per_100_Poss.csv")
    players = pd.read_csv(RAW / "Player_Totals.csv")
    awards = pd.read_csv(RAW / "End_of_Season_Teams.csv")
    franchises = pd.read_csv(args.franchises)
    log(f"Franchise table: {len(franchises)} rows from {args.franchises}")

    teams, league = clean_teams(summaries, per100, franchises)
    players = clean_players(players, teams)
    league = add_league_columns(league, players)
    stars = build_stars(awards, players)

    CLEAN.mkdir(parents=True, exist_ok=True)
    teams.to_csv(CLEAN / "team_seasons.csv", index=False)
    league.to_csv(CLEAN / "league_seasons.csv", index=False)
    players.to_csv(CLEAN / "player_seasons.csv", index=False)
    stars.to_csv(CLEAN / "all_nba_stars.csv", index=False)
    (CLEAN / "cleaning_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    log(f"Wrote team_seasons ({len(teams)}), league_seasons ({len(league)}), "
        f"player_seasons ({len(players)}), all_nba_stars ({len(stars)})")


if __name__ == "__main__":
    main()
