# Design plan: "Then vs. Now"

Subject: the decades-long argument over whether the NBA was better in the 1980s.
Audience: fans who already hold an opinion. Job: walk them through five claims in
order, fast enough to present in five minutes, and let them check the evidence.

## Core idea

Every visual choice is built on one matchup: the 1980s against the 2020s. One color
always means the 1980s and another always means the 2020s, in the photos, the big
numbers and every chart. Seasons in between fade through grey. A reader learns the
code once, in the hero, and can read every chart after that without a legend.

Gold and cobalt were picked because they stay distinct for the most common kinds of
color blindness (blue and yellow are the pair red-green color blindness keeps).

## Tokens

Color
- Ink      #16202E  text, axes, the verdicts
- Paper    #FFFFFF  page and chart background
- Wash     #EEF1F5  bands behind the control bar and verdicts
- Gold     #E2A010  the 1980s (fills and markers); #8A5D00 when used as text
- Cobalt   #1F4FD8  the 2020s
- Between  #B9C0CB  the 1990s to 2010s; supporting data

Type
- Big Shoulders Display (700 to 900): headlines, claim numbers, the era numbers.
  Condensed and athletic, drawn from Chicago's industrial signage.
- Libre Franklin (400 to 600): body text, labels, tables. Franklin Gothic is the
  traditional sports-page and box-score face.
- Scale: 17 px body, 1.6 line height, 68 character measure; headlines step up by 1.25.

Layout
- Hero: two duotone photos (Bird 1985 in gold, Curry 2017 in cobalt) facing each
  other across the headline.
- Below the hero: a sticky control bar with the season slider, decade buttons and a
  gold-to-cobalt key.
- Body: a left rail listing the sections (the claims are numbered because they are
  argued in order) and one reading column. Text is left aligned; charts use the
  full column width.
- Each claim: number and quoted claim, one picture (photo or court drawing), a short
  setup, the 1980s vs 2020s number pair, the chart, the verdict.

Principles
- Color means era, nothing else. Verdicts are set in ink and carried by their words.
- One bold element: the duotone photo matchup. Everything else stays quiet.
- One motion moment: the two hero photos slide in to meet the headline on load.
  Nothing else animates on its own; reduced-motion settings turn it off.
- No cards, no pill chips, no all-caps labels.

## Checked against generic defaults

- Rejected a dark scoreboard look: a near-black page with one bright accent is a
  common default, and it hurt chart readability.
- Rejected red, teal and amber verdict chips: they competed with the era colors and
  looked like a template. Verdicts are now typographic.
- Rejected tabs: a single scrolling page presents better in five minutes and hides
  nothing.
