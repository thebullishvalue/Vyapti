# Changelog

All notable changes to **Vyāpti** are documented in this file.

The format is based on [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

---

## [3.20.1] — 2026-12-31
### Fixed
- **The calendar's empty squares are empty again.** The days before the 1st and after the month's last were each drawn in a
  blue box, from 29 December. Only the highlighted day has a ring now.

## [3.20.0] — 2026-12-30
### Changed
- **The app opens in Slate.** It is the default in every app of the family, first on the switch, and what the browser draws before the page.
  Paper is one press away and stays chosen in the browser that chose it.
- **The look an earlier version kept is not used.** The old default was written down for everyone, chosen or not, and
  would have hidden the new one. Whoever wants Paper chooses it once more.

### Fixed
- **A number box's − and + are seen in both looks when they are off,** at the end of the box's range. They took their
  colour from the browser's own theme and were lost on the look that theme is not. A heatmap's ticks and
  the loading ring took theirs there too.

## [3.19.0] — 2026-12-29
### Changed
- **A page changes in one cut.** Each change went through an empty screen, with the footer thrown up it and the parts of the new page
  arriving one by one; the appearance changed in as many stages. Now the old picture stays until the new one is drawn,
  then gives way to it. Nothing fades or slides.
- **The menu marks a page at the press,** not when the server answers.
- **Nothing is washed out while it works.** A slow press faded the page to a third and back. It stays as it is; work past half a second
  is said by one still line at the top edge.
- **The first picture is light.** The app opened white, then black, then light.
- **A chart costs the browser far less to draw.** Some of the stylesheet's rules made it re-read the whole page for every label.
  They are written another way and look the same.
- **The appearance is changed by one drawing of the page.** Each press drew it twice, first in the old colours.
- **Less is sent.** The stylesheet goes without its notes, near half of it, and what the server sends is compressed.
### Fixed
- **A number being typed is not covered** by "Press Enter to submit form".

## [3.18.1] — 2026-12-29
### Changed
- **The band at the top shows more than one thing.** Beside the index it now gives relative breadth.
  On a phone they stand on two short lines; a warning about the data takes the second.
### Fixed
- **The footer stays in one place.** It stood wherever the page ended, so on a short page it was part way up the screen. It now
  rests at the bottom of the screen there, and at the end of a longer page.

## [3.18.0] — 2026-12-29
### Added
- **The band at the top says where you are.** With the sidebar folded it was empty. It gives the page's name, and once the
  summary bar has scrolled away it shows the index, its move and the state of the data,
  with a button back to the top. On a phone it keeps to what fits; a warning goes first.

## [3.17.2] — 2026-12-29
### Fixed
- **The name at the top of the sidebar has one shape in every app of the family:** the name, then one line under it. That
  line was in wide capitals, broke in two on most sidebars, and came within 5px of the « button. It now gives the
  name in its own script and what the app is; on a tablet's narrow sidebar, the script alone.
- **The « is in the middle of its button.**

## [3.17.1] — 2026-12-28
### Fixed
- **The note behind the small ? on a card is whole.** On a phone the left card's note ran 44px off the page. A note is
  now a little wider than its card, wherever the card stands.

---

## [3.17.0] — 2026-12-28
Every word on the pages was read beside the code that makes the figure. No reading, zone or record changed.
### Fixed
- **The Reading said "Custom Breadth is above Relative Breadth" when it was not.** The direction changes only past a gap of 0.005, and
  inside it the last one stands: on about one session in ten the sentence was untrue. It now says the two are too close to change it.
- **Momentum is said to be a 3-session average**, which it is. "The Relative A/D Ratio is positive" was untrue of the latest session on
  about one in three.
- **"What would change it" no longer names a turn already made.** With Custom Breadth already above, it said a turn would be Custom
  Breadth crossing above. It now names the move that would undo it.
- **The rail no longer says the record uses the full history**: it uses the years chosen under Judge against.
- "The index" is not said of the commodity, currency and ETF lists, which have none, nor that it "usually" did something the record
  states as an average. Overbought is "strong", not "stretched", and neutral is not "the normal range": in most markets breadth is
  overbought on half of all sessions.
- The Data page says the A/D line is counted from the window's first session, so it changes with the window. The sectors chart says when its
  last week is still open.
- "0th" and "100th percentile", "1 episodes" and "1 sessions ago" are gone. The start page counts the ETF list among the Indian choices.
### Changed
- **No line stands loose between panels.** Notes are at the foot of the table they explain, an empty table says what to do, and
  how the prices were read is one card on the Data page.
- When a run or a page fails, the page says what to do. The program's own error goes to the log.
- Every choice has a help note. The Constituents filter shows its name.
- Plainer words: "Average coverage", "Basket", "Average", "Std dev", "Counted".

## [3.16.1] — 2026-12-28
### Fixed
- **The log keeps to those who use the app.** Streamlit runs the app by itself every few minutes to see that it works, and
  each time read as a new visitor. The check is now said once, under the session `self`, and again only when its answer
  changes.

## [3.16.0] — 2026-12-28
### Added
- **The terminal says what was done with the app**, one line for each thing, always in the same columns: time, session, page,
  event, result, time taken, facts. Visits, pages, settings, runs, each data source and what was used instead, downloads and
  failures. A click that changes nothing adds no line, and nothing private is written.
### Fixed
- **An update no longer breaks a page that is open.** Streamlit dropped the app's code file by file while pages were still
  reading it, and a page could fail with a KeyError. Changed code is now read all at once, one page at a time. It replaces
  the app's own older way, which could still meet Streamlit's.

## [3.15.2] — 2026-12-27
### Fixed
- **"Today" is India's date everywhere.** NSE's archive, Yahoo's prices and the command line took it from the server's clock, which is a day
  behind from midnight to 05:30 IST: the command line then asked for the day before, and a holiday was remembered a day late.
- A live session in New York is still read when the date chosen is yesterday's in India, where midnight has passed.

## [3.15.1] — 2026-12-27
### Fixed
- **The age of the data is counted in NSE sessions.** Thursday's close read "T-3" on a Sunday after a holiday, with nothing newer to be had.
- On a phone the year stands under its month on a weekly chart. Beside it, the dates were tilted.
- **Wide tables**: a text column that starts past the edge of the frame runs on one line. Wrapped, it made every row tall for words nobody
  could see yet.
- **A date or a figure is not split at the end of a line.** "to 29 / Dec" and "₹2.72 / L" were. Now the whole of it moves down.
- A list in the cards of the start screen breaks after its dot. A line could begin with one.
- The date field reads day first (15/09/2026), as the rest of the page does.
- On the ETF 30, sentences say "ETFs", not "etfs".
- The note on the sectors chart says how its rows are ordered and what its greys mean.
- The upload box is as tall as its words, which had run out of it.

---

## [3.15.0] — 2026-12-27
### Changed
- **The page list, after Samhita's.** A page's row is as wide as the fields and buttons under it; it stood 8px in from both sides.
  The open page has a blue icon and a blue, heavier name on a soft ground, and no bar at its edge.
  The titles of the groups stand in line with the rest of the menu.

## [3.14.0] — 2026-12-27
### Fixed
- **A finger passing over a chart scrolls the page.** It zoomed the chart instead, and the page stood still. A tap shows the
  figures until the next touch. To move a chart by finger, press Zoom or Pan in its toolbar; press it again to scroll the page.
  A mouse works as before.
- **An iPhone or iPad no longer enlarges the page when a field is touched.** Safari does so for type under 16px, so under a
  finger every field is 16px. A computer keeps 14px.
- A chart's window, or Paper and Slate, tapped again stays chosen. None was marked.
- **The menu under a finger:** its close button works at the first tap, the button that opens it is a full finger wide and stands
  on a bar of its own, and on a small tablet held upright the menu closes once a page is chosen.
- On a tablet a message's title stands over its words, not beside them.

## [3.13.4] — 2026-12-27
### Fixed
- **Turning an iPad in Chrome.** The page could keep the width and height of the way it was held, with the rest of the
  screen blank, also when its tab was in the background at the turn. It now takes the window's own size in one step.
- An address ending in `?turncheck` shows a small box with the sizes the device reports, for checking this on a real one.

## [3.13.3] — 2026-12-27
### Fixed
- **Section titles are drawn at the weight they were made for.** They asked for 650, which was not loaded, and came out as 700.
- **₹, ▲ ▼, ≈, → and the name in Devanagari look the same on every device**, on the page and in tables. Neither face's usual files have them, so each device drew its own.
- **The family skill** checks both: every weight is loaded, and every sign has a face.

## [3.13.2] — 2026-12-27
### Fixed
- An error or a warning has no coloured edge, like the other messages. Four kinds had kept theirs.
- **Charts group figures as the page does.** A scale or a hover reads 1,30,000, not 130,000.
- A chosen item in a list shows its whole name where there is room, and a message stands level in its box.
- **The family skill** has what Samhita's pass taught.

## [3.13.1] — 2026-12-27 — *A second look*
### Changed
- The sectors heatmap has its colour scale above it, so a phone keeps the plot's width, and two-line names no longer touch.
- In Constituents the move the table is sorted by stands beside the symbol. After the long names it was past a laptop's edge.
- A count of improving sectors is not coloured as a gain.
- **The family skill** has what this pass taught.

### Fixed
- **On a phone the rail closes when you press Run.** It stayed open over the page, so the result was hidden behind it.
- **A figure is never cut in two.** On a 1280px laptop a long rupee amount dropped its last digit to a second line, and on
  a phone its sign stood alone above it. The row now takes the size at which its longest figure fits.
- A line never starts with a dot, and a plus or minus stays with its rupees.
- Greek letters keep their case in headings: σ had become Σ, which means a sum.
- A table one or two rows longer than its panel is shown whole, and an empty cell reads "—".

---

## [3.13.0] — 2026-12-27 — *Clear Sight*
### Changed
- **Easier to read, in both appearances.** Text stands at 7:1 or more against what it sits on (it was 4.5:1).
  Nothing is set under 12px: labels are 12, figures and tables 14, explanations 16. Pages are a little longer
  for it.
- **Cards you can see the edge of.** They stand clearly off the page in Slate and in Paper.
- **Four colours that mean something:** green up, red down, amber caution, blue for the app itself. A
  direction is never colour alone: the figure carries its sign or arrow as well.
- **The header is in order at every width.** What it is, its value and its status stand in one band, the facts
  in a row of cells under it. On a wide desk all of it is one line. The parts used to drop wherever the room
  ran out.
- **A chart's head is in order too.** Its words stand at the left and its status in the right corner, and a
  line of phrases breaks at a dot.
- **One ring on a list you are using.** A small blue pill stood beside the chosen values: the focus ring of
  the hidden typing field.
- Custom Breadth's line is violet, so it is not mistaken for Relative Breadth.
- **The family skill** has these rules, and a check for each fault found by eye.

### Fixed
- On a phone, figures stand two to a row, the first across both when the number is odd.
- A table longer than its panel ends half-way down a row, so it is plain there is more.
- **The tape can be paused** with its own button. It stopped only under a mouse, so a tablet could never stop
  it.
- Chart text that was set at 9 to 11px is 12.
- A long sector name on the heatmap takes two lines; on a phone it ran off the chart.

---

## [3.12.2] — 2026-12-26 — *The market you left it on*
### Changed
- **A refresh keeps the universe, the index and the years the record is judged on.** It used to come back at
  the default. Unlike a date it stays until you change it.

---

## [3.12.1] — 2026-12-25 — *Where you left it*
### Changed
- **A refresh keeps the chart window and the As of date**, as it already kept the appearance. The date lasts
  until the end of the day it was chosen on: tomorrow the app opens on tomorrow's date, not on an old one.

---

## [3.12.0] — 2026-12-25 — *The December look*
### Changed
- **Turning an iPad leaves no blank.** A row of figures that did not fit left the page empty beside it. It now
  divides evenly and fills its row at any width: five as three and two, never one alone. After a turn the page
  also asks Safari to measure it again, for when Safari keeps the zoom of the way it was held.
- **Message boxes have no coloured bar**: a hairline, a faint tint and the title in its colour, in every kind
  of box.
- **Tables sort** by a press on a heading, on the unrounded figure; a second press turns the order round and a
  third gives the table's own back. The first column stays in view when a table scrolls sideways.
- **A refresh keeps the appearance.** It used to come back in Paper whatever had been chosen.
- **Download CSV is** on the foot of the table it belongs to, not loose under it.

### Fixed
- A table's column headings have their full row (their top 8px were under the band above), and the chosen
  value in a select box stands in the middle (it was 4px high).
- The palest text, the status chips and the main button in Slate now reach the 4.5:1 that small text needs.
- A loss written with its currency sign, "-₹11,800", takes the proper minus in tables.

---

## [3.11.0] — 2026-12-25 — *The NIFTY indexes, from the exchange*
### Changed
- **The NIFTY indexes read NSE's own files, not Yahoo's**, for their constituents and for the index itself, as the
  whole market does. Yahoo lacked seven sessions in five years, had one that never took place, and on 24 Dec
  2026 had 308 of NIFTY 500's 499 stocks, still so on the 25th, so the reading stayed on the 23rd
  (Neutral 0.428). NSE's file reads the 24th: Oversold, 0.408.
- NSE's prices are not dividend-adjusted. Measured on five indexes over five years: Relative Breadth moves by
  0.001 on average, 98–99% of sessions keep their zone, and the zones' records are about the same.
### Added
- **"Provisional session".** Until NSE publishes a session in the evening, it is read from Yahoo's prices against
  NSE's last close, and marked. Tested on two past sessions: the same counts and index level as NSE's file.
- If NSE cannot be reached, the run falls back to Yahoo and says so.
### Note
- NIFTY 500 holds three REITs, which trade in a series the archive does not keep: they are listed as without prices.

---

## [3.10.0] — 2026-12-25 — *The second audit*
Every file read again from scratch, 3.9.0's own changes included, and each suspicion tested on real data.
NSE ALL's counts, zones and record are identical before and after.

### Fixed: the data
- **A company stays one company through a split.** NSE gives a security a new ISIN when it splits, and the
  archive read it as another company: about 280 companies in five years were cut in two. The earlier half had
  no industry (92 were missing from their sector's history), the later no month-ago price, and "3,086 listed
  over the history" was really 2,787. Five of the ETF 30 lost their history before a split, so that record
  starts in Dec 2021, not Jun 2022, and its oversold reading is now *Mixed*, not *Normal*.
- **Oil below zero.** WTI settled at −37.63 on 20 Apr 2020. Dividing by it counted the next day's rise as a
  127% decline, and both days distorted the commodity basket. A move to or from such a price is not counted.
- **Lumber and the yuan are back.** Yahoo has no history under `LBS=F` and `USDCNH=X`; they are `LBR=F` (from
  Aug 2022) and `USDCNY=X`.
- **An index that stops is not carried to the end of the record** as a market that never moved. Its last close is
  carried five sessions at most; an index with none at the end gives way to the basket.
- **Held back, but not for long.** 3.9.0 could keep a small index waiting ten sessions if a few of its names were
  suspended. At most two sessions are held back; a longer shortfall is read as it is.

### Fixed: the words
- The reading lists every crossing of the last two weeks. 3.9.0 still told only the latest of each kind.
- After a fall from overbought, a neutral reading could say "the move out of oversold is holding" because of an
  older crossing. It is read from the zone breadth left last.
- "It has not happened before in this history" was also said of a crossing less than a month old.
- "Higher 41% of the time, by −0.8% on average" is now "with an average move of −0.8%".

### Fixed: the app and the CLI
- **Re-run analysis runs again.** With nothing changed in the rail it showed the stored result.
- **A failed constituent fetch is no longer kept for an hour.** The substitute list, or a whole market with no
  industries, outlasted the outage. Refresh data now fetches constituents again too.
- **The CLI prints the notices the app shows** (substitute constituents, held-back day…), and `--universe
  "US Indexes"` without `--index` reads the S&P 500 instead of failing.

### Fixed: the archive
- A day NSE refuses still fails the run, but the sessions that did arrive are kept, so the next run does not
  download them all again.
- Two runs saving the same month in turn could replace it in the repository with fewer sessions. The second is
  now merged.
- An unreadable month in the repository is reported on the Data page; it used to end every run.

### Added
- **"Session still trading"**, a notice when a Yahoo market is read before its close.

### Checked, no change needed
- Yahoo's levels for the 13 NIFTY indexes read from it match NSE's own closes over ten years (largest
  difference 0.2%, on one day). No secret has been committed.
- CI lints the app's code, not the shared family skill under `.claude/`, whose scripts had failed it.

---

## [3.9.0] — 2026-12-25 — *The audit*
A full audit of the engine, the data and the pages against live data. What it found, and what changed:

### Fixed
- **A day still being published is no longer read as the market.** Yahoo publishes a day's bars unevenly:
  on 24 Dec 2026 it had prices for 308 of NIFTY 500's 499 stocks, which passed the 50% thin-session rule,
  so the latest reading (Oversold, 0.406) was taken off whichever 62% had arrived; the whole index read
  Neutral (0.428). A trailing session priced for fewer than 90% of the usual count is now held back, and the
  notice rail names the day and how many had come in.
- **NSE's weekend sessions are read.** NSE has traded on eleven weekend days since 2016 (Muhurat sessions,
  the 2020, 2025 and 2026 Budget days, disaster-recovery drills); the archive asked for weekdays only, so those
  sessions were missing from the whole market, the ETF 30 and the index closes. They are read now, and a
  recent weekend is always asked for, so a new one is found as it happens.
- **The record starts where its reference index does.** With the 5-year record, NIFTY TOTAL MARKET's first
  close (14 Oct 2021) came a week after the record's first session, so a few sessions counted in every zone's
  share with no index move to measure. The record now begins at the reference's first close.
- **The reading tells every crossing.** The last-two-weeks story used the cooled-down crossings the record
  counts, so on 24 Dec it said breadth "climbed out of oversold (5 sessions ago)" while also saying it had
  been below the line for 4 sessions: the fall back in came within the cool-down and was left out. The
  reading, the chart's markers and the Crossing Log now show every crossing; the log marks a repeat the
  record does not count again.
- **"No index price" only where there is an index.** The commodity and currency lists and the ETF 30 are
  measured on their basket by design, but the notice rail and the read card said Yahoo had no history for
  "this index". They say it now only for a universe that has an index of its own.

### Changed
- **NIFTY MIDCAP 100, SMLCAP 100 and MEDIA are judged against their own index**, read from NSE's index
  archive (Yahoo has no usable history for them), instead of their equal-weighted basket. The MIDCAP and
  SMALLCAP 100 are followed back through their March 2018 rename (they were "FREE FLOAT" before), so a
  10-year record keeps its index.
- The app's Yahoo path goes through the same loader as the command line, so the Data page names the
  benchmark's source ("Yahoo Finance · ^CRSLDX") as the CLI did.
- The exchange cross-check (`bhavcopy.summary`) counts company shares only, as the whole market does; with
  the ETFs in the store it had disagreed with the engine by some 370 a session. On 24 Dec 2026 it matches the
  engine exactly: 977 advances, 1,603 declines, 29 unchanged.
- The oversold low (or overbought high) in the reading covers the whole stretch, not only the part inside
  the chart window. A zone first read after the oscillators' warm-up is not counted as a crossing. The
  record's survivorship note names the universe's own constituents.

### Checked, no change needed
- **Corporate actions.** NSE's previous close is unadjusted (IRCTC's 1:5 split reads −77.9%, Nestlé's 1:10
  −90.2%), and the 35% rule catches those. Below 35%, the sharp clusters at −25% and −33% are penny stocks
  moving in ₹0.05 ticks (0.20 → 0.15), not bonuses; among stocks above ₹10, moves of 25–35% down that could be
  unseen corporate actions come to one every twenty sessions, which cannot move a count of some 2,600.
- **The engine against the exchange.** Advances, declines and unchanged for the latest session match NSE's
  own file exactly.
- **The record's arithmetic.** Episodes, the cool-down, forward returns and the verdict rules match what the
  Method page says.

---

## [3.8.9] — 2026-12-25 — *The corner, lined up*
### Fixed
- **The read card's corner lines up at tablet width.** With the rail open on a tablet, the corner (the record
  chip, what to do, and why) wrapped under the signal to the left edge, right-aligned inside its own width:
  the chip sat centred over left-set prose. It now keeps to the right edge, as on a desktop. Desktop and phone
  are unchanged.
- **Aarambh joins the family.** The README's family table lists twelve applications, Aarambh among them: fair
  value for the NIFTY 50 PE, how unusual the gap is, and what that has been worth.

---

## [3.8.8] — 2026-12-24 — *A bar named by default*
### Fixed
- **The shared default hover names a bar lying down.** A horizontal bar with no hover of its own was given the
  shared default, which formats the y value: on a bar lying down that is its name, so the hover printed "—"
  where the holding belonged (Samhita's Risk & Return Contribution read "— · −0.10%", fixed there in its own
  chart). The default now reads the figure from x and names the bar, "GOLDIETF: −0.28", so a chart added later
  without a hover cannot fall into it. Upright bars and hand-written hovers are unchanged.

---

## [3.8.7] — 2026-12-24 — *A bar hovers as itself*
### Fixed
- **A bar lying down hovers as itself.** A chart of horizontal bars took the shared x hover, which is headed
  by the x value: on a bar lying down that is its own length, so a hover read "7.237" over "Agriculture:
  7.2%". Such a chart now hovers one bar, named. A series named beside its hover reads "Read: −20", as every
  other line does, not Plotly's "Read : −20". Both rules sit in the shared chart helpers.

---

## [3.8.6] — 2026-12-23 — *Hovers in the family's hand*
### Fixed
- **A chart's hover reads as the family writes.** A date in a hover read as Plotly writes it, "Aug 11, 2026";
  it now reads "11 Aug 2026", "Mar 2026" for a monthly series, with the time for an intraday one, on every
  chart whose axis does not name its own format. A value that rounds to zero no longer carries a sign: "−0.00"
  and "+0.0%" read "0.00" and "0.0%", as in the family's tables. A value in the default hover keeps its
  thousands separator, "13,294.10" as on its axis, not "13294.10". The rules sit in the shared chart helpers,
  so every chart passes through them; they come from Vaaydo 7.5.1's Health chart. The breadth and A/D hovers,
  finished in Vyāpti's own formatter, take the same zero rule.

---

## [3.8.5] — 2026-12-16 — *Whole words on a button*
### Fixed
- **A button keeps its words whole.** A button's label broke anywhere once its column was narrower than one of
  its words, so a squeezed row could read "REFRES / H", "POSITI / ONS" or "BANKNI / FTY". A label now breaks only between
  words; a column holding a button may still shrink, but never below that button's longest word, and when a
  word cannot fit, the row wraps instead of squeezing it. The rule sits in the family's shared block, measured
  under every app's theme at 320, 390, 834 and 1024px in Paper and Slate.

---

## [3.8.4] — 2026-12-16 — *Checkbox on the line*
### Fixed
- **A checkbox's box sits level with its option.** Streamlit sets the box 4px under the top of its label,
  which centres a 16px box on a 24px line; the family's options are 12px type on an 18px line, so the box hung
  3.5px below its text and below the option's (?) mark. It now sits on the centre of the option's first line,
  1px down, worked out from the option's type size, with the option's line height set to match; a toggle's
  track moves the same way, and an option that wraps keeps its box on the first line.

---

## [3.8.3] — 2026-12-15 — *Legends under the chart*
### Fixed
- **Legends stay under the chart on a phone.** A legend was placed a fixed distance under the axis, in a 58px
  strip that holds one row. When it wrapped to two or three rows (a phone, and above all a phone turned to
  landscape) Plotly pulled it back inside the figure, over the lowest pane and its dates (the Engine's A/D
  Ratio pane), and after a turn it kept the room it had made at the old width. It now stands on the figure's
  bottom edge, and Plotly keeps room for every row it is drawn with, at every width and after every turn: one
  row sits where it did, just under the dates; more rows take their height from the plot.
- **No room kept for an x title that is not there.** Every chart without an x title was given an empty one,
  and Plotly keeps about 40px under the axis for any title but its own default, an empty one too. That room is
  gone: a chart ends under its dates as its margin says, and a legend sits just under them. A chart that has
  an x title keeps the title's room itself, so its legend sits under the title without the special case that
  used to move it.

---

## [3.8.2] — 2026-12-15 — *Oversold below 0.42, by choice*
### Changed
- **The oversold line is 0.42.** A deliberate trade: more episodes over a sharper edge. The zone, its crossings,
  its record, the sector heatmap's green, the narrative, The Read and the chart's shade (and its line) all use
  0.42; overbought stays above 0.50 and the midline at 0.46. What the trade costs, from 3.8.1's check: NSE ALL
  oversold is +0.8 points a month above normal and 5 points more often up (+1.2 and 9 at 0.40), on 29 episodes
  instead of 26; Neutral's record reads a little worse than normal. The guide records it under "Why 0.42".

---

## [3.8.1] — 2026-12-15 — *Oversold back at 0.40, as the data says*
### Changed
- **The oversold line is 0.40 again.** 3.8.0 moved it to 0.42; checked against the data, that weakens the one
  signal the system is built on. The sessions it adds (Relative Breadth 0.40–0.42) were followed by an ordinary
  month in NSE ALL (+0.2 points against any month, 2 points less often up) and the S&P 500 (+0.2, 5 points less
  often up), so the zone's edge thinned: NSE ALL oversold fell from +1.2 points of average and 9 points of hit
  rate above normal to +0.8 and 5; S&P 500 (ten years) from +1.9 and 4 to +1.2 and 1. Split in halves, 0.40
  beat 0.42 in the later half in all four markets checked (NSE ALL, NIFTY 500, NIFTY 50, S&P 500), and in both
  halves of NSE ALL. The move also turned Neutral's record "worse than normal" by moving its better sessions
  out, not because anything about Neutral changed.
- **Not tuned further.** 0.38 reads stronger still in NSE ALL (+1.9 points, 20 points more often up) but on 18
  episodes; the best line out of a sweep fits the past. 0.40 is the Aarambh line and holds up across markets.
- **The chart keeps the green shade to 0.42** (as 3.7.5), now with the solid oversold line at 0.40 inside it, so
  the zone's edge is where the zone is.

---

## [3.8.0] — 2026-12-15 — *Oversold below 0.42*
### Changed
- **The oversold line is 0.42, not 0.40.** Relative Breadth below 0.42 is oversold: the zone, its sessions and
  episodes, the turned-oversold and climbed-out crossings, the record of what the zone has meant, the sector
  heatmap's green, the narrative, The Read and the chart's shade all move to it. Overbought stays above 0.50;
  the midline stays at 0.46, still halfway between the two.
- **What it does to the record** (five years, 15 Dec 2026). NSE ALL: oversold on 17% of sessions instead of
  10% (29 episodes instead of 26), followed by +1.7% a month later, 63% up (was +2.0%, 67%), against +0.9%,
  60% for any month. NIFTY 500: 9% of sessions instead of 5% (27 episodes instead of 20), +2.1%, 66% up (was
  +2.6%, 69%). Neutral loses its best sessions to oversold, so its record now reads worse than normal in both
  (it read about normal).
- The 3.7.5 drawing-only shade is folded in: the shade is the zone again.

---

## [3.7.5] — 2026-12-15 — *The green shade to 0.42*
### Changed
- **The oscillator chart's green shade reaches 0.42.** The shade under Relative and Custom Breadth, and its
  edge line, are drawn up to 0.42 instead of 0.40. The oversold zone itself is unchanged: readings, crossings,
  the record and the sector heatmap still use 0.40.

---

## [3.7.4] — 2026-12-15 — *One input set*
### Fixed
- **One input set across the family.** Each app styled only the inputs it used, and any other input fell to
  Streamlit's static dark base: a near-black slab on Paper (a date picker in four apps, a multi-select in
  eight, a number's − and + in eight, a notes box in nine). The inputs an app did style disagreed between
  apps: white or grey fills (Vyāpti's As of was grey under a white Judge against), 34 to 40px tall, values at
  11, 12 or 16px. The shared block now carries one set for every app, used yet or not. A field is one bordered
  box, white on Paper and the recessed well on Slate, 40px tall, its value in the data face at 11px, the
  accent on focus; a number's − and + sit inside its box; a multi-select's values are quiet chips; the
  calendar is painted from tokens; a checkbox or toggle names its option in the reading face, with no square
  behind its (?). The set sits in a cascade layer, so no app's own field rule repaints a field, and Paper's
  white is a new `--well` token in LIGHT_TOKENS. In Vyāpti the rail's As of is white and 40px, as Judge
  against is (it was grey and 34px).

---

## [3.7.3] — 2026-12-15 — *The help mark at the label's scale*
### Fixed
- **The help mark at the label's scale.** Streamlit draws the (?) that a `help=` puts beside a control's label
  at 16px: a 13px ring beside the family's 9-10px uppercase labels, more than twice their capitals and the
  largest thing in a rail of quiet labels (Vyāpti's Judge against and As of showed it). It is drawn at 12px,
  the size of the family's own (?) on a metric card, centred on the label's line.

---

## [3.7.2] — 2026-12-15 — *The oscillator chart without the A/D line*
### Changed
- **Breadth Oscillators draws three panes, not four.** The A/D line pane (the line against its 50-session
  average) is gone from the chart. What is left is Relative & Custom Breadth with the index, the Relative
  A/D Ratio and the A/D ratio, which get the room it took. The A/D line itself is still worked out: the
  breadth trend in The Read and The Reading is taken from it, and the Data page lists it session by session.

---

## [3.7.1] — 2026-12-14 — *The archive note and the Home hovers, to the family's standard*
### Fixed
- **The archive's last save reads in IST.** The Data page's note gave the time of the last save from the
  server's clock with no zone: on Streamlit Community Cloud that is UTC, five and a half hours behind the IST
  the footer prints. The save is stamped in IST and the note says so ("last saved 14 Dec 19:41 IST").
- **The note counts its months.** "1 months" reads "1 month", and a repository whose first save is still on
  its way says so rather than "(0 months)". The repository's name and a failure's text are escaped, as the
  note is HTML.
- **Every Home hover reads as the tables do.** The A/D ratio's two traces carried their own hover, so Plotly
  wrote them "A/D Ratio : 0.35", with a space before the colon; they read "A/D Ratio: 0.35" as every other
  trace does. Relative and Custom Breadth showed two decimals (0.48) where the tables, the verdict and the
  Sectors hover give three (0.478), with the zones at 0.40, 0.46 and 0.50; they show three. The A/D line, a
  count, showed "−1970.00"; it reads "−1,970", as in the Data table.

---

## [3.7.0] — 2026-12-14 — *The archive kept across restarts*
### Added
- **NSE's archive can live in a private repository**, as Nivesa keeps its book (`breadth/remote.py`).
  Streamlit Community Cloud starts every redeploy and every wake from sleep on a fresh disk, so the whole
  market's first run downloaded five years of bhavcopies and index files from NSE again, minutes each time.
  With `[storage] github_repo` and `github_token` in the app's secrets (or `VYAPTI_STORE_REPO` /
  `VYAPTI_STORE_TOKEN`), a fresh server restores the archive from the repository in seconds and asks NSE only
  for the sessions published since the last save.
- **Saved month by month, in the background.** The archive is kept as one file per month (about 1 MB), so a
  day's save uploads only the current month, and a run never waits on GitHub. The first run on an empty
  repository uploads the whole archive once.
- **Nothing stored is replaced by less.** Each upload names the version it last saw; when another server saved
  that month first, the two are merged (sessions are only added) and the merge is uploaded. An unreachable
  repository leaves the run on the server's copy and NSE, and nothing is saved blind.
- **The Data page says where the archive is kept**: on the server's disk only, or in which repository, when it
  was last saved, and the last failure if there was one.

---

## [3.6.4] — 2026-12-14 — *Alerts in the family's type and colours*
### Fixed
- **An alert reads in the family's type.** Streamlit's alerts (an error, a warning, a note, a success) were
  given the family's type on their box, sans at the small size, but the message inside is Streamlit markdown,
  and its wrapper sets Streamlit's own 16px Source Sans between the box and the text, so every message read in
  Streamlit's type, off the scale. The message now takes the box's type.
- **An alert shows its kind.** The rules that colour an alert by kind keyed on a `kind` attribute Streamlit
  does not set (it marks the kind on an inner element), so none of them matched: every alert wore the same
  neutral edge and fill, and an error read like a success. They key on the inner mark now: an error takes the
  short colour, a warning the caution colour, a note the system colour, a success the long colour.

---

## [3.6.3] — 2026-12-08 — *Zero reads as zero*
### Fixed
- **A figure that rounds to zero reads as zero.** A table coloured a signed cell by its unrounded value:
  +0.004 printed as 0.00 took the gain colour, and a column of zeros could read as a split between gains and
  losses (Pragyam's Style Attribution showed one). A cell that shows zero now takes no colour and no sign
  ("−0.00" is "0.00", "+0.0%" is "0.0%"), in the shared table and in every column it sign-colours.

---

## [3.6.2] — 2026-12-06 — *Two runs at once*
### Fixed
- **Two runs reading the NSE archive at once both finish.** Each wrote the session store through one shared
  temporary file, and the second to finish found it already moved: `FileNotFoundError: sessions_v2.parquet.tmp`,
  and its run failed (found with the whole market and the ETF 30 run side by side, as two viewers would). Each
  writer now has its own temporary file; the replace stays atomic and the last writer's store stands. The
  index archive's store writes the same way.
- **Two sessions opening at once both load.** 3.6.1's stale-module check could run in a second session while
  the first was still importing the package, take the half-imported package (its stamp not yet set) for stale
  code and drop it, and the first session failed inside a dataclass (`AttributeError: 'NoneType' object has no
  attribute '__dict__'`) on a cold start or after a deploy. The check, the import and the stamp are one step
  under a process-wide lock (`app.import_project`); the second session waits and finds nothing to drop.
- Two tests reproduce both races, each with two threads held at the point of collision.

---

## [3.6.1] — 2026-12-06 — *An update applies whole*
### Fixed
- **A run after an update no longer fails with "_archive() missing 1 required positional argument:
  'fetched'".** The app runs with Streamlit's file watcher off, so each run re-reads `app.py` but keeps
  the engine and UI modules it had already imported. Code updated under a running server therefore ran
  3.6.0's `app.py` on 3.5's engine, whose archive loader called the progress hook the old way. Before
  importing them, the app now drops the project's modules (`breadth`, `ui`, `config`) whenever their
  files on disk are newer than what was loaded, so an update applies whole on the next run, with no
  restart. The family console is left loaded: importing it again would hook the terminal twice.

---

## [3.6.0] — 2026-12-06 — *The ETF 30, and the whole market's own index*
### Added
- **The ETF 30.** Thirty NSE ETFs, from the portfolio sheet in Samhita (`Summary Report.xlsx`: names and
  symbols only), as a universe under India Indexes, just above NIFTY 500. Read from NSE's bhavcopy archive
  by ISIN, not from Yahoo by symbol: twelve of the thirty have changed symbol (ICICINIFTY is NIFTYIETF,
  KOTAKMNC is MNC…), and Yahoo starts a renamed ETF on its new symbol's first day, so NIFTYIETF there
  reached back only to Sep 2026. Every one now keeps its history from listing. There is no published
  index of these thirty, so the record is measured on their equal-weighted basket. Their groups (Broad
  Market, Financials, Sectors, Themes, Precious Metals, International) are what each tracks.
- **NSE's index archive.** Every NSE index's daily close, read from the exchange's own files and kept in the
  same kind of disk store as the bhavcopies.
### Fixed
- **NSE ALL is judged against the whole market's own index.** It was measured against NIFTY 500, which
  the Data page's Index card and the command bar then named beside "NSE ALL", as though it were that
  universe's index. It is now judged against NIFTY TOTAL MARKET, the broadest index NSE computes, read from
  the index archive. That index begins in Dec 2021: a record reaching further back (the 10-year history) is
  judged against NIFTY 500 from the same archive, and the notice rail and the run log say so.
- **A session needs ten constituents trading.** The floor was relaxed to "everyone listed" whenever fewer
  than ten were listed, so a list whose first six members had listed read its breadth off six. It is now
  relaxed only for a universe smaller than ten altogether (none of today's): the ETF 30's record starts in
  June 2022, once ten of its ETFs had listed.
- The Index card says where its series comes from (Yahoo Finance and the symbol, or NSE's index archive).
### Changed
- **The archive keeps ETFs.** A v1 store held company shares only; the v2 store (`sessions_v2.parquet`) keeps
  ETFs too, so the first run after this release rebuilds it once (about three minutes). NSE ALL still counts
  company shares only. The v1 file is left where it was and can be deleted.

---

## [3.5.4] — 2026-12-04 — *Every number signed with a minus*
### Fixed
- **Every signed number carries the typographic minus** (−0.97, not -0.97), as the family writes them. It
  is applied where numbers reach the screen rather than at each f-string that makes one: Streamlit's
  markdown (`ui.theme.typographic_minus`, installed once; HTML-aware: only text and title tooltips change,
  never a style or script, never a hyphen after a digit or letter, so dates and tickers keep theirs),
  the shared table's cell formatter, and the chart panel (hover values, bar and heatmap text, legend names,
  annotations; a hover field Plotly would print with a hyphen is formatted in Python instead).
- **The landing's claim is on the type scale on a phone:** 19px (`--fs-xl`), not 1.25rem (20px).
- **Streamlit's Deploy button and ⋮ menu are gone** (`toolbarMode = "minimal"`), as across the family.

---

## [3.5.3] — 2026-12-01 — *A panel title keeps its words*
### Fixed
- **A panel title keeps its words.** A short title beside a long context shrank with it, so on a phone and an
  iPad the title broke mid-phrase (Sanket's *Sell · 3* read *Sell* above *· 3*; here and in Samhita, Swing and
  Arthagati too) while the context took the row. The title keeps its natural width; the context fills the rest of
  the row, or drops under the title when too little room is left. An empty right-hand slot no longer wraps onto a
  row of its own, which added 16px of empty band under the header. The shared fidelity block, in every member.

---

## [3.5.2] — 2026-11-30 — *A table's header on its panel*
### Fixed
- **A table's header sits on its panel's header band.** The table iframe began with 2px of top padding, a
  guard from before the panel header drew its own rule; it showed the panel's surface as a white strip
  between the grey header band and the grey column-header row of every table (plain on a phone: Vyāpti's
  Daily Breadth). The padding is gone and the iframe's height arithmetic follows it; the band's rule is the one line between them.
- **Re-run analysis is never under the appearance switch.** After a run the rail stands about 1,105px
  (five pages, Market, Index, Record and the button), so on a 900px desktop the family's pinned appearance
  switch covered Re-run analysis until the rail was scrolled. Vyāpti pins the switch from 1,120px tall;
  below that it is the rail's last item, under the button.

---

## [3.5.1] — 2026-11-29 — *India Market first*
### Changed
- **The app opens on India Market (NSE ALL).** It leads the rail's Universe list, so a new session reads the
  whole NSE main board unless another market is chosen; the rest of the list keeps its order. The CLI is
  unchanged: it still defaults to India Indexes · NIFTY 500, and now takes `--index` for any universe that
  offers a choice rather than for whichever two happen to come first in the list.

---

## [3.5.0] — 2026-11-29 — *The whole NSE main board*
### Added
- **NSE ALL: every company on NSE's main board.** A new universe, India Market · NSE ALL, read from
  the exchange's own daily files (the bhavcopy archive) rather than from an index's constituent list.
  It is point-in-time: each session counts the companies listed and trading that day, delisted ones
  included, so the record carries no survivorship gap (about 2,600 companies on a recent session,
  some 3,000 over five years). Advances and declines are each company's close against NSE's own
  previous close, so the counts are the exchange's: on 27 Nov 2026, 1,509 advances, 1,053 declines,
  32 unchanged, exactly as the file itself reads. Kept: series EQ and BE with Indian equity ISINs;
  left out: ETFs (they also trade as EQ), rights entitlements, SME boards and debt.
- **`breadth/bhavcopy.py`, the archive.** Both of NSE's layouts (UDiFF from July 2024, the legacy file
  before it) read into one shape; four polite workers with retries; one columnar store on disk, so the
  first five-year run takes about three minutes and every later one about three seconds, adding only the
  sessions since. A missing file older than five days is remembered as a holiday; a recent one is
  asked for again, since NSE publishes in the evening.
- The run shows the archive as it reads it (sessions read, sessions downloaded), and the run log's card
  states the universe as traded today and listed over the history.
### Changed
- **Coverage is judged against the companies listed that day.** A session was dropped as thin when fewer
  than half of every company the history had ever held traded; a point-in-time universe (or an index
  with recent listings) then read its early years as thin, because most of that union had not listed
  yet. Coverage now counts each company from its first print to its last.
- **No "Unclassified" sector.** A company without an industry counts in the market's breadth but forms no
  sector; for NSE ALL it would have been most of the market. The page says how many companies have one.
- The price series is named for what it is: NSE ALL is judged against NIFTY 500, and the tape, the
  chart's second axis, the Record's episode columns and the Data page's Index card say so (the card
  names the index and gives the Yahoo symbol under it).
- Counts above a thousand carry separators in the Read card and the reading ("1,509 advanced").
### Notes
- **Splits and bonuses.** NSE's previous close is not adjusted for them, so a move beyond 35% is set aside as
  a corporate-action or listing day: not counted, not in any return. About one stock-session in 5,000
  (695 in five years); the Data page states the number.
- **Industries cover part of the market.** NIFTY Total Market is the broadest NSE index that publishes one
  per company: about 750 of the ~3,000. The Sectors page says so.
- **Hosting.** NSE's archive is reachable from this environment; NSE is known to refuse some cloud
  servers, so whether a hosted app can reach it is untested. If it cannot, the run says NSE did not serve
  the files and every other universe is unaffected.

---

## [3.4.5] — 2026-11-25 — *Text keeps its size on an iPhone*
### Fixed
- **Text keeps its size on an iPhone.** iOS Safari enlarges the text of a block it judges too wide to read
  ("text autosizing"): a table that scrolls sideways with long lines in it was drawn with its prose
  columns, and their headers, at twice the size of the rest (found on Nivesa's Audit Trail). The page and
  every table's own iframe now keep the type scale as written (the shared fidelity block, and the table iframe's stylesheet).

---

## [3.4.4] — 2026-11-24 — *Help icons on Paper*
### Fixed
- **Help icons show on Paper.** A widget's (?) is a ring that Streamlit strokes with its own colour, near-white at
  60% from its static dark base, whatever colour the icon is given: on Paper the rail's hints beside Judge against and As of all but vanished.
  The family's fidelity block now makes the stroke follow the colour, the quiet ink, brighter on hover.

---

## [3.4.3] — 2026-11-24 — *The family's tab icon*
### Fixed
- **The browser tab carries the family's mark.** The tab showed Breadth's own line-only glyph, in a
  different blue and weight, while every other member shows Tattva's cobalt ring-and-line icon; it
  now uses the same bytes as theirs, so the family's tabs read as one set.

---

## [3.4.2] — 2026-11-23 — *The heatmap's hover*
### Fixed
- **The sector heatmap's hover says what the cell is.** It printed "%{customdata}": the value was
  handed to Plotly as a grid of numbers to place in the template, and under the family's unified
  hover a heatmap leaves that placeholder unresolved and prints it as text. Each cell's label is now
  written in Python ("0.478 · neutral", the reading and its zone) and the tooltip is one cell's
  (sector, week, Rel Breadth), not a unified box that repeated the week above it. Empty cells show
  no tooltip, and the time-series spike line no longer crosses the grid.

---

## [3.4.1] — 2026-11-23 — *The pages survive a restart*
### Fixed
- **A page link never goes dead.** Before a run there is nothing for the pages to show, and the
  app returned before registering them at all. A session that started on a page's address, or
  restarted under an open one (Streamlit Cloud reboots the app on every push to main, and wakes a
  sleeping app the same way), kept the old page links on screen for pages it had never
  registered: the next click showed the landing page, the address stayed where it was, and every
  link in the rail did nothing until the next run. The pages are now registered on every run,
  hidden before an analysis and each showing the landing page (or a failed run's notice), so every
  address resolves, the stale links go, and Run analysis returns the reader to the page they were on.

---

## [3.4.0] — 2026-11-23 — *Tables, the command bar, and every width*
### Changed
- **The Method page is the family's method panel.** Its four specifications (Counting, The
  Oscillators, Reads, The Record) were set in the data table, which never wraps: rules ran past
  the panel at 1440px (the Record table needed 1,342px of a 1,134px panel) and were cut mid-word on
  a phone. They are now Nishkarsh's System-page panels: a header band counting the rules, the term
  on the left, the rule as wrapping prose in the reading face, stacked under 640px. Each
  oscillator's role sits under its name.
- **The command bar holds short readouts.** It carried a sentence ("turned overbought 1d ago")
  under a long label ("Relative Breadth"), which outgrew its cell, put the bar on two rows at 1024px
  and three at 834px, and scattered its separators. It now reads Rel Breadth · Record · In zone
  (sessions the zone has held) · Window · As of, like every member's bar: one row at 1440px, a tidy
  second row below it. The Crossing Log keeps the history the sentence carried.
- **Daily Breadth fits its panel.** Twelve columns needed 1,190px of a 1,134px panel, so the last
  was cut. The screen uses the app's own short names (Rel Breadth, Rel A/D), states coverage as a
  percentage, shows ratios to two places and breadth to three (it mixed three and four), signs
  momentum, and gives the A/D line the same minus. The CSV keeps every column raw.
- **Every change is signed.** The Crossing Log, the Record's averages and episodes, the sector
  table and the constituents now show +3.63 and −2.71 rather than 3.63 and -2.71, so a column of
  moves reads the same as the rest of the family's.
- The Crossing Log says "Turned overbought", not "Breadth turned overbought" on every row; tables
  name Relative Breadth "Rel Breadth" as the bar and the axes do; chart axes and legend read A/D
  Ratio and A/D Line; the heatmap's scale is titled Rel Breadth, not "RB".
### Fixed
- **The Reading stands as a pair.** Its two cards were asked for with a wider gap than the family's
  two-column rule allows, so the second wrapped under the first and half the page stood empty. They
  sit side by side, at one height.
- **The window control keeps its choice on every page.** It held the choice in its own widget
  state, which Streamlit drops on a page that does not draw it: reaching Sectors from Record showed
  the control with nothing selected. The choice now lives in one session key that each page's
  control starts from and writes back, and clicking the chosen window cannot clear it.
- **The Constituents filter keeps a control's width** instead of spanning the page above its table.
### Checked
- Every page in Paper and Slate at 1440, 1280, 1024, 834 and 390px: nothing wider than the page,
  the family fidelity scan clean but for the family's scrolling-rail rule, type on the family's nine
  tiers in its two faces, and the family's spacing between every block.

---

## [3.3.0] — 2026-11-22 — *Into the family*
### Added
- **The family console.** `logger_config.py` is the console every member of the Pragyam family
  shares, byte for byte. A run now writes its trace to the terminal: the request (market, index,
  as-of date, record length), each stage as a numbered, timed step, a result card (as of, the
  universe and how much of it priced, history, zone, direction, the record's verdict, sectors, the
  last crossing), the page's notices, and the closing line with its time, warnings and errors.
  Before, a run printed nothing. A run served from the session's store is a replay and prints
  nothing; third-party output (yfinance, Python warnings) is routed into the run as dimmed lines
  instead of raw stderr; the masthead prints once per process.
- **Every stage on the progress card.** `build_analysis` takes an optional `progress(pct, key)`
  hook, and the card now walks all four phases: Resolving Constituents (Constituents), Downloading
  Prices (Price Data), Computing the Oscillators (Breadth Engine), Measuring the Record and Reading
  the Sectors (Record & Sectors), then Analysis Complete. Before, the last phase was only ever the
  100% frame, and the oscillators, record and sectors were one undivided step.
### Fixed
- **The rail's date input and calendar follow the appearance.** The stylesheet came from
  Arthagati, which has no date input, so only the inner field was styled: in Paper the field kept a
  near-black frame from Streamlit's static dark base, and the calendar opened near-black on a white
  page. The field is now the family's input well, the date reads in the data face, and the calendar
  is painted from the app's own tokens, weekday row and chosen-day disc included.
- **"Overbought is common here" is a note, not a warning.** The Read card drew it in the short
  colour (the line Arthagati uses for what argues against its call), while overbought is drawn in
  neutral ink everywhere else, because it has no record of mattering. It now reads in neutral ink;
  the red line is kept for a real risk ("oversold readings can deepen").
- **The landing page's engine panels have one-line headers.** "Relative Breadth" and "Direction &
  Momentum" with their kickers wrapped to two lines at 1440px and 1280px, so the three header bands
  stood at different heights. The panels are now Breadth · Direction · Record, each kicker in the
  same form (Claim · Confirmation · Check), one line at both widths, as in the rest of the family.
### Docs
- The README in the family layout, the detail in `docs/GUIDE.md`, the family's proprietary
  `LICENSE`, the family `.gitignore`, and this changelog, which takes over the release history the
  README carried.

---

## [3.2.1] — 2026-11-22 — *Verdict logic*
### Changed
- One evidence threshold used everywhere: episodes *and* sessions for zones, occurrences for
  crossings.
- A large hit-rate gap counts on its own.
- A MIXED verdict when the hit rate and the average move disagree.
- "Too few" names its actual shortfall.

---

## [3.2.0] — 2026-11-22 — *Vyāpti*
### Changed
- Renamed Market Breadth → Vyāpti and moved to this repository. Development up to here happened in
  `thebullishvalue/Breadth`; its full history is preserved in this one.

---

## [3.1.0] — 2026-11-22 — *The family interface*
### Changed
- Adopted the shared UI layer of Tattva, Arthagati and Pragyam: the Graphite design system with
  Paper/Slate appearances, tape / command bar / notice rail shell, `st.navigation` pages in house
  reading order, Tattva's read card, panel-anchored chart windows, the institutional table, and the
  family landing page.

---

## [3.0.0] — 2026-11-22 — *The Aarambh oscillators*
### Changed
- Rebuilt around the Aarambh oscillators. The zone is the headline; direction, momentum and the
  A/D-line trend support it.
- Evidence uses only real-time information and is sized by episode.
- A plain-language reading with "what would change it" replaces the indicator dashboard.
- Sectors are read with the same oscillator.
- An as-of date allows historical replay.

---

## [2.0.0] — 2026-11-22 — *Institutional indicator set*
### Added
- The institutional indicator set (superseded in 3.0.0; see the audit of v2.0 in the
  [guide](docs/GUIDE.md#why-it-is-built-this-way)).

---

## [1.9.0] — *Correctness audit*
### Fixed
- Correctness audit.
