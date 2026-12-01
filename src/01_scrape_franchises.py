"""Scrape NBA franchise history from Basketball Reference.

Why: the Kaggle tables list teams by name and a three-letter abbreviation that
change whenever a team moves or is renamed (SEA -> OKC, NJN -> BRK). To draw one
continuous line per franchise we need a table that says which team names, and
which seasons, belong to which franchise.

Source page: https://www.basketball-reference.com/teams/
Output:      data/raw/franchises_scraped.csv
             one row per team name a franchise has used (an "era"), with the
             franchise ID and the franchise's all-time totals repeated.

How the page is laid out: each franchise has one main row (a link to
/teams/<ID>/, all-time totals) followed by one 'partial_table' row for each name
it has played under (name, first season, last season, no link). Franchises that
never changed name have only the main row, which then serves as their one era.

Usage:
    python src/01_scrape_franchises.py                  # download the page
    python src/01_scrape_franchises.py --html page.html # parse a saved page

The second form is the fallback if the site refuses the request: open the
page in a browser, save it as HTML, and point this script at the file.
"""
import argparse
import re
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup, Comment

URL = "https://www.basketball-reference.com/teams/"
HEADERS = {"User-Agent": "Mozilla/5.0 (university class project, single page request)"}
OUTPUT = Path("data/raw/franchises_scraped.csv")

# The site keeps one table for active franchises and one for defunct ones.
TABLE_IDS = {"teams_active": True, "teams_defunct": False}


def fetch_html(url):
    """Download one page, politely, and return its HTML text."""
    time.sleep(2)  # the site asks scrapers to stay under 20 requests a minute
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return response.text


def find_table(soup, table_id):
    """Find a table by id. The site sometimes hides tables inside HTML comments."""
    table = soup.find("table", id=table_id)
    if table is not None:
        return table
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        if table_id in comment:
            inner = BeautifulSoup(comment, "html.parser")
            table = inner.find("table", id=table_id)
            if table is not None:
                return table
    return None


def season_end_year(text):
    """Turn '1949-50' into 1950. The Kaggle data labels a season by the year it ends."""
    match = re.match(r"(\d{4})-(\d{2})", text or "")
    if not match:
        return None
    return int(match.group(1)) + 1


def to_number(text):
    """Convert table text to a float, or None when the cell is empty."""
    try:
        return float(text.replace(",", ""))
    except (ValueError, AttributeError):
        return None


def read_row(row):
    """Return a row's cells as {column name: text}. The page names every cell."""
    return {c.get("data-stat"): c.get_text(strip=True) for c in row.find_all(["th", "td"])}


def era_record(cells):
    """The fields that describe one team name (era)."""
    return {
        "team_name": cells.get("franch_name") or cells.get("team_name"),
        "league": cells.get("lg_id"),
        "first_season": season_end_year(cells.get("year_min")),
        "last_season": season_end_year(cells.get("year_max")),
        "games": to_number(cells.get("g")),
        "wins": to_number(cells.get("wins")),
        "losses": to_number(cells.get("losses")),
        "win_pct": to_number(cells.get("win_loss_pct")),
        "playoff_appearances": to_number(cells.get("years_playoffs")),
        "championships": to_number(cells.get("years_league_champion")),
    }


def parse_table(table, is_active):
    """Turn one franchise table into a list of era dictionaries."""
    franchises = []  # each: {"main": cells, "id": str, "eras": [cells, ...]}

    for row in table.find("tbody").find_all("tr"):
        classes = row.get("class") or []
        if "thead" in classes:
            continue  # repeated header row
        cells = read_row(row)
        if "partial_table" in classes:
            franchises[-1]["eras"].append(cells)
        else:
            link = row.find("a", href=re.compile(r"^/teams/[A-Z]{3}/"))
            if link is None:
                continue
            franchises.append({"main": cells, "id": link["href"].split("/")[2], "eras": []})

    records = []
    for franchise in franchises:
        main = franchise["main"]
        totals = era_record(main)
        # a franchise with no earlier names has only its main row
        for cells in franchise["eras"] or [main]:
            record = era_record(cells)
            record.update({
                "franchise_id": franchise["id"],
                "franchise_name": totals["team_name"],
                "franchise_games": totals["games"],
                "franchise_wins": totals["wins"],
                "franchise_losses": totals["losses"],
                "franchise_win_pct": totals["win_pct"],
                "franchise_playoff_appearances": totals["playoff_appearances"],
                "franchise_championships": totals["championships"],
                "is_active": is_active,
            })
            records.append(record)
    return records


def scrape(html):
    """Parse every franchise table found in the page."""
    soup = BeautifulSoup(html, "html.parser")
    records = []
    for table_id, is_active in TABLE_IDS.items():
        table = find_table(soup, table_id)
        if table is None:
            print(f"Warning: table '{table_id}' not found in the page")
            continue
        records.extend(parse_table(table, is_active))
    columns = ["franchise_id", "franchise_name", "team_name", "league", "first_season",
               "last_season", "games", "wins", "losses", "win_pct", "playoff_appearances",
               "championships", "franchise_games", "franchise_wins", "franchise_losses",
               "franchise_win_pct", "franchise_playoff_appearances",
               "franchise_championships", "is_active"]
    return pd.DataFrame(records, columns=columns)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--html", help="parse this saved HTML file instead of downloading")
    parser.add_argument("--out", default=str(OUTPUT), help="output CSV path")
    args = parser.parse_args()

    if args.html:
        html = Path(args.html).read_text(encoding="utf-8")
    else:
        html = fetch_html(URL)

    df = scrape(html)
    if df.empty:
        raise SystemExit("No rows found. The page layout may have changed.")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)

    active = df[df["is_active"]]["franchise_id"].nunique()
    print(f"Wrote {len(df)} rows to {out_path}")
    print(f"Franchises: {df['franchise_id'].nunique()} ({active} active, expected 30)")
    print(f"Team names (eras): {len(df)}")


if __name__ == "__main__":
    main()
