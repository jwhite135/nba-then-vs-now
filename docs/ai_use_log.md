# AI use log (raw notes for the document's attribution section)

Keep adding to this as the project goes on. The class document itself must be
written by you; this file is only a record of what the assistant did.

Assistant: Claude (Anthropic), Sonnet 5.5, in the Claude app.

## Session 1 (Nov 29)

Prompts (summarized):
- Shared the final project assignment and slide deck, then all 13 lecture decks,
  the instructor's example scripts, and the project proposal. Asked for help
  completing the project.
- Uploaded the four Kaggle CSVs (team summaries, team stats per 100 possessions,
  player totals, end-of-season teams).

Help received:
- Compared the proposal against the grading rubric and flagged gaps: no concrete
  scraped dataset, too few distinct plot types, hosting risk.
- Profiled the CSVs and found cleaning issues: in-progress 2026-27 season,
  league-average rows mixed into team rows, ABA/BAA rows, traded players coded
  2TM/3TM, an empty 1954-55 Baltimore row, 3-point data missing before 1980.
- Wrote src/01_scrape_franchises.py (BeautifulSoup scraper for franchise history)
  and src/02_clean_merge.py (cleaning and merge), plus a test fixture.

Things I checked or changed myself (fill in):
-

## Session 1, continued (Nov 29)

- First scraper run (user's Mac) returned only 53 rows and the merge failed: the
  assistant had assumed the page links every historical team name to an
  abbreviation. Inspected the live page structure through the built-in browser
  and found those rows have names and season ranges only.
- Rewrote the scraper for the real layout and changed the franchise join to team
  name plus season window. Test data is a snapshot of the live table
  (tests/live_table_snapshot.txt).
- Assistant error to mention in the lessons section: it first said the
  1989-2002 Charlotte Hornets belong to the Pelicans franchise. The source (and
  the NBA's own convention since 2014) keeps that history with Charlotte.

Things I checked or changed myself (fill in):
-

## Session 3: dashboard build
- Assistant wrote prep.py, charts.py, app.py, assets/style.css, README.md, tests/smoke_test.py.
- Page verdict text is computed from the data (decade tables), not typed in by hand.
- Assistant could not run Dash/Plotly in its sandbox; tested callbacks with stand-in modules only. Real run is on my machine.
- Things I checked or changed myself (fill in):

## Session 4 (Nov 29): first real run, fixes, number check

Assistant: Claude (Anthropic), Opus 5.5, in Claude Code (desktop app), working
directly in my project folder.

Prompts (summarized):
- Shared the proposal, the assignment doc and slide deck, and the handoff notes,
  and asked for a plan to finish the project. Then: "Yes, start step 1" (rerun the
  pipeline, run the app, fix what breaks).

Help received:
- Found that data/raw/franchises_scraped.csv was missing from the project folder
  and reran both scripts. The scraper returned 104 team-name rows (53 franchises,
  30 active) and the cleaned CSVs came out byte-for-byte identical to before.
- Opened the app (real Dash 4.5.0 / Plotly 7.1.0) in a browser and clicked every
  tab and control: season slider, franchise menu, measure buttons, player picker,
  table sorting and row ticking. Nothing crashed and the console had no errors.
  The shaded short-3-point-line boxes render correctly on the dual-axis chart.
- Display fixes: radar legend covered an axis label and its tick labels sat on
  the Scoring axis (moved legend below, ticks between axes); threes chart legend
  overlapped its subplot title (moved below); added titles and axis labels to the
  availability, box, radar and explorer charts; franchise menu now lists only the
  30 franchises with 3-point-era data (it used to include teams like the Anderson
  Packers that have no points on the chart); tables show one decimal (58.0, not
  58); a CSS rule meant for the "Measure" heading was also bolding each radio
  option and making them wrap.
- Rechecked every number in the page text with a separate script that reads the
  raw Kaggle files directly (not prep.py). All matched within rounding; the only
  gap is 1980s 3-point % (page 27.8% from player totals, 28.0% from team totals).
- Pinned requirements.txt to the tested major versions for deployment.

Possible lesson for the document (only if it took me over 10 minutes): Dash 4 changed the RadioItems and
Dropdown markup (the dropdown search box is a separate field), so CSS written
against generic "label" selectors hit elements it was not meant for.

Things I checked or changed myself (fill in):
-

## Session 4, continued (Nov 29): claim 5, flopping and free throws

Prompts (summarized):
- Asked for other "the modern NBA is worse" claims that could be tested with data.
  The assistant suggested free throws / flopping, parity (superteams), stats
  inflation relative to league average, positionless play, and player movement,
  and ran quick numbers on the first three.
- "I like 1, let's add that into it. Make the claim that everyone just flops and
  gets to the free throw line now and how that's not the case comparing the eras."

Help received:
- prep.py: scoring_mix (share of points from free throws, twos and threes per
  season), foul_drawing (free throw attempts per shot for every player-season
  with 1,000+ minutes, flagged for All-NBA first/second team), and
  free_throw_summary (decade averages for the page text).
- charts.py: two new plot types. A 100% stacked area chart of where points come
  from, and a split violin plot of free throw rate by decade (all players on one
  side, All-NBA stars on the other).
- app.py: new "5. Free throws" tab with a computed verdict, updated executive
  summary, masthead and Next steps (new action item 2). Smoke test now has 17
  checks, all passing with real Dash/Plotly.
- Findings (1980s vs 2020s): free throws per shot 0.33 to 0.25; fouls per 100
  possessions 24.4 to 19.6; free throws 20% to 15% of points; the ten best foul
  drawers each season 0.64 to 0.56 attempts per shot. Stars take slightly more
  free throws per 36 minutes (6.8 to 7.5) but fewer per shot (0.41 to 0.38).
- First version of the area chart showed point totals and carried the
  short-3-point-line shading; changed to shares and removed the shading because
  the free throw decline was hard to see and the shading did not apply.
- Deviation from the proposal to mention: the proposal had four claims; a fifth
  was added late. Parity, relative star efficiency, and positionless play were
  considered and left as future work.

Things I checked or changed myself (fill in):
-

## Session 4, continued (Nov 29): claim 1 with defensive rating

Prompts (summarized):
- "For claim 1 couldn't I use defensive rating and other advanced metrics like
  that, rather than just offensive metrics? Or were those not tracked for
  earlier seasons?" Then: "Sure, sounds good, add that."

Help received:
- Explained that team defensive rating is in the data for every season since the
  1960s, but the league-average defensive rating always equals the league-average
  offensive rating (in this data they never differ by more than 0.18), so raw
  defensive ratings cannot compare eras. DBPM and defensive win shares are also
  scaled to each season's average, and tracking data only starts in 2013-14.
- Suggested comparing each team with its own season instead (defense relative to
  league average) and testing whether defense still separates teams and still
  decides games.
- prep.py: relative_defense (points per 100 better than that season's average)
  and defense_summary (decade averages of spread, best defense, correlation with
  winning percentage, steals plus blocks, forced turnovers).
- charts.py: fig_defense_vs_wins, a scatter of defense vs league average against
  winning percentage with a least-squares line per decade. The 1980s and 2020s
  show by default; the other decades can be turned on from the legend.
- app.py: claim 1 verdict changed from "Unproven" to "Not supported: defense still
  separates teams and still wins games"; overview and Next steps updated. Smoke
  test now has 20 checks, all passing.
- Findings (1980s vs 2020s): spread of team defenses 2.8 vs 2.9 points per 100;
  best defense 5.0 vs 6.2 better than average; correlation of defense with winning
  0.63 vs 0.77. Caveat shown on the page: steals plus blocks 13.9 to 12.6 per 100
  and forced turnovers 15.0 to 12.5 per 100 plays, mostly because offenses protect
  the ball better.

Things I checked or changed myself (fill in):
-

## Session 4, continued (Nov 29): holistic review and conclusion

Prompts (summarized):
- "Now do a holistic view of everything we're saying and the points as a whole.
  Is anything too much/too specific or not well-supported by the data and could
  be cut? Is it a good argument overall that can be tied together in a conclusion
  page, and if not what should be changed/re-thought?" Then: "Yes, make all changes."

Review findings (checked against the data before changing anything):
- The claims worked as five separate verdicts with no common thread. Proposed
  thread, which matches my proposal's intro: "different, not worse", with
  shooting skill as the main cause behind claims 1, 2 and 4.
- Claim 2's "relative spread" (std / mean) fell mostly because the 1980s average
  was tiny (4%), so it was a math artifact. Replaced with what each shot is worth:
  a three was worth 0.83 points per attempt in the 1980s against 0.99 for a two,
  and both are worth about 1.08 in the 2020s.
- Claim 3 said stars are "better" using raw true shooting, but stars beat the
  league by about 4 points in every decade, so the rise is league-wide. Also,
  All-NBA voting favors healthy players and a 65-game minimum began in 2024,
  which explains the 2024 bounce in the availability chart.
- Claims 1 and 4 both used 2 x 2 grids of the same kind of shooting lines.
- Checked and rejected: teams that shoot more threes do not get to the line less
  within a season (correlation near zero), so the page does not link claims 2 and 5.

Changes made:
- Claim 1: the 2 x 2 grid became one scoring line; text now gives the 1980-2015
  range (102 to 108 points per 100) instead of calling it flat.
- Claim 2: lower panel now shows points per three vs points per two; verdict
  "True, and it's the right shot"; third bullet shows the range of team 3-point
  rates (about 2-7% in the 1980s, 33-49% in the 2020s).
- Claim 3: new default measure "true shooting vs league average"; 65-game line on
  the availability chart; verdict "Half true: stars are as good as ever, but play
  less"; removed the unsupported line about rest and workload management.
- Claim 4: free throw percentage (no defender) replaced assists.
- Claim 5: removed the top-10 foul drawers bullet (the violin chart shows it).
- New Conclusion tab: scoreboard of the five verdicts, what ties it together,
  what the critics get right, what data cannot settle.
- Assistant's own mistakes caught while checking the page: first wording said a
  three has been worth at least as much as a two since the 1990s, but twos were
  slightly ahead in 2024-2026, so the wording was changed to decade averages.
- The local app crashed during the edits (Dash's debug reloader restarted while
  files were half-updated) and was restarted.
- Smoke test: 22 checks, all passing with real Dash/Plotly.

Things I checked or changed myself (fill in):
-

## Session 4, continued (Nov 29): front-end redesign

Prompts (summarized):
- "Can you use your frontend skill and do an extensive frontend re-design of this
  product. I don't want it to look vibe coded but I want it to be a lot more
  interactive and nice to look at. Include pictures as well as make the
  visualizations look better and an overall better presentation as a website."
- Answered four multiple-choice questions from the assistant: chose the "Then vs.
  Now" look, Wikimedia Commons photos plus original court drawings, one scrolling
  page instead of tabs, and decade quick buttons. Approved downloading five photos.

Help received:
- Wrote docs/design_plan.md first (palette, type, layout, principles), and checked
  it against generic AI-design defaults before building.
- Searched Wikimedia Commons, checked each photo's license and author, and rejected
  low-resolution files and one wrong match (a "Stephen Curry" result that was an
  Australian comedian). Downloaded five CC BY-SA photos (Bird 1985, Curry 2017,
  Jordan 1988, Jokic 2020, Magic about 1987) and credited each on the page.
- charts.py: a shared Plotly template ("eras") and a gold-to-cobalt season color
  scale applied to every chart. Non-era data (shot types, players vs stars, ticked
  rows) moved to ink and grey. Radar players also get distinct line styles.
- app.py: tabs replaced by one scrolling page: duotone photo hero, sticky season
  bar with decade buttons and a color key, side menu, a "box score" of 1980s vs
  2020s numbers for each claim, typographic verdicts, conclusion scoreboard,
  explore section, next steps, and a sources and credits footer.
- assets/: new style.css, scrollspy.js (highlights the current section in the side
  menu), three half-court SVG drawings made with code.
- Problems found while checking in the browser: a broad CSS selector turned the
  slider's year boxes solid dark; Dash 4 colors its controls through CSS variables
  (--Dash-Fill-Interactive-Strong), which is how the slider was finally restyled;
  the hero fade-in left the text invisible when animations did not run (hidden
  browser pane), so the animation was changed to movement only; long chart titles
  overflowed on phones.
- Smoke test: 23 checks, all passing. Checked desktop (1440 px) and phone (375 px).

Possible lessons for the document (only if they took me over 10 minutes): Dash 4's
component theming through CSS variables; animations that hide content by default.

Things I checked or changed myself (fill in):
-

## Session 4, continued (Nov 29): removing generated-looking patterns

Prompt: "Looks great, just focus on making it look less AI-generated and slop-like."

What the assistant found and changed:
- Every verdict repeated the numbers already shown in the box score above it ("in
  the 1980s" appeared 16 times in the page text, now 6). Verdicts now explain what
  the numbers mean instead of restating them, with two to four points each.
- Charts used legends where a person would label the lines. Line ends are now
  labeled directly (1980s and 2020s trend lines, league average, three vs two,
  season average, the three shot types in the stacked area), and the shorter
  3-point line band is named on the chart.
- The "different, not worse" slogan appeared three times; removed the decorative
  closing banner.
- Removed the "Verdict" label above each verdict, the outlined numerals (now solid
  and smaller), and the filler line "Where the data supports the critics, we say so."
- Two phrases rewritten because they were not something the data shows ("no rule
  change" for free throws, "about 65 games").
- Bug the assistant introduced and fixed: the league table is stored newest season
  first, so the first line labels landed at 1980 instead of the right edge.

Things I checked or changed myself (fill in):
-

## Session 4, continued (Nov 29): rewriting AI-sounding phrases

Prompts: "Look through the phrases in the website and note which ones use common AI
phrases or can sound AI-generated." Then: "Rewrite it to avoid these common
AI-sounding idiosyncrasies and I'll go back through it again afterwards."

What the assistant flagged and rewrote in app.py (page copy only, no data changes):
- "X, not Y" contrasts ("different, not worse", "down, not up", "less, not more")
  and short punchline sentences ("They don't:", "Teams are not clones.").
- Colon reveals ("One points to a real problem: ...") and reframes ("The fair
  test is ...", "The better question is ...").
- Every claim ending on a "cannot say" disclaimer; the claim 5 one was dropped since
  the setup already says flopping is not recorded.
- Verdict headlines cut to the plain verdict ("Not supported", "True", "Half true").
- Conclusion: heading is now "Conclusion"; the three "What ..." subheadings are now
  plain statements; the concede-then-pivot paragraph on taste was rewritten.
- Next steps: heading matches the side menu; consultant phrasing removed ("tackle",
  "invites an easy rebuttal", "worth engaging", "a deeper look", "close that gap").
- Curly quotes replaced with straight quotes.

Things I checked or changed myself (fill in):
-
