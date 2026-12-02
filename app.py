"""The NBA decline claims, tested against the data. A Dash web app.

One scrolling page: a hero, a sticky season control, five claims in the order they
are argued, a conclusion, tools to explore players, and next steps. Every chart
uses the same color code: gold is the 1980s, cobalt is the 2020s.

Run locally:   python3 app.py          then open http://127.0.0.1:8050
Deploy:        gunicorn app:server     (see README.md)
"""
import os

from dash import ALL, Dash, Input, Output, ctx, dash_table, dcc, html, no_update
from dash.dash_table.Format import Format, Scheme

import charts
import prep

teams, league_raw, players, stars = prep.load()
league = prep.league_table(league_raw, teams, players)
SHORT = prep.short_seasons(teams)
SPREAD = prep.three_point_spread(teams)
STARS_TOP = prep.top_two_stars(stars, league)
STAR_GAMES = STARS_TOP.groupby("season")["games_pct"].mean()
RADAR = prep.radar_table(players, stars)
LG, SP, ST = prep.decade_summary(league, teams, stars)
MIX = prep.scoring_mix(teams)
DRAWING = prep.foul_drawing(players, stars)
FT = prep.free_throw_summary(MIX, DRAWING)
REL_DEF = prep.relative_defense(teams)
DEF = prep.defense_summary(REL_DEF)

DEFAULT_PLAYERS = ["birdla01|1986", "jordami01|1991", "curryst01|2016", "jokicni01|2022"]
KAGGLE_URL = "https://www.kaggle.com/datasets/sumitrodatta/nba-aba-baa-stats"
FRANCHISE_URL = "https://www.basketball-reference.com/teams/"
FONTS_URL = ("https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;800;900"
             "&family=Libre+Franklin:wght@400;500;600;700&display=swap")

ERAS = [("1980s", 1980, 1989), ("1990s", 1990, 1999), ("2000s", 2000, 2009),
        ("2010s", 2010, 2019), ("2020s", 2020, prep.LAST_SEASON),
        ("All seasons", prep.FIRST_SEASON, prep.LAST_SEASON)]

# Photos from Wikimedia Commons: file, page, photographer, license, license link.
PHOTOS = {
    "bird": ("bird-1985.jpg", "File:Larry_Bird_Lipofsky_(high_quality).jpg", "Steve Lipofsky",
             "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/"),
    "curry": ("curry-2017.jpg", "File:Stephen_Curry_Shooting_(cropped)_(cropped).jpg", "Cyrus Saatsaz",
              "CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
    "jordan": ("jordan-1988.jpg", "File:Jordan_by_Lipofsky_16577_(high_quality).jpg", "Steve Lipofsky",
               "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/"),
    "jokic": ("jokic-2020.jpg", "File:Nikola_Jokic_free_throw_(cropped).jpg", "All-Pro Reels",
              "CC BY-SA 2.0", "https://creativecommons.org/licenses/by-sa/2.0/"),
    "magic": ("magic-1987.jpg", "File:Magic_Johnson_Steve_Lipofsky.jpg", "Steve Lipofsky",
              "CC BY-SA 3.0", "https://creativecommons.org/licenses/by-sa/3.0/"),
}
PHOTO_CAPTIONS = {"bird": "Larry Bird, 1985", "curry": "Stephen Curry, 2017", "jordan": "Michael Jordan, 1988",
                  "jokic": "Nikola Jokić, 2020", "magic": "Magic Johnson, about 1987"}

SECTIONS = [("summary", "Overview"), ("claim-1", "1  Defense"), ("claim-2", "2  Threes"),
            ("claim-3", "3  Stars"), ("claim-4", "4  Skill"), ("claim-5", "5  Free throws"),
            ("conclusion", "Conclusion"), ("explore", "Explore players"), ("next-steps", "Next steps"),
            ("sources", "Sources and credits")]

GRAPH_CONFIG = {"displaylogo": False, "responsive": True,
                "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines"]}

TABLE_STYLE = dict(
    style_as_list_view=True,
    style_cell={"fontFamily": "Libre Franklin, Helvetica, Arial, sans-serif", "fontSize": "15px",
                "padding": "8px 10px", "textAlign": "left", "color": "#16202E", "border": "none",
                "borderBottom": "1px solid #E6E9EE"},
    style_header={"fontWeight": "600", "backgroundColor": "#FFFFFF", "borderBottom": "2px solid #16202E"},
)

ONE_DECIMAL = Format(precision=1, scheme=Scheme.fixed)
WHOLE_NUMBER_COLUMNS = {"season", "age", "g", "games"}
TEXT_COLUMNS = {"label", "player", "team", "star"}


def table_column(column_id, name):
    """DataTable column spec: text as-is, counts as integers, rates with one decimal."""
    spec = {"name": name, "id": column_id}
    if column_id in TEXT_COLUMNS:
        return spec
    spec["type"] = "numeric"
    spec["format"] = Format(precision=0, scheme=Scheme.fixed) if column_id in WHOLE_NUMBER_COLUMNS else ONE_DECIMAL
    return spec


def graph(graph_id):
    return dcc.Graph(id=graph_id, config=GRAPH_CONFIG, className="chart")


def photo(key, era, size="small"):
    """A duotone photo: the era color shows through a black-and-white picture."""
    file_name = PHOTOS[key][0]
    return html.Figure(className=f"duo duo--{era} duo--{size}", children=[
        html.Div(className="duo__frame", children=html.Img(src=f"/assets/img/{file_name}",
                                                            alt=PHOTO_CAPTIONS[key])),
        html.Figcaption(PHOTO_CAPTIONS[key]),
    ])


def court(name, alt):
    return html.Img(src=f"/assets/court/{name}.svg", alt=alt, className="court")


def box_score(rows):
    """The 1980s against the 2020s, one row per measure, set like a box score."""
    return html.Table(className="box-score", children=[
        html.Thead(html.Tr([html.Th("", scope="col"), html.Th("1980s", scope="col", className="era-80"),
                            html.Th("2020s", scope="col", className="era-20")])),
        html.Tbody([html.Tr([html.Th(label, scope="row"), html.Td(then, className="era-80"),
                             html.Td(now, className="era-20")]) for label, then, now in rows]),
    ])


def verdict(text, bullets):
    return html.Div(className="verdict", children=[
        html.P(text, className="verdict__text"),
        html.Ul([html.Li(b) for b in bullets]),
    ])


def claim_section(number, claim, visual, setup, rows, body):
    """One claim: number, the claim in quotes, a picture, the setup, the numbers, the evidence."""
    return html.Section(id=f"claim-{number}", className="section claim", children=[
        html.Div(className="claim__head", children=[
            html.Span(str(number), className="claim__number", **{"aria-hidden": "true"}),
            html.Div(className="claim__title", children=[
                html.H2([html.Span(f"Claim {number}", className="sr-only"),
                         html.Span(f"\"{claim}\"", className="claim__quote")]),
                html.P(setup, className="claim__setup"),
            ]),
            html.Div(className="claim__visual", children=visual),
        ]),
        box_score(rows),
        *body,
    ])


def pct(value, digits=0):
    return f"{value * 100:.{digits}f}%"


def hero():
    return html.Header(className="hero", children=[
        photo("bird", "80", size="hero"),
        html.Div(className="hero__copy", children=[
            html.H1("Is the modern NBA really worse?"),
            html.P("Five things fans say about today's game, checked against 45 seasons of team and "
                   "player data.", className="hero__dek"),
            html.P(className="hero__key", children=[
                "Throughout the page, ", html.Span("gold is the 1980s", className="key-80"),
                " and ", html.Span("cobalt is the 2020s", className="key-20"), "."]),
        ]),
        photo("curry", "20", size="hero"),
    ])


def control_bar():
    return html.Div(className="control-bar", children=[
        html.Div(className="control-bar__inner", children=[
            html.Div(className="control-bar__slider", children=[
                html.Label("Seasons shown in every chart", htmlFor="season-range"),
                dcc.RangeSlider(
                    id="season-range", min=prep.FIRST_SEASON, max=prep.LAST_SEASON, step=1, allowCross=False,
                    value=[prep.FIRST_SEASON, prep.LAST_SEASON],
                    marks={year: str(year) for year in [1980, 1990, 2000, 2010, 2020, 2026]},
                    tooltip={"placement": "bottom", "always_visible": False}),
            ]),
            html.Div(className="era-buttons", role="group", **{"aria-label": "Jump to a decade"}, children=[
                html.Button(label, id={"type": "era-button", "index": i}, n_clicks=0, className="era-button")
                for i, (label, _, _) in enumerate(ERAS)
            ]),
            html.Div(className="era-key", **{"aria-hidden": "true"}, children=[
                html.Span("1980"), html.Span(className="era-key__ramp"), html.Span("2026"),
            ]),
        ]),
    ])


def rail():
    return html.Nav(className="rail", **{"aria-label": "Sections"}, children=html.Ol([
        html.Li(html.A(label, href=f"#{anchor}", className="rail__link", **{"data-target": anchor}))
        for anchor, label in SECTIONS
    ]))


def summary_section():
    return html.Section(id="summary", className="section summary", children=[
        html.H2("Overview"),
        html.P(
            "Ask fans who grew up on Bird, Magic and Jordan what is wrong with today's NBA and you tend to "
            "hear the same five things. Nobody defends, everyone shoots threes, stars are soft, players have "
            "less skill, and games are decided by flopping and free throws. I investigate each of these claims "
            "using more than four decades of team and player data. Most of these complaints fall apart when "
            "checked against the numbers, but one of them, stars missing more games, holds up.", className="lead"),
        html.Details(className="fold", children=[
            html.Summary("Datasets"),
            html.P(["The main dataset is ", html.A("NBA Stats (1947 to present)", href=KAGGLE_URL, target="_blank"),
                    ", compiled from Basketball Reference. It has team, player and award tables for every "
                    "season, so one source covers every era in the argument."]),
            html.P(["Teams in that dataset are identified by names that change when a team moves or is renamed "
                    "(the Seattle SuperSonics became the Oklahoma City Thunder). A second table, scraped from ",
                    html.A("Basketball Reference's franchise history", href=FRANCHISE_URL, target="_blank"),
                    ", ties each name to its franchise, so a team's history stays continuous."]),
        ]),
        html.Details(className="fold", children=[
            html.Summary("How to use this page"),
            html.Ul([
                html.Li("The season slider and decade buttons at the top change every chart on the page."),
                html.Li("Hover over any point for the team, player, season and exact value."),
                html.Li("In claim 1, click a decade in the legend to add it to the chart."),
                html.Li("In claim 2, pick a franchise to follow one team across eras."),
                html.Li("In claim 3, switch the measure to compare stars against the league or in raw numbers."),
                html.Li("Under Explore players, put stars from different eras side by side, or sort the table "
                        "and tick rows to find them on the chart."),
            ]),
        ]),
    ])


def claim1():
    o = LG["o_rtg"]
    return claim_section(
        1, "Nobody plays defense anymore.", court("paint", "Half court with the paint highlighted"),
        "Raw defensive ratings cannot answer this. Across the league, points allowed always equal points "
        "scored, so the league's defensive rating just mirrors its scoring. Instead, each team is compared "
        "with the average of its own season. If nobody defended, teams would look about the same on defense "
        "and defense would stop predicting wins.",
        [("Link between defense and winning (correlation)", f"{DEF['corr_win'][1980]:.2f}", f"{DEF['corr_win'][2020]:.2f}"),
         ("Best defense, points per 100 better than average", f"{DEF['best'][1980]:.1f}", f"{DEF['best'][2020]:.1f}")],
        [
            html.P("Each dot is one team-season. The 1980s and 2020s are drawn by default; click another "
                   "decade under the chart to add it.", className="caption"),
            graph("defense-wins-chart"),
            html.P("Scoring has gone up, and that is probably where the complaint comes from. From 1980 to 2015 league "
                   "scoring stayed between about 102 and 108 points per 100 possessions, then rose sharply as "
                   "shooting improved (claim 4) and teams moved to threes (claim 2)."),
            graph("scoring-chart"),
            verdict("Not supported", [
                f"The typical team's defense sat {DEF['spread'][1980]:.1f} points per 100 possessions from the "
                f"league average in the 1980s and {DEF['spread'][2020]:.1f} in the 2020s, so teams differ on "
                "defense as much as they ever did. Defense also predicts winning more closely now than it did then.",
                f"Offenses got more efficient over the same years. Effective field goal percentage went from "
                f"{LG['e_fg_percent'][1980]:.1%} to {LG['e_fg_percent'][2020]:.1%}.",
                f"Steals plus blocks did fall, from {DEF['stocks'][1980]:.1f} to {DEF['stocks'][2020]:.1f} per "
                "100 possessions. That fits with offenses turning the ball over less (claim 4), which leaves "
                "fewer chances for steals.",
                "Effort on a single play doesn't show up in box scores. Measuring it would take player tracking "
                "data, which only goes back to 2013-14.",
            ]),
        ])


def claim2(franchise_options):
    return claim_section(
        2, "Every team just chucks up threes.", court("arc", "Half court with the area beyond the arc highlighted"),
        "Teams clearly shoot more threes, and the first chart shows how many more. The second chart asks "
        "whether that is a mistake by showing how many points a three and a two were worth per attempt.",
        [("Share of shots from three", pct(LG["x3p_ar"][1980]), pct(LG["x3p_ar"][2020])),
         ("Points per three-point attempt", f"{LG['pps3'][1980]:.2f}", f"{LG['pps3'][2020]:.2f}"),
         ("Points per two-point attempt", f"{LG['pps2'][1980]:.2f}", f"{LG['pps2'][2020]:.2f}")],
        [
            html.Div(className="inline-control", children=[
                html.Label("Follow one franchise", htmlFor="franchise"),
                dcc.Dropdown(id="franchise", options=franchise_options, placeholder="Choose a franchise",
                             clearable=True),
            ]),
            graph("threes-chart"),
            verdict("True", [
                "In the 1980s a three returned fewer points per attempt than a two, so it made sense to take "
                "few of them. As players got better at making threes, that changed, and teams kept adding "
                "threes until both shots paid about the same.",
                f"Teams still differ a lot in how often they shoot threes. In a typical 1980s season the least "
                f"three-happy team took about "
                f"{SP['low'][1980]:.0%} of its shots from three and the most {SP['high'][1980]:.0%}. In the 2020s "
                f"the lowest is about {SP['low'][2020]:.0%} and the highest {SP['high'][2020]:.0%}.",
            ]),
        ])


def claim3():
    return claim_section(
        3, "Star players aren't as good and don't play.", photo("jordan", "80"),
        "Stars here are the players picked for the All-NBA first and second teams each year. The first chart "
        "asks how often they play. The second asks how good they are when they do, measured against the "
        "league in the same season unless you switch the measure.",
        [("Share of team games played", pct(ST["games_pct"][1980]), pct(ST["games_pct"][2020])),
         ("True shooting above the league", f"+{ST['ts_vs_league'][1980] * 100:.1f}",
          f"+{ST['ts_vs_league'][2020] * 100:.1f}"),
         ("Points per 36 minutes", f"{ST['pts_per36'][1980]:.1f}", f"{ST['pts_per36'][2020]:.1f}")],
        [
            graph("availability-chart"),
            html.Div(className="inline-control", children=[
                html.Label("Measure", htmlFor="box-metric"),
                dcc.RadioItems(id="box-metric", value="ts_vs_league", inline=True,
                               options=[{"label": v[0], "value": k} for k, v in charts.BOX_METRICS.items()]),
            ]),
            graph("box-chart"),
            verdict("Half true", [
                f"Stars do miss more games, and the real drop is probably larger than the chart shows. Voters "
                f"rarely pick "
                f"injured players, and since 2024 All-NBA generally requires 65 games, which is why the average "
                f"jumps to {STAR_GAMES[2024]:.0%} in 2024 after lows of {STAR_GAMES[2022]:.0%} and "
                f"{STAR_GAMES[2023]:.0%}.",
                f"There is no sign that today's stars are worse players. Their raw true shooting rose from "
                f"{ST['ts_percent'][1980]:.1%} to {ST['ts_percent'][2020]:.1%}, but so did everyone's. Compared "
                "with the league in their own seasons, they are about as far ahead as Bird and Magic were.",
                f"They score more per minute even though the league plays slightly slower "
                f"({LG['pace'][1980]:.0f} possessions per 48 minutes then, {LG['pace'][2020]:.0f} now), and they "
                f"play fewer minutes a night ({ST['mpg'][1980]:.1f} then, {ST['mpg'][2020]:.1f} now). Box "
                "scores don't record whether the lower minutes come from rest or from injuries."
            ]),
        ])


def claim4():
    return claim_section(
        4, "Players are less skilled.", court("free-throw", "Half court with the free throw line highlighted"),
        "The chart tracks four league-wide measures of skill. Free throw percentage is the most direct of "
        "the four, because nobody guards a free throw. Open circles mark shortened seasons.",
        [("True shooting", pct(LG["ts_percent"][1980], 1), pct(LG["ts_percent"][2020], 1)),
         ("Free throw percentage", pct(LG["league_ft_percent"][1980], 1), pct(LG["league_ft_percent"][2020], 1)),
         ("Turnovers per 100 plays", f"{LG['tov_percent'][1980]:.1f}", f"{LG['tov_percent'][2020]:.1f}")],
        [
            graph("skill-chart"),
            verdict("Not supported", [
                f"League 3-point percentage rose from {LG['league_x3p_percent'][1980]:.1%} to "
                f"{LG['league_x3p_percent'][2020]:.1%} while teams took ten times as many threes. If players were "
                "less skilled, taking that many more threes should have pulled the percentage down.",
                "A free throw is the same unguarded 15-foot shot it was in the 1980s, and players make more of "
                "them now.",
            ]),
        ])


def claim5():
    per_shot_then, per_shot_now = FT["f_tr"][1980], FT["f_tr"][2020]
    return claim_section(
        5, "Everyone just flops and lives at the free throw line now.", photo("jokic", "20"),
        "Flopping is not recorded in box scores, so this looks at what flopping is supposed to earn. If "
        "players were selling contact and getting rewarded more than ever, fouls and free throws would be "
        "going up.",
        [("Free throw attempts per shot", f"{per_shot_then:.2f}", f"{per_shot_now:.2f}"),
         ("Fouls per 100 possessions", f"{FT['pf_per_100_poss'][1980]:.1f}", f"{FT['pf_per_100_poss'][2020]:.1f}"),
         ("Share of points from free throws", pct(FT["ft_share"][1980]), pct(FT["ft_share"][2020]))],
        [
            graph("scoring-mix-chart"),
            html.P("Below, each shape shows how often players got to the line per shot in one decade. The "
                   "colored half is every player with 1,000 minutes; the outlined half is All-NBA stars.",
                   className="caption"),
            graph("foul-violin-chart"),
            verdict("Not supported", [
                f"In the 1980s teams got one free throw attempt for every {1 / per_shot_then:.1f} shots. Now "
                f"they get one for every {1 / per_shot_now:.1f}.",
                f"All-NBA players do take slightly more free throws per 36 minutes "
                f"({FT['star_fta_per36'][1980]:.1f} then, {FT['star_fta_per36'][2020]:.1f} now), but that is "
                f"because they shoot more often. Per shot, they get to the line less "
                f"({FT['star_ft_rate'][1980]:.2f} then, {FT['star_ft_rate'][2020]:.2f} now).",
            ]),
        ])


def scoreboard_row(number, claim, verdict_text, evidence):
    return html.Tr([
        html.Td(html.A(str(number), href=f"#claim-{number}", **{"aria-label": f"Go to claim {number}"}),
                className="score__number"),
        html.Td(f"\"{claim}\"", className="score__claim"),
        html.Td(verdict_text, className="score__verdict"),
        html.Td(evidence, className="score__evidence"),
    ])


def conclusion_section():
    rows = [
        scoreboard_row(1, "Nobody plays defense anymore", "Not supported",
                       f"Defense tracks winning more closely: correlation {DEF['corr_win'][1980]:.2f} in the "
                       f"1980s, {DEF['corr_win'][2020]:.2f} in the 2020s."),
        scoreboard_row(2, "Every team just chucks up threes", "True",
                       f"A three was worth {LG['pps3'][1980]:.2f} points per attempt in the 1980s, less than a "
                       f"two ({LG['pps2'][1980]:.2f}). Now both are worth about {LG['pps3'][2020]:.2f}."),
        scoreboard_row(3, "Stars aren't as good and don't play", "Half true",
                       f"Stars played {ST['games_pct'][1980]:.0%} of games then and {ST['games_pct'][2020]:.0%} "
                       f"now, but still shoot about {ST['ts_vs_league'][2020] * 100:.0f} points better than "
                       "the league."),
        scoreboard_row(4, "Players are less skilled", "Not supported",
                       f"True shooting {LG['ts_percent'][1980]:.1%} to {LG['ts_percent'][2020]:.1%}; free "
                       f"throws {LG['league_ft_percent'][1980]:.1%} to {LG['league_ft_percent'][2020]:.1%}."),
        scoreboard_row(5, "Everyone flops to the free throw line", "Not supported",
                       f"Free throw attempts per shot: {FT['f_tr'][1980]:.2f} in the 1980s, "
                       f"{FT['f_tr'][2020]:.2f} now."),
    ]
    return html.Section(id="conclusion", className="section conclusion", children=[
        html.H2("Conclusion"),
        html.P("Click a claim number to go back to it.", className="lead"),
        html.Table(className="scoreboard", children=[
            html.Thead(html.Tr([html.Th("", scope="col"), html.Th("Claim", scope="col"),
                                html.Th("Verdict", scope="col"), html.Th("1980s against the 2020s", scope="col")])),
            html.Tbody(rows),
        ]),
        html.Div(className="conclusion__grid", children=[
            html.Div([
                html.H3("Better shooting explains most of it"),
                html.P("Players today shoot better than ever, and that accounts for most of what fans notice. "
                       "Once threes went in often enough, teams started taking far more of them. Better shooting "
                       "and more threes pushed scoring up, which can look like bad defense on television, even "
                       "though defense is more closely tied to winning now than it was in the 1980s. The drop in "
                       "fouls and free throws is a separate change that better shooting does not explain."),
            ]),
            html.Div([
                html.H3("Stars do miss more games"),
                html.P("Voters favor healthy players, and since 2024 All-NBA generally requires 65 games. Even "
                       "so, All-NBA stars played a smaller share of their team's games in the 2020s than in any "
                       "earlier decade. The data does not show how much of that is rest and how much is injury."),
                html.H3("Style is a separate question"),
                html.P("Some fans would rather watch post-ups and mid-range jumpers than threes. The data can show "
                       "whether players got better or worse, but not which style is more fun to watch. The eye test "
                       "reigns supreme.  If it's not fun for you to watch, then you won't enjoy it."),
            ]),
        ]),
    ])


def explore_section():
    options = [{"label": row.label, "value": row.key} for row in RADAR.itertuples()]
    return html.Section(id="explore", className="section explore", children=[
        html.Div(className="explore__head", children=[
            html.Div([
                html.H2("Explore players across eras"),
                html.P("Each axis is a percentile among that season's players with at least 500 minutes, so a "
                       "90th percentile scorer in 1991 and in 2022 are measured against their own peers. Pick up "
                       "to five All-NBA first or second team seasons."),
            ]),
            photo("magic", "80"),
        ]),
        dcc.Dropdown(id="radar-picker", options=options, value=DEFAULT_PLAYERS, multi=True,
                     placeholder="Search for a player or season"),
        graph("radar-chart"),
        dash_table.DataTable(id="radar-table", **TABLE_STYLE),
        html.H3("Every player-season"),
        html.P("Players with at least 1,000 minutes in the selected seasons. Sort or filter the table, and tick "
               "rows to label them on the chart."),
        graph("explorer-chart"),
        dash_table.DataTable(
            id="player-table", page_size=12, sort_action="native", filter_action="native",
            row_selectable="multi", selected_rows=[],
            style_data_conditional=[{"if": {"state": "selected"}, "backgroundColor": "#EEF1F5",
                                     "border": "none", "borderBottom": "1px solid #E6E9EE"}],
            **TABLE_STYLE),
    ])


def action_item(number, ask, reason):
    return html.Li(className="action", children=[
        html.Span(str(number), className="action__number", **{"aria-hidden": "true"}),
        html.Div([html.H3(ask), html.P(reason)]),
    ])


def next_steps_section():
    return html.Section(id="next-steps", className="section next-steps", children=[
        html.H2("Next steps"),
        html.P("These are for fans who think the modern NBA is worse. The first four are complaints worth "
               "rethinking, and the last is one worth keeping.", className="lead"),
        html.Ol(className="actions", children=[
            action_item(1, "Stop saying \"nobody plays defense\".",
                        "Teams differ on defense as much as they did in the 1980s, and a good defense is more "
                        "closely tied to winning today. Scoring went up because players shoot better and take "
                        "more threes."),
            action_item(2, "Rethink the idea that threes are lazy basketball.",
                        f"In the 1980s a three was worth {LG['pps3'][1980]:.2f} points per attempt, less than a "
                        f"two. Today it is worth about {LG['pps3'][2020]:.2f}, the same as a two, so teams shoot "
                        "more of them. Preferring post-ups and mid-range jumpers is a fair taste in style, but it "
                        "says nothing about whether the players are worse."),
            action_item(3, "Compare players with their own league.",
                        "League-wide true shooting, 3-point percentage and free throw percentage are all higher "
                        "than in the 1980s, and turnovers are lower. Today's All-NBA stars are about as far ahead "
                        "of their league as Bird and Magic were, and they score more per minute."),
            action_item(4, "Check the numbers before calling games a free throw contest.",
                        f"Teams got one free throw attempt for every {1 / FT['f_tr'][1980]:.1f} shots in the 1980s "
                        f"and one for every {1 / FT['f_tr'][2020]:.1f} today. Fouls are down too, and All-NBA stars "
                        "get to the line less often per shot than stars did then."),
            action_item(5, "Keep the complaint about stars missing games.",
                        f"All-NBA stars played {ST['games_pct'][1980]:.0%} of their team's games in the 1980s and "
                        f"{ST['games_pct'][2020]:.0%} in the 2020s. This is the one complaint the data supports, "
                        "though box scores cannot show how much of it is rest and how much is injury."),
        ]),
    ])


def sources_section():
    credits = [
        html.Li([PHOTO_CAPTIONS[key], ". Photo by ", author, ", ",
                 html.A(license_name, href=license_url, target="_blank"), ", via ",
                 html.A("Wikimedia Commons", href=f"https://commons.wikimedia.org/wiki/{page}", target="_blank"),
                 ". Shown in black and white with a color tint."])
        for key, (_, page, author, license_name, license_url) in PHOTOS.items()
    ]
    return html.Footer(id="sources", className="section sources", children=[
        html.H2("Sources and credits"),
        html.P(["Data: ", html.A("NBA Stats (Sumitro Datta, Kaggle)", href=KAGGLE_URL, target="_blank"),
                ", compiled from Basketball Reference. Franchise history scraped from ",
                html.A("Basketball Reference", href=FRANCHISE_URL, target="_blank"), "."]),
        html.P("Court drawings made for this page."),
        html.Ul(credits, className="credits"),
    ])


app = Dash(__name__, title="Is the modern NBA worse? Testing the claims", external_stylesheets=[FONTS_URL],
           meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"},
                      {"name": "description", "content": "Five complaints about the modern NBA, tested "
                                                         "against 45 seasons of data."}])
server = app.server  # used by gunicorn

franchise_options = prep.franchise_options(teams)

app.layout = html.Div(className="site", children=[
    html.A("Skip to the claims", href="#summary", className="skip-link"),
    hero(),
    control_bar(),
    html.Div(className="layout", children=[
        rail(),
        html.Main(className="main", children=[
            summary_section(), claim1(), claim2(franchise_options), claim3(), claim4(), claim5(),
            conclusion_section(), explore_section(), next_steps_section(), sources_section(),
        ]),
    ]),
])


@app.callback(Output("season-range", "value"), Input({"type": "era-button", "index": ALL}, "n_clicks"),
              prevent_initial_call=True)
def pick_era(clicks):
    """A decade button sets the season slider to that decade."""
    if not ctx.triggered_id or not any(clicks):
        return no_update
    _, first, last = ERAS[ctx.triggered_id["index"]]
    return [first, last]


@app.callback(Output({"type": "era-button", "index": ALL}, "className"), Input("season-range", "value"))
def mark_era(years):
    """Highlight the decade button that matches the slider, if any."""
    return ["era-button is-active" if [first, last] == list(years) else "era-button"
            for _, first, last in ERAS]


@app.callback(Output("scoring-chart", "figure"), Input("season-range", "value"))
def update_scoring(years):
    return charts.fig_scoring(league, years[0], years[1], SHORT)


@app.callback(Output("defense-wins-chart", "figure"), Input("season-range", "value"))
def update_defense_wins(years):
    return charts.fig_defense_vs_wins(REL_DEF, years[0], years[1])


@app.callback(Output("threes-chart", "figure"), Input("season-range", "value"), Input("franchise", "value"))
def update_threes(years, franchise_id):
    return charts.fig_threes(teams, SPREAD, league, years[0], years[1], franchise_id)


@app.callback(Output("availability-chart", "figure"), Input("season-range", "value"))
def update_availability(years):
    return charts.fig_availability(STARS_TOP, years[0], years[1])


@app.callback(Output("box-chart", "figure"), Input("season-range", "value"), Input("box-metric", "value"))
def update_box(years, metric):
    return charts.fig_star_box(STARS_TOP, years[0], years[1], metric)


@app.callback(Output("skill-chart", "figure"), Input("season-range", "value"))
def update_skill(years):
    return charts.fig_skill(league, years[0], years[1], SHORT)


@app.callback(Output("scoring-mix-chart", "figure"), Output("foul-violin-chart", "figure"),
              Input("season-range", "value"))
def update_free_throws(years):
    return charts.fig_scoring_mix(MIX, years[0], years[1]), charts.fig_foul_violin(DRAWING, years[0], years[1])


@app.callback(Output("radar-chart", "figure"), Output("radar-table", "data"), Output("radar-table", "columns"),
              Input("radar-picker", "value"))
def update_radar(keys):
    keys = (keys or [])[:5]
    rows = RADAR.set_index("key", drop=False).loc[keys]
    table = rows.assign(
        pts=rows["pts_per36"].round(1), ts=(rows["ts_percent"] * 100).round(1),
        ast=rows["ast_per36"].round(1), trb=rows["trb_per36"].round(1),
        threes=rows["x3pa_per36"].round(1), games=(rows["games_pct"] * 100).round(0))
    columns = [("label", "Player (season)"), ("pts", "PTS/36"), ("ts", "TS%"), ("ast", "AST/36"),
               ("trb", "REB/36"), ("threes", "3PA/36"), ("games", "% of team games")]
    data = table[[c[0] for c in columns]].to_dict("records")
    return charts.fig_radar(rows), data, [table_column(c[0], c[1]) for c in columns]


@app.callback(Output("player-table", "data"), Output("player-table", "columns"),
              Output("player-table", "selected_rows"), Input("season-range", "value"))
def update_table(years):
    data = prep.explorer_table(players, stars, years[0], years[1])
    table = data.assign(
        mpg_r=data["mpg"].round(1), pts=data["pts_per36"].round(1), ts=(data["ts_percent"] * 100).round(1),
        ast=data["ast_per36"].round(1), trb=data["trb_per36"].round(1),
        star=data["all_nba"].map({True: "Yes", False: ""}))
    columns = [("season", "Season"), ("player", "Player"), ("team", "Team"), ("age", "Age"), ("g", "GP"),
               ("mpg_r", "MPG"), ("pts", "PTS/36"), ("ts", "TS%"), ("ast", "AST/36"), ("trb", "REB/36"),
               ("star", "All-NBA")]
    records = table[[c[0] for c in columns]].to_dict("records")
    return records, [table_column(c[0], c[1]) for c in columns], []


@app.callback(Output("explorer-chart", "figure"), Input("season-range", "value"),
              Input("player-table", "selected_rows"))
def update_explorer(years, selected_rows):
    data = prep.explorer_table(players, stars, years[0], years[1])
    return charts.fig_explorer(data, selected_rows or [])


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0" if os.environ.get("PORT") else "127.0.0.1",
            port=int(os.environ.get("PORT", 8050)))
