# NBA claims dashboard (CSCE 567 final project)

Tests five common claims that the modern NBA is worse than the 1980s and 1990s:
defense, three-point volume, star players, skill, and flopping / free throws.

## Run locally
    pip3 install -r requirements.txt
    python3 app.py
Then open http://127.0.0.1:8050.

## Rebuild the data (optional, cleaned files are included in data/clean)
    python3 src/01_scrape_franchises.py     # scrapes Basketball Reference franchise table
    python3 src/02_clean_merge.py           # cleans Kaggle files, joins franchises, writes data/clean

## Layout
- src/            scraping and cleaning scripts
- prep.py         loads clean data and builds the tables each chart needs
- charts.py       one function per figure (Plotly), plus the shared "eras" chart theme
- app.py          Dash layout (one scrolling page), page text and callbacks
- assets/         style.css, scrollspy.js (side menu highlighting), court/ drawings, img/ photos
- docs/           design_plan.md (visual design decisions), ai_use_log.md
- tests/          fixtures and smoke_test.py

## Design
Gold always means the 1980s and cobalt the 2020s, in every chart and photo. Fonts are
Big Shoulders Display and Libre Franklin, loaded from Google Fonts. See docs/design_plan.md.

## Photo credits
Five photos from Wikimedia Commons, each credited on the page (Sources and credits):
Larry Bird, Michael Jordan and Magic Johnson by Steve Lipofsky (CC BY-SA 3.0);
Stephen Curry by Cyrus Saatsaz (CC BY-SA 4.0); Nikola Jokic by All-Pro Reels (CC BY-SA 2.0).

## Deploy on Render
1. Push this folder to a GitHub repository.
2. Render: New > Web Service, connect the repo.
3. Build command: pip install -r requirements.txt
4. Start command: gunicorn app:server --workers 1 --threads 4 --timeout 120
   (one worker keeps memory under the free plan's 512 MB; render.yaml sets all of this)
5. After it is live, add your domain under Settings > Custom Domains.

## Custom domain with Cloudflare
In Cloudflare DNS add a CNAME record: name = the subdomain you want (for example nba),
target = your-service.onrender.com. Set the proxy to DNS only until Render verifies the domain.

## Data sources
- Kaggle: NBA Stats (Sumitro Datta), compiled from Basketball Reference
- Basketball Reference franchise index: https://www.basketball-reference.com/teams/
