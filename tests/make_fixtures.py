"""Build a test copy of the franchise page from a snapshot of the live table.

tests/live_table_snapshot.txt holds the rows of the real Basketball Reference
franchise tables as they appeared on 29 Nov 2026 (copied from the live page).
This script rewrites them as HTML using the same markup as the real page, so
the scraper can be tested offline against the real structure and data.

Snapshot columns, separated by '|':
    active|franchise_id|M (main row) or P (earlier name)|name|league|first|last|
    games|wins|losses|win_pct|playoff_years|championships

Run from the project root:  python tests/make_fixtures.py
"""
from pathlib import Path

HERE = Path(__file__).parent


def row_html(kind, fid, name, league, first, last, games, wins, losses, pct, playoffs, titles):
    stats = (
        f'<td class="left " data-stat="lg_id">{league}</td>'
        f'<td class="right " data-stat="year_min">{first}</td>'
        f'<td class="right " data-stat="year_max">{last}</td>'
        f'<td class="right " data-stat="years">1</td>'
        f'<td class="right " data-stat="g">{games}</td>'
        f'<td class="right " data-stat="wins">{wins}</td>'
        f'<td class="right " data-stat="losses">{losses}</td>'
        f'<td class="right " data-stat="win_loss_pct">{pct}</td>'
        f'<td class="right " data-stat="years_playoffs">{playoffs}</td>'
        f'<td class="right iz" data-stat="years_division_champion">0</td>'
        f'<td class="right iz" data-stat="years_conference_champion">0</td>'
        f'<td class="right " data-stat="years_league_champion">{titles}</td>'
    )
    if kind == "M":
        head = (f'<th scope="row" class="left " data-stat="franch_name">'
                f'<a href="/teams/{fid}/">{name}</a></th>')
        return f'<tr class="full_table">{head}{stats}</tr>'
    head = f'<th scope="row" class="right " data-stat="team_name">{name}</th>'
    return f'<tr class="partial_table">{head}{stats}</tr>'


def main():
    tables = {1: [], 0: []}
    for line in (HERE / "live_table_snapshot.txt").read_text().splitlines():
        if not line.strip():
            continue
        active, fid, kind, name, league, first, last, *rest = line.split("|")
        tables[int(active)].append(row_html(kind, fid, name, league, first, last, *rest))

    def table(table_id, rows):
        header = '<tr class="thead"><th>Franchise</th></tr>'
        return f'<table id="{table_id}"><tbody>{header}{"".join(rows)}</tbody></table>'

    html = "<html><body>" + table("teams_active", tables[1])
    # the real site sometimes places a table inside an HTML comment, so test that too
    html += "<!--" + table("teams_defunct", tables[0]) + "--></body></html>"
    (HERE / "sample_teams_page.html").write_text(html, encoding="utf-8")
    print("Wrote tests/sample_teams_page.html")


if __name__ == "__main__":
    main()
