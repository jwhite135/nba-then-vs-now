"""Figure builders for the dashboard. Each function takes tables from prep.py
and returns a Plotly figure. Nothing here reads files or knows about Dash.

Color rule for every chart: gold means the 1980s, cobalt means the 2020s, and
seasons in between fade through grey. Anything that is not an era (shot types,
players against stars, the selected rows) is drawn in ink or grey instead.
"""
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

from prep import FIRST_SEASON, LAST_SEASON, RADAR_METRICS

# ---------------------------------------------------------------- palette
INK = "#16202E"
MUTED = "#5B6575"
GOLD = "#E2A010"      # the 1980s
COBALT = "#1F4FD8"    # the 2020s
BETWEEN = "#B9C0CB"   # the decades in between
GRID = "#E6E9EE"
WASH = "#EEF1F5"

BODY_FONT = "Libre Franklin, Helvetica, Arial, sans-serif"
DISPLAY_FONT = "Big Shoulders Display, Arial Narrow, sans-serif"

# Seasons 1994-95, 1995-96 and 1996-97 used a shortened 3-point line.
SHORT_LINE = (1994.5, 1997.5)

# From 2023-24 on, players generally need 65 games to be eligible for All-NBA.
AWARD_GAMES_RULE = 2024

# Gold to grey to cobalt, used for any value that is a season.
ERA_SCALE = [[0.0, GOLD], [0.5, BETWEEN], [1.0, COBALT]]


def _hex_to_rgb(color):
    color = color.lstrip("#")
    return [int(color[i:i + 2], 16) for i in (0, 2, 4)]


def era_color(season):
    """The color for one season on the gold-to-cobalt scale."""
    t = min(max((season - FIRST_SEASON) / (LAST_SEASON - FIRST_SEASON), 0.0), 1.0)
    (t0, c0), (t1, c1) = (ERA_SCALE[0], ERA_SCALE[1]) if t <= 0.5 else (ERA_SCALE[1], ERA_SCALE[2])
    w = (t - t0) / (t1 - t0)
    a, b = _hex_to_rgb(c0), _hex_to_rgb(c1)
    return "#" + "".join(f"{round(x + (y - x) * w):02x}" for x, y in zip(a, b))


def decade_color(decade):
    """1980s gold and 2020s cobalt exactly; the decades between sit on the scale."""
    return {1980: GOLD, 2020: COBALT}.get(int(decade), era_color(int(decade) + 5))


def _season_markers(seasons, size=7, opacity=0.85, symbols=None):
    """Marker dict that colors each point by its season."""
    marker = dict(size=size, color=list(seasons), colorscale=ERA_SCALE, cmin=FIRST_SEASON,
                  cmax=LAST_SEASON, opacity=opacity, line=dict(width=0))
    if symbols is not None:
        marker["symbol"] = symbols
        marker["line"] = dict(width=1.5, color=[era_color(s) for s in seasons])
    return marker


# ---------------------------------------------------------------- shared theme
pio.templates["eras"] = go.layout.Template(layout=dict(
    font=dict(family=BODY_FONT, size=13, color=INK),
    title=dict(font=dict(family=DISPLAY_FONT, size=22, color=INK), x=0, xanchor="left", y=0.97),
    paper_bgcolor="white", plot_bgcolor="white",
    colorway=[INK, BETWEEN, MUTED],
    hoverlabel=dict(bgcolor="white", bordercolor=INK, font=dict(family=BODY_FONT, size=13, color=INK)),
    xaxis=dict(gridcolor=GRID, zeroline=False, linecolor=INK, ticks="outside", tickcolor=INK,
               ticklen=4, title=dict(font=dict(size=13, color=MUTED))),
    yaxis=dict(gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)",
               title=dict(font=dict(size=13, color=MUTED))),
    legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="left", x=0, font=dict(size=13)),
    margin=dict(l=64, r=24, t=64, b=96),
))


def _finish(fig, title, height, legend=True):
    """Apply the shared template, a title and a height."""
    fig.update_layout(template="eras", title_text=title, height=height, showlegend=legend)
    if not legend:
        fig.update_layout(margin=dict(b=56))
    return fig


def _short_line_band(fig, label=False, **where):
    """Shade the shortened 3-point line seasons. label=True names the band; it is only
    used on single-panel charts, where the band sits on the first y axis."""
    fig.add_vrect(x0=SHORT_LINE[0], x1=SHORT_LINE[1], fillcolor=WASH, opacity=1, line_width=0,
                  layer="below", **where)
    if label:
        fig.add_annotation(x=SHORT_LINE[1], y=1, yref="y domain", text="Shorter 3-point line",
                           showarrow=False, xanchor="left", yanchor="top", xshift=4,
                           font=dict(size=11, color=MUTED))


def _end_label(fig, x, y, text, color, yshift=0, **where):
    """Name a line at its right end instead of in a legend."""
    fig.add_annotation(x=x, y=y, text=text, showarrow=False, xanchor="left", xshift=8, yshift=yshift,
                       font=dict(size=13, color=color, family=BODY_FONT), **where)


# ---------------------------------------------------------------- claim 1: defense
def fig_scoring(league, lo, hi, short):
    """League scoring per 100 possessions, each season colored by era. Open circles mark
    shortened seasons; the shaded band marks the shortened 3-point line."""
    data = league[(league["season"] >= lo) & (league["season"] <= hi)]
    symbols = np.where(data["season"].isin(short), "circle-open", "circle").tolist()
    fig = go.Figure(go.Scatter(
        x=data["season"], y=data["o_rtg"], mode="lines+markers", name="Points per 100 possessions",
        line=dict(color=BETWEEN, width=2), marker=_season_markers(data["season"], size=9, opacity=1, symbols=symbols),
        hovertemplate="%{x}: %{y:.1f} points per 100 possessions<extra></extra>"))
    _short_line_band(fig, label=SHORT_LINE[0] >= lo and SHORT_LINE[1] <= hi)
    fig.update_xaxes(title_text="Season", range=[lo - 0.5, hi + 0.5])
    fig.update_yaxes(title_text="Points per 100 possessions")
    return _finish(fig, "League scoring per 100 possessions", 400, legend=False)


def fig_defense_vs_wins(rel, lo, hi):
    """Does defense still decide games? One dot per team-season and a least-squares line
    per decade. The 1980s and 2020s show by default; the legend adds the others."""
    data = rel[(rel["season"] >= lo) & (rel["season"] <= hi)]
    few_decades = data["decade"].nunique() <= 2
    fig = go.Figure()
    for decade, sub in data.groupby("decade"):
        decade = int(decade)
        color = decade_color(decade)
        visible = True if decade in (1980, 2020) or few_decades else "legendonly"
        group = f"{decade}s"
        fig.add_trace(go.Scatter(
            x=sub["def_vs_league"], y=sub["win_pct"], mode="markers", name=group, legendgroup=group,
            visible=visible, marker=dict(size=8, color=color, opacity=0.6),
            customdata=sub[["team", "season", "w", "l"]].values.tolist(),
            hovertemplate=("<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                           "Defense %{x:+.1f} vs league average<br>"
                           "Record %{customdata[2]:.0f}-%{customdata[3]:.0f}<extra></extra>")))
        if len(sub) > 2:
            slope, intercept = np.polyfit(sub["def_vs_league"], sub["win_pct"], 1)
            xs = np.array([sub["def_vs_league"].min(), sub["def_vs_league"].max()])
            fig.add_trace(go.Scatter(
                x=xs, y=slope * xs + intercept, mode="lines", name=f"{group} trend", legendgroup=group,
                visible=visible, showlegend=False, line=dict(color=color, width=4),
                customdata=[slope * 82] * 2,
                hovertemplate=f"{group}: one point of defense is worth %{{customdata:.1f}} wins per 82 games<extra></extra>"))
            if visible is True:
                _end_label(fig, xs[1], slope * xs[1] + intercept, group, color,
                           yshift=-10 if decade == 1980 else 10)
    fig.add_vline(x=0, line=dict(color=BETWEEN, width=1, dash="dot"))
    fig.update_xaxes(title_text="Defense vs that season's league average (points per 100 possessions, right is better)")
    fig.update_yaxes(title_text="Winning percentage", tickformat=".0%")
    fig.update_layout(margin=dict(r=70))
    return _finish(fig, "Better defenses still win more games", 520)


# ---------------------------------------------------------------- claim 2: threes
def fig_threes(teams, spread, league, lo, hi, franchise_id):
    """One dot per team per season, colored by era (top), and the points a three and a two
    were worth league-wide (bottom), which explains why teams shoot more threes."""
    data = teams[(teams["season"] >= lo) & (teams["season"] <= hi) & teams["x3p_ar"].notna()].copy()
    rng = np.random.default_rng(567)  # fixed seed so the jitter does not change on reload
    data["x_jitter"] = data["season"] + rng.uniform(-0.3, 0.3, len(data))
    sp = spread[(spread["season"] >= lo) & (spread["season"] <= hi)]
    # The league table is stored newest first; sort so the last row is the latest season.
    lg = league[(league["season"] >= lo) & (league["season"] <= hi)].sort_values("season")

    fig = make_subplots(rows=2, cols=1, row_heights=[0.64, 0.36], shared_xaxes=True, vertical_spacing=0.1,
                        subplot_titles=("Share of shots that are threes, one dot per team-season",
                                        "Points per shot attempt, league-wide"))
    hover = ("<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
             "%{y:.1%} of shots were threes<br>Record %{customdata[2]:.0f}-%{customdata[3]:.0f}<extra></extra>")
    fig.add_trace(go.Scatter(
        x=data["x_jitter"], y=data["x3p_ar"], mode="markers", name="One team, one season",
        marker=_season_markers(data["season"], size=6, opacity=0.7),
        customdata=data[["team", "season", "w", "l"]].values.tolist(), hovertemplate=hover), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=sp["season"], y=sp["mean"], mode="lines", name="League average",
        line=dict(color=INK, width=3), hovertemplate="%{x}: %{y:.1%}<extra>League average</extra>"), row=1, col=1)
    if franchise_id:
        mine = data[data["franchise_id"] == franchise_id].sort_values("season")
        name = str(mine["franchise_name"].iloc[0]) if len(mine) else "Franchise"
        fig.add_trace(go.Scatter(
            x=mine["season"], y=mine["x3p_ar"], mode="lines+markers", name=name,
            line=dict(color=INK, width=2, dash="dot"),
            marker=dict(size=9, color="white", line=dict(width=2.5, color=INK)),
            customdata=mine[["team", "season", "w", "l"]].values.tolist(), hovertemplate=hover), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=lg["season"], y=lg["pps3"], mode="lines", name="A three is worth",
        line=dict(color=INK, width=3), hovertemplate="%{x}: %{y:.2f} points per attempt<extra>Threes</extra>"),
        row=2, col=1)
    fig.add_trace(go.Scatter(
        x=lg["season"], y=lg["pps2"], mode="lines", name="A two is worth",
        line=dict(color=MUTED, width=2.5, dash="dash"),
        hovertemplate="%{x}: %{y:.2f} points per attempt<extra>Twos</extra>"), row=2, col=1)

    for panel_row in (1, 2):
        _short_line_band(fig, row=panel_row, col=1)
    # Subplot titles are the first annotations; style them before adding line labels.
    fig.update_annotations(font=dict(family=BODY_FONT, size=14, color=INK), xanchor="left", x=0)
    if len(sp):
        _end_label(fig, sp["season"].iloc[-1], sp["mean"].iloc[-1], "League<br>average", INK, row=1, col=1)
    if franchise_id and len(mine):
        _end_label(fig, mine["season"].iloc[-1], mine["x3p_ar"].iloc[-1], name.split()[-1], INK,
                   yshift=-16, row=1, col=1)
    if len(lg):
        three_on_top = lg["pps3"].iloc[-1] >= lg["pps2"].iloc[-1]
        _end_label(fig, lg["season"].iloc[-1], lg["pps3"].iloc[-1], "Three", INK,
                   yshift=8 if three_on_top else -8, row=2, col=1)
        _end_label(fig, lg["season"].iloc[-1], lg["pps2"].iloc[-1], "Two", MUTED,
                   yshift=-8 if three_on_top else 8, row=2, col=1)
    if lo <= SHORT_LINE[0] and SHORT_LINE[1] <= hi:
        fig.add_annotation(x=SHORT_LINE[1], y=1, xref="x", yref="y domain", text="Shorter 3-point line",
                           showarrow=False, xanchor="left", yanchor="top", xshift=4,
                           font=dict(size=11, color=MUTED))
    fig.update_xaxes(range=[lo - 0.5, hi + 0.5])
    fig.update_xaxes(title_text="Season", row=2, col=1)
    fig.update_yaxes(title_text="Share of shots", tickformat=".0%", row=1, col=1)
    fig.update_yaxes(title_text="Points per shot", tickformat=".2f", row=2, col=1)
    fig.update_layout(hovermode="closest", margin=dict(t=40, r=90))
    return _finish(fig, None, 720, legend=False)


# ---------------------------------------------------------------- claim 3: stars
def fig_availability(stars_top, lo, hi):
    """Share of team games played by All-NBA first and second team players."""
    data = stars_top[(stars_top["season"] >= lo) & (stars_top["season"] <= hi)].copy()
    rng = np.random.default_rng(567)
    data["x_jitter"] = data["season"] + rng.uniform(-0.25, 0.25, len(data))
    mean = data.groupby("season")["games_pct"].mean().reset_index()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=data["x_jitter"], y=data["games_pct"], mode="markers", name="One All-NBA player",
        marker=_season_markers(data["season"], size=8, opacity=0.55),
        customdata=data[["player", "season", "g"]].values.tolist(),
        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{y:.0%} of team games "
                      "(%{customdata[2]:.0f} played)<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=mean["season"], y=mean["games_pct"], mode="lines", name="Average that season",
        line=dict(color=INK, width=3), hovertemplate="%{x}: %{y:.1%}<extra>Average</extra>"))
    if lo <= AWARD_GAMES_RULE <= hi:
        fig.add_vline(x=AWARD_GAMES_RULE - 0.5, line=dict(color=MUTED, width=1, dash="dot"),
                      annotation_text="65-game minimum for All-NBA", annotation_position="bottom left",
                      annotation_font=dict(size=12, color=MUTED))
    if len(mean):
        _end_label(fig, mean["season"].iloc[-1], mean["games_pct"].iloc[-1], "Average", INK)
    fig.update_xaxes(title_text="Season", range=[lo - 0.5, hi + 0.5])
    fig.update_yaxes(title_text="Share of team games played", tickformat=".0%")
    fig.update_layout(margin=dict(r=80), title_subtitle_text="One dot per All-NBA first or second team player",
                      title_subtitle_font=dict(size=13, color=MUTED))
    return _finish(fig, "How often All-NBA players were on the floor", 480, legend=False)


BOX_METRICS = {
    "ts_vs_league": ("True shooting vs league average", "+.0%", "+.1%"),
    "ts_percent": ("True shooting %", ".0%", ".1%"),
    "pts_per36": ("Points per 36 minutes", ".0f", ".1f"),
    "mpg": ("Minutes per game", ".0f", ".1f"),
}


def fig_star_box(stars_top, lo, hi, metric):
    """How All-NBA players' numbers are distributed in each decade."""
    label, tick_format, hover_format = BOX_METRICS[metric]
    data = stars_top[(stars_top["season"] >= lo) & (stars_top["season"] <= hi)]
    fig = go.Figure()
    for decade in sorted(data["decade"].unique()):
        sub = data[data["decade"] == decade]
        color = decade_color(decade)
        fig.add_trace(go.Box(
            y=sub[metric], name=f"{int(decade)}s", boxpoints="all", jitter=0.5, pointpos=0,
            marker=dict(color=color, size=5, opacity=0.7), line=dict(color=INK, width=1.5),
            fillcolor="rgba(255,255,255,0)",
            text=sub["player"] + " (" + sub["season"].astype(str) + ")",
            hovertemplate="%{text}<br>%{y:" + hover_format + "}<extra></extra>", showlegend=False))
    if metric == "ts_vs_league":
        fig.add_hline(y=0, line=dict(color=MUTED, width=1, dash="dot"),
                      annotation_text="League average", annotation_position="bottom left",
                      annotation_font=dict(size=12, color=MUTED))
    fig.update_yaxes(title_text=label, tickformat=tick_format)
    fig.update_xaxes(title_text="Decade")
    return _finish(fig, f"All-NBA players by decade: {label.lower()}", 460, legend=False)


# ---------------------------------------------------------------- claim 4: skill
def fig_skill(league, lo, hi, short):
    """Four league-wide skill measures in a 2 x 2 grid, each season colored by era."""
    data = league[(league["season"] >= lo) & (league["season"] <= hi)]
    panels = [
        ("ts_percent", "True shooting %", ".0%", ".1%"),
        ("league_x3p_percent", "3-point %", ".0%", ".1%"),
        ("league_ft_percent", "Free throw % (no defender)", ".0%", ".1%"),
        ("tov_percent", "Turnovers per 100 plays (lower is better)", ".0f", ".1f"),
    ]
    fig = make_subplots(rows=2, cols=2, subplot_titles=[p[1] for p in panels],
                        vertical_spacing=0.18, horizontal_spacing=0.1)
    symbols = np.where(data["season"].isin(short), "circle-open", "circle").tolist()
    for i, (column, title, tick_format, hover_format) in enumerate(panels):
        row, col = i // 2 + 1, i % 2 + 1
        fig.add_trace(go.Scatter(
            x=data["season"], y=data[column], mode="lines+markers", name=title,
            line=dict(color=BETWEEN, width=1.5),
            marker=_season_markers(data["season"], size=7, opacity=1, symbols=symbols),
            hovertemplate="%{x}: %{y:" + hover_format + "}<extra>" + title + "</extra>",
            showlegend=False), row=row, col=col)
        _short_line_band(fig, row=row, col=col)
        fig.update_yaxes(tickformat=tick_format, row=row, col=col)
    fig.update_annotations(font=dict(family=BODY_FONT, size=14, color=INK))
    fig.update_xaxes(range=[lo - 0.5, hi + 0.5])
    fig.update_layout(margin=dict(t=48))
    return _finish(fig, None, 580, legend=False)


# ---------------------------------------------------------------- claim 5: free throws
def fig_scoring_mix(mix, lo, hi):
    """100% stacked area of where points come from. Free throws sit on the bottom in ink
    so the size of that band is easy to compare; the other shot types stay grey."""
    data = mix[(mix["season"] >= lo) & (mix["season"] <= hi)]
    fig = go.Figure()
    for column, name, color in [("pts_ft", "Free throws", INK), ("pts_2", "Two-point shots", "#D5DAE1"),
                                ("pts_3", "Three-point shots", BETWEEN)]:
        fig.add_trace(go.Scatter(
            x=data["season"], y=data[column], name=name, mode="lines", stackgroup="points", groupnorm="percent",
            line=dict(width=0.5, color="white"), fillcolor=color,
            hovertemplate="%{x}: %{y:.1f}% of points<extra>" + name + "</extra>"))
    if len(data):
        last = data.iloc[-1]
        shares = [last["pts_ft"], last["pts_2"], last["pts_3"]]
        total = sum(shares)
        bottom = 0.0
        for share, name, color in zip(shares, ["Free throws", "Twos", "Threes"], ["white", INK, INK]):
            middle = (bottom + share / 2) / total * 100
            fig.add_annotation(x=last["season"], y=middle, text=name, showarrow=False, xanchor="right",
                               xshift=-10, font=dict(size=13, color=color, family=BODY_FONT))
            bottom += share
    fig.update_xaxes(title_text="Season", range=[lo, hi])
    fig.update_yaxes(title_text="Share of all points", ticksuffix="%", range=[0, 100])
    fig.update_layout(hovermode="x unified")
    return _finish(fig, "Where points come from", 470, legend=False)


def fig_foul_violin(drawing, lo, hi):
    """Split violin of free throw attempts per shot, by decade. Left half: every
    player-season with 1,000+ minutes, colored by decade. Right half: All-NBA stars in ink.
    A few extreme seasons above 1.0 are cut off so the bulk stays readable."""
    data = drawing[(drawing["season"] >= lo) & (drawing["season"] <= hi)].copy()
    fig = go.Figure()
    for decade, sub in data.groupby("decade"):
        label = f"{int(decade)}s"
        color = decade_color(decade)
        everyone, stars = sub[~sub["all_nba"]], sub[sub["all_nba"]]
        fig.add_trace(go.Violin(
            x=[label] * len(everyone), y=everyone["ft_rate"], name="Players with 1,000+ minutes",
            legendgroup="players", showlegend=bool(decade == data["decade"].min()), side="negative",
            line=dict(color=color, width=1.5), fillcolor=color, opacity=0.75,
            meanline=dict(visible=True, color=INK), points=False, spanmode="hard", scalemode="width",
            hoverinfo="y"))
        if len(stars) > 1:
            fig.add_trace(go.Violin(
                x=[label] * len(stars), y=stars["ft_rate"], name="All-NBA stars", legendgroup="stars",
                showlegend=bool(decade == data["decade"].min()), side="positive",
                line=dict(color=INK, width=1.5), fillcolor="rgba(22,32,46,0.12)",
                meanline=dict(visible=True, color=INK), points=False, spanmode="hard", scalemode="width",
                hoverinfo="y"))
    fig.update_layout(violinmode="overlay", violingap=0.2)
    fig.update_xaxes(title_text="Decade", categoryorder="category ascending")
    fig.update_yaxes(title_text="Free throw attempts per shot attempt", range=[0, 1.0])
    return _finish(fig, "How often players get to the line, per shot", 470)


# ---------------------------------------------------------------- explore
def fig_radar(rows):
    """Player comparison: each axis is a percentile among that season's qualified players.
    Each player is colored by the era of the season picked."""
    categories = [m[0] for m in RADAR_METRICS]
    # Players from the same era share a color, so each one also gets its own line style.
    dashes = ["solid", "dash", "dot", "dashdot", "longdash"]
    fig = go.Figure()
    for i, row in enumerate(rows.itertuples()):
        values = [getattr(row, f"pct_{m[1]}") for m in RADAR_METRICS]
        color = era_color(int(row.season))
        fig.add_trace(go.Scatterpolar(
            r=values + values[:1], theta=categories + categories[:1], name=row.label,
            fill="toself", fillcolor=color, opacity=0.45,
            line=dict(color=color, width=3, dash=dashes[i % len(dashes)]),
            hovertemplate="%{theta}: %{r:.0%} percentile<extra>" + row.label + "</extra>"))
    between_axes = 360 / len(categories) / 2
    fig.update_layout(polar=dict(
        bgcolor="white",
        angularaxis=dict(rotation=90, direction="clockwise", gridcolor=GRID, linecolor=BETWEEN,
                         tickfont=dict(size=13, color=INK)),
        radialaxis=dict(range=[0, 1], angle=90 - between_axes, tickangle=90 - between_axes, gridcolor=GRID,
                        tickvals=[0.25, 0.5, 0.75, 1.0], ticktext=["25th", "50th", "75th", "100th"],
                        tickfont=dict(size=10, color=MUTED), linecolor=GRID)))
    return _finish(fig, "Percentile among that season's players", 580)


def fig_explorer(data, selected_ids):
    """Linked scatter: efficiency against scoring. All-NBA seasons are colored by era,
    other players stay pale, and rows ticked in the table are labeled in ink."""
    fig = go.Figure()
    others, stars = data[~data["all_nba"]], data[data["all_nba"]]
    hover = "<b>%{text}</b><br>True shooting %{x:.1%}<br>%{y:.1f} points per 36<extra></extra>"
    fig.add_trace(go.Scattergl(
        x=others["ts_percent"], y=others["pts_per36"], mode="markers", name="Other players",
        marker=dict(size=5, color="#D5DAE1", opacity=0.6),
        text=others["player"] + " (" + others["season"].astype(str) + ")", hovertemplate=hover))
    fig.add_trace(go.Scattergl(
        x=stars["ts_percent"], y=stars["pts_per36"], mode="markers", name="All-NBA seasons (colored by era)",
        marker=_season_markers(stars["season"], size=8, opacity=0.9),
        text=stars["player"] + " (" + stars["season"].astype(str) + ")", hovertemplate=hover))
    if selected_ids:
        chosen = data[data["row_id"].isin(selected_ids)]
        fig.add_trace(go.Scatter(
            x=chosen["ts_percent"], y=chosen["pts_per36"], mode="markers+text", name="Ticked in the table",
            marker=dict(size=14, color="white", line=dict(width=3, color=INK)),
            text=chosen["player"], textposition="top center", textfont=dict(size=13, color=INK),
            hovertemplate=hover))
    low, high = data["ts_percent"].quantile([0.005, 0.995]) if len(data) else (0.4, 0.7)
    fig.update_xaxes(title_text="True shooting %", tickformat=".0%", range=[low - 0.01, high + 0.01])
    fig.update_yaxes(title_text="Points per 36 minutes")
    return _finish(fig, "Scoring against efficiency, every player-season", 520)
