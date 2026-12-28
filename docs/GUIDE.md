# Vyāpti · Guide

How Vyāpti reads breadth, how its record is worked out, and why it is built this way. The
[README](../README.md) is the overview; this is the detail.

## The Interface

The interface is the Pragyam family's, shared by all twelve members. Its UI layer (`ui/theme.css`, `ui/theme.py`, `ui/components.py`, `ui/format.py`) is adopted whole from Arthagati, so Vyāpti reads as one more instrument from the same terminal. Its terminal output is the family
console (`logger_config.py`), so a run reads the same in the terminal as any other member's:

- **"Graphite" design language:** Inter for prose, JetBrains Mono for every figure.
- **Semantic colour only:** green is long, red is short, amber is caution, cobalt is the system.
- **Flat panels**, with **Paper (light)** and **Slate (dark)** appearances. The light theme is a token swap, not a second stylesheet.

**Shell (identical on every page):** ticker tape (the index and every sector's equal-weighted level) → command bar (instrument · zone, index level and change, Rel Breadth, record, sessions in the zone, window, as-of, freshness chip) → notice rail (caveats such as substitute constituents, a session still trading, no index price or missing prices; the CLI prints the same ones).

**Rail:** brand → Market (universe, index) → Record (history to judge against, as-of date) → Session (Run, Refresh data, Start over) → Appearance. Global controls live in the rail; the chart window lives in the header of the chart it reframes.

The Read follows Tattva's anatomy:

1. One statement: the Relative Breadth zone.
2. Whether that zone's record in this index supports leaning on it (better / about / worse than normal, or no record).
3. Five evidence rows: Relative Breadth, direction, momentum, the latest session and the breadth trend. Each bar places its reading in its own history. Evidence is shown, never added into a score.

**Colour carries a claim.** Green marks the oversold zone, the reading whose record has mattered. Overbought has no record of mattering, so it is drawn in neutral slate rather than a warning colour.

## The Oscillators

Each session, every constituent that traded is counted as advancing, declining or unchanged. A constituent that didn't trade is not counted (its previous close is carried across gaps of up to 2 sessions). Sessions where fewer than max(10, 50% of the constituents listed that day) reported are dropped (a list smaller than 10, all of it).

| Oscillator | Definition | Role |
|---|---|---|
| A/D Ratio | A / D (A when D = 0) | Today's session |
| Custom Breadth | EMA of A/(A+D), `C = 2/(10+1)`, seeded with the first 10-session SMA | Fast breadth line |
| Relative Breadth | `(Z + Custom Breadth) / 2`, Z = mean of its 2, 3, 5, 8, 13, 21-session SMAs | **Zone:** oversold < 0.42, overbought > 0.50 |
| Relative A/D Ratio | `(d + mean(SMA₂(d), SMA₃(d), SMA₅(d))) / 2`, d = daily change in A/D Ratio | Momentum confirmation (3-session average sign) |
| A/D Line | Cumulative net advances | Longer trend: above or below its 50-session average. Read in the evidence rows and listed on the Data page; not drawn on the oscillator chart |

**Direction** is *improving* when Custom Breadth is above Relative Breadth and *deteriorating* when below. A gap of more than 0.005 is needed to flip it, so a tiny crossing doesn't flicker the reading. Inside that gap the last direction stands, and the reading says the two lines are too close to change it.

Colours: **green** = oversold (and positive momentum), **red** = negative momentum, **neutral slate** = overbought (it makes no claim), **cobalt** = Relative Breadth, **steel** = Custom Breadth.

## How "What It Has Meant" Is Worked Out

- **Zones:** every session in the history is grouped by its zone, and the index's return over the next 21 and 63 sessions is measured.
- **Crossings:** measured from the day Relative Breadth crossed 0.42 or 0.50. A repeat crossing within 10 sessions isn't counted again; it still happened, so the reading tells it and the Crossing Log lists it, marked as a repeat.
- **Sample size** is stated in *separate episodes*: zone stretches with fewer than 10 sessions between them count as one. Sessions inside one episode aren't independent evidence.
- **Enough evidence:** a zone needs at least 5 episodes *and* at least 20 sessions with a month of follow-through; a crossing needs at least 8 past occurrences with a month of follow-through. Otherwise the page says "too few cases" and quotes no percentage. (A handful of sessions cannot carry one: 3 of 9 reads as "33%".)
- **Verdict** compares the one-month figures with all sessions in the same history. The average move *leans* once it differs by 0.5 points, and the hit rate once it differs by 3 points.
  - **Better / worse than normal:** both lean the same way, or one leans by a lot (1.5 points of average, or 15 points of hit rate) while the other doesn't lean.
  - **Mixed:** the two lean opposite ways, for example rising less often but by more. This is said, not averaged into "normal".
  - **About normal:** anything else.
- **No look-ahead.** Every figure uses only what was known on the day.
- **Limits.** An index's history uses its current members, so names that have since left the index are missing (survivorship bias). NSE ALL has no such gap: it is point-in-time, each session counting the companies listed that day, delisted ones included. Past patterns are evidence, not a guarantee.

## Why It Is Built This Way

*The audit of v2.0, Nov 2026.*

v2.0 surrounded the oscillators with a composite Health Score, McClellan, TRIN, % above moving averages, new highs/lows and a signal table. Checked against five years of NIFTY 500 and S&P 500 data:

- **The Health Score's labels were contradicted by its own evidence.** "Washout" (shown red) was followed by the *best* month in both markets (+4.0% / +5.2%, 82–83% up). "Healthy" (shown green) was among the worst. Removed.
- **The Relative Breadth oversold zone holds up in both markets.** Oversold sessions (below 0.40, the line then): NIFTY 500 +2.3% one month later (68% up), S&P 500 +3.4% (77% up), against about +1.1% (62–66%) normally. The system is built on this.
- **Overbought is not a sell signal.** Overbought sessions and crossings performed about like any other time. Relative Breadth was above 0.50 on 50% (NIFTY 500) to 67% (S&P 500) of sessions, so the 0.50 line is crossed 10 or more times a year. The page says so rather than treating every crossing as news.
- **Why 0.42** *(Dec 2026)*. The oversold line is 0.42, a deliberate choice of more episodes over a sharper
  edge. Against 0.40 it adds the sessions between 0.40 and 0.42 (NSE ALL: 29 episodes instead of 26, 17% of
  sessions instead of 10%), which were followed by a roughly ordinary month in NSE ALL and the S&P 500 and a
  good one in NIFTY 500. The zone's edge is therefore thinner than at 0.40 (NSE ALL: +0.8 points a month above
  normal and 5 points more often up, against +1.2 and 9 at 0.40) but still clearly positive, on more cases.
  Neutral loses those sessions, so its record reads a little worse than normal. Each index is judged on its
  own record at this line, so where the edge is thin the page says so.
- **Short-term direction flips every 4–5 sessions,** so it is commentary, not the headline.
- The other v2.0 indicators either duplicated the oscillators (McClellan is also an EMA spread of net advances) or added jargon without changing the reading. They were removed. The zone is the headline, and the remaining reads support it.

## Universes

| Universe | Constituents | Compared with |
|---|---|---|
| India | 16 NIFTY indexes from the NSE index files, and the **ETF 30** (below). If NSE is down: Wikipedia for NIFTY 50/NEXT 50/100/500; other indexes fall back to a flagged large-cap list. | The index's own level. Constituent prices and the index both come from NSE's archives, like the whole market's (the MIDCAP and SMALLCAP 100 followed back through their March 2018 rename from "FREE FLOAT"); see below |
| US | S&P 500, Dow Jones, NASDAQ 100 from Wikipedia (the Dow has a built-in fallback) | `^GSPC`, `^DJI`, `^NDX` |
| Commodities | 24 futures in 6 groups | Equal-weighted basket |
| Currency (vs USD) | 16 currencies, all measured against USD (USD-quoted pairs inverted); crosses excluded | Equal-weighted basket |
| India Market · **NSE ALL** | Every main-board company, read session by session from NSE's daily bhavcopies (series EQ and BE; no ETFs, rights entitlements or SME boards). Point-in-time: about 2,600 companies trade on a recent session and some 3,000 were listed over five years | NIFTY TOTAL MARKET, the broadest index NSE computes, read from NSE's daily index archive (Yahoo carries no whole-market index). Its history starts in Oct 2021; a record reaching further back is judged against NIFTY 500 from the same archive, and the notice rail says so |
| India Indexes · **ETF 30** | Thirty NSE ETFs from the Samhita portfolio sheet (`Summary Report.xlsx`, names and symbols only), read from the bhavcopy archive by ISIN | Their equal-weighted basket: there is no published index of these thirty |

Sector breadth uses NSE industries, GICS/ICB sectors from Wikipedia, or the commodity/currency groups. Only sectors with at least 5 members are shown. For NSE ALL the industries come from NIFTY Total Market, the broadest NSE index that publishes one: about 750 companies. The rest count in the market's breadth but in no sector.

**ETF 30, in detail.** Twelve of the thirty have changed symbol (ICICINIFTY is now NIFTYIETF, KOTAKMNC is MNC…). Yahoo starts a renamed ETF on its new symbol's first day, so NIFTYIETF there reaches back only to Sep 2026; read by ISIN from NSE's archive, every one keeps its history from listing, through a split too (below). The ETFs listed over several years, and a session needs at least 10 trading, so the record starts in December 2021. Their groups (Broad Market, Financials, Sectors, Themes, Precious Metals, International) are what each tracks; only groups of five or more form a sector.

**NSE ALL, in detail.** Each session's file gives every company's close and the exchange's own previous close, so a company is counted against the price NSE recorded before, even after days without a trade. That previous close is not adjusted for splits and bonuses (a 10-for-1 split reads as −90%), so a move beyond 35% is set aside as a split, bonus or listing day: not counted, and not part of any return. That is about one stock-session in 5,000; the Data page states the number. A session's coverage is judged against the companies listed that day, not every company the history has ever held. The archive is read from NSE once and kept in one columnar store (`~/.cache/vyapti/nse_bhavcopy`, about 35 MB for five years, ETFs included); NSE's daily index closes are kept the same way; a missing file older than five days is remembered as a holiday, a recent one is asked for again. NSE has also traded on eleven weekend days since 2016 (Muhurat sessions, three Budget days, disaster-recovery drills); those are read too, and a recent weekend is always asked for, so a new one is found as it happens.

**The NIFTY indexes, in detail.** Until 3.11 their prices came from Yahoo. Over five years Yahoo lacked seven NSE sessions, had one that never took place (15 Jan 2026, a holiday), and published some days hours late in part. NSE's prices are not adjusted for dividends, so an ex-dividend day counts as the small decline it was on the screen, as in the exchange's own published counts. Measured on five indexes, that moves Relative Breadth by 0.001 on average, leaves 98–99% of sessions in the same zone and every zone's record about the same. NSE publishes a session's file in the evening; before that, the session is read from Yahoo against NSE's last close and marked "Provisional session". If NSE cannot be reached, the run falls back to Yahoo and says so. REITs trade in a series of their own that the archive does not keep, so the three in NIFTY 500 are listed as without prices.

**A split changes the ISIN.** NSE gives a security a new ISIN when it splits or changes face value (IRCTC: INE335Y01012, then INE335Y01020), which happened to about 280 companies in five years and to five of the ETF 30. The two are joined into one history: by issuer for a company, by symbol and an unbroken handover for a fund. The market's counts do not depend on it; sector histories, the month's move and the ETF 30's record do.

Caching: constituents 1 hour, prices 5 minutes; the NSE archive on disk, extended a session at a time. Failures are never cached.

**A day still being published is held back.** Yahoo, which serves the US, commodity and currency lists and an Indian session NSE has not published yet, publishes a day's prices unevenly: on 24 Dec 2026 it had 308 of NIFTY 500's 499 stocks for hours after the close, and a reading taken off them read Oversold (0.406) where the whole index read Neutral (0.428). A last session priced for fewer than 90% of the usual number of constituents is therefore not read yet; the notice rail says which day and how many had come in. NSE's own files are complete when published and need no such rule. At most two sessions are held back: a shortfall that lasts longer is a real one, and is read.

**A session still trading is said to be.** Run before the close, a US, commodity or currency list reads that moment's prices as the day's. The reading is shown with a "Session still trading" notice.

## Keeping the archive

Streamlit Community Cloud keeps no files: every redeploy and every wake from sleep starts on a fresh disk, and
the NSE archive would be downloaded again from the exchange (several minutes). As Nivesa keeps its book, Vyāpti
can keep the archive in a **private GitHub repository**:

- **On a fresh disk**, the first NSE run lists the repository's month files, downloads them (about 55 MB in
  66 files for five years, read in parallel in seconds), and asks NSE only for the sessions published since the
  last save.
- **After a run that added sessions**, every month the repository holds fewer sessions of is uploaded in the
  background (normally one file: the current month, about 1 MB), with the holiday list. A month's past
  sessions never change, so the files that are already there stay as they are.
- **Nothing stored is replaced by less.** Each upload names the version it last saw. If another server saved
  that month first, the two are merged (sessions are only ever added) and the merge is uploaded.
- **If the repository cannot be reached**, the run goes on with the server's own copy and NSE, and saves
  nothing until it can read the repository again. The Data page says where the archive is kept.

The repository holds `archive/sessions_v2/YYYY-MM.parquet` (equities), `archive/indices/YYYY-MM.parquet`
(index closes) and a `holidays.txt` in each. The first run on an empty repository uploads the whole archive
once, in the background.

To set it up:

1. Create an **empty private repository**, e.g. `vyapti-data`.
2. Create a **fine-grained personal access token** with access to that repository only and the permission
   *Contents: Read and write*.
3. In the app's settings on Streamlit Community Cloud (*Secrets*), add:

   ```toml
   [storage]
   github_repo  = "owner/vyapti-data"
   github_token = "github_pat_…"
   # path   = "archive"   # folder in the repository (default)
   # branch = "main"      # default: the repository's default branch
   ```

Locally, `.streamlit/secrets.toml` (ignored by git) takes the same block, or set `VYAPTI_STORE_REPO`,
`VYAPTI_STORE_TOKEN` (and optionally `VYAPTI_STORE_PATH`, `VYAPTI_STORE_BRANCH`), which the CLI also reads.
Without these settings the archive lives on the server's disk only, as before.

## Aarambh Spreadsheet Correspondence

| Spreadsheet Column | App Column | Formula |
|---|---|---|
| `A/(A+D)` (Col C) | Derived internally | `Advances / (Advances + Declines)` |
| `BREADTH` (Col J) | `Custom_Breadth` | EMA of A/(A+D), smoothing constant `2/(10+1)` |
| 2D–21D MAs (Cols K–P) | Intermediate | Fibonacci-period SMAs of Custom Breadth |
| Avg of MAs (Col Q) | Z | `mean(MA2, MA3, MA5, MA8, MA13, MA21)` |
| `REL_BREADTH` (Col R) | `Relative_Breadth` | `(Z + Custom_Breadth) / 2` |

## Project Layout

| Path | Purpose |
|---|---|
| `app.py` | Shell: rail, run, tape, command bar, notice rail, navigation, footer |
| `config.py` | Product identity, chart windows, record options |
| `ui/theme.css`, `ui/theme.py`, `ui/components.py`, `ui/format.py` | The family's shared UI layer (vendored from Arthagati) |
| `ui/verdict.py` | The Read card's content, built from an analysis (pure) |
| `ui/charts.py` | The engine stack and sector heatmap, in the family's chart grammar |
| `ui/tabs/` | Landing, Breadth Engine, Record, Sectors, Data, Method |
| `cli.py` | The same reading as text or JSON, optional CSV |
| `breadth/indicators.py` | Oscillators, zone, direction, momentum, A/D-line trend, sector and stock snapshots |
| `breadth/study.py` | Episodes, zone and crossing evidence, verdict |
| `breadth/narrative.py` | The reading and "what would change it" text |
| `breadth/notices.py` | The caveats shown in the notice rail and printed by the CLI |
| `breadth/remote.py` | The archive's home in a private repository |
| `breadth/pipeline.py` | `run()` / `build_analysis()`: everything in one call |
| `breadth/universe.py` | Universes, constituents, sectors, index tickers |
| `breadth/data.py` | Yahoo download, live-session append, currency inversion |
| `breadth/bhavcopy.py` | NSE's daily bhavcopy archive (both layouts), the disk store, corporate-action handling |
| `tests/` | Offline tests (network mocked, synthetic market generator) |
