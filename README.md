# Job search kit

A private job-search system run with Claude Code. Your data lives in one folder (the hub) as CSVs and documents; five Claude skills do the work; small Python tools check, merge and show the data. It works for any field: business, art and design, software, research, and others.

## What this does

1. **Find roles**: the job finder checks your target companies' job boards against your search specs and ranks the matches; Claude also searches public job boards for your field. You can still paste postings yourself.
2. **Log them**: each posting gets a row in a global ledger and a folder with the saved posting text.
3. **Fit check**: requirements you meet, gaps, red flags, which base CV to use.
4. **Tailored CV and letter**: a one-page LaTeX CV matched to the posting's words (truthfully), and a cover letter built around one story.
5. **Fill forms**: Claude fills the application form; you approve before anything is submitted.
6. **Outreach**: drafts to recruiters, hiring managers and alumni, which you approve on a local page before anything is sent.
7. **Follow-ups**: due dates, one last try per person, replies logged.
8. **Stats**: response rate, interview rate, which sources work, what's due.
9. **Site traffic** (optional): how visitors move through your portfolio, where they leave, and one change to try at a time.

## Features

### Skills (tell Claude in plain words)

- **job-apps**: the main workflow. Finds jobs that match your specs, logs postings, researches the employer, runs the fit check, tailors the CV, fills forms, tracks status and stats. Say: "find me jobs", "any new jobs this week?", "add these companies to my targets: ...", "add this job: <link>", "apply to this", "tailor my CV for Acme", "any updates?", "stats", "prep me for the Acme interview".
- **cover-letter**: a one-page letter that says what the CV can't: why this employer, how you work (one story), and any gap named once. Say: "write the cover letter for Acme", or paste your draft and say "polish this".
- **recruiter-outreach**: finds people to contact, drafts short notes in your voice, sends only what you approved, paces LinkedIn safely, and handles follow-ups. Say: "find people at Acme", "draft outreach", "send", "who's due for a follow-up?".
- **portfolio-traffic**: reads your site's traffic report, finds the steepest unexpected drop before your best work, and proposes one change to try, with a change log to judge it. Say: "analyze my site traffic", "why are people leaving my portfolio?", "did that change work?".
- **unslop**: rules that remove AI-sounding writing (third-party, MIT licensed, see `skills/unslop/LICENSE`). It is user-invoked only (`/unslop`); the other skills read its rules directly.

### Tools (in `hub/`, run from the hub folder)

- **Dashboard (copypad)**: `python3 tools/hubserver.py`, then open http://127.0.0.1:8790. One page per application with every form answer, file path and letter behind a Copy button, plus your standard profile answers. It rebuilds from the CSVs on every load. Build it once without the server: `python3 copypad.py`. Port taken? `JOBHUB_PORT=8791 python3 tools/hubserver.py`.
- **Outreach page**: http://127.0.0.1:8790/outreach. Every drafted message with a checkbox; checking it approves that exact text, and editing the text clears the approval. Flags show drafts Claude doubts; duplicates and stale drafts are blocked.
- **Outreach queue (`tools/outreach.py`)**: `approved` (what to send today), `sent` / `followed` (log a send), `due` (follow-ups), `referrals` (referral asks waiting), `li ...` (the LinkedIn pace gate), `arm` / `arms` / `ab` (optional wording tests). Claude runs these; the docstring lists every command.
- **CV and letter checker (`tools/cvcheck.py`)**: builds the PDF and fails on format problems: more or less than one page, a page that isn't full, dangling one-word lines, slop words, curly quotes, em dashes, and a letter that repeats the CV. `python3 tools/cvcheck.py resumes/resume-example.tex`; `python3 tools/cvcheck.py --letter <folder>/cover-letter.txt Acme`.
- **Preflight (`tools/preflight.py`)**: the last step for each application. Keyword coverage against your vocabulary, a ranking of your evidence from `notes.md` against the posting, and both cvcheck runs. `python3 tools/preflight.py companies/acme-robotics/2026-01-12-analyst-strategy`. Optional on macOS: `export JOBHUB_SHELF_APP=Preview` (or Dropover, or any app) opens the CV and letter for review once per application.
- **Keyword vocabulary (`tools/terms.txt`)**: your field's words (tools, methods, deliverables), one per line. Starts empty; Claude adds terms as postings use them.
- **Merge (`tools/merge.py`)**: when Claude prepares several postings in parallel, this adds each result to the global CSVs with the next ID and rebuilds the dashboard. Claude runs it.
- **Job finder (`tools/find_jobs.py`)**: `python3 tools/find_jobs.py [--company <name>] [--min-score N]`. Reads the `search` block in `profile.json` and your companies in `targets.csv` (a careers URL or board slug; the job board is detected automatically), checks each company's public Greenhouse, Lever, Ashby, SmartRecruiters or Workable board, filters by title, exclude words, level, years asked, location, remote and salary floor, scores each match and adds new ones to `leads.csv`, best first. It skips postings already in `applications.csv` or `leads.csv`, needs no login, and waits between companies. Say "find me jobs" and Claude runs it, adds matches from public job boards, and shows a ranked shortlist.
- **Leads view**: the dashboard's Leads page lists `leads.csv` with score, pay, why it fits and a link. Pick one and say "add this job".
- **Stats (`stats.py`)**: `python3 stats.py`. Totals, rates, days to first response, results by source, applications per week, leads found and how many became applications, and what's due.
- **Startup watcher (`tools/scout.py`)**: `python3 tools/scout.py` lists recent YC companies hiring early-career people in the US, plus funding news, into `companies/_scout/`. Filter with `SCOUT_ROLES` (e.g. `design,marketing` or `eng`), `SCOUT_KEYWORDS`, `SCOUT_CITY` and `SCOUT_NEWS` (your own news queries). About 30 minutes a run (it waits between requests).
- **Traffic report (`tools/traffic.py`)**: `python3 tools/traffic.py <events.jsonl or URL>` writes `traffic-report.md`: sessions and visitors by day, sources and UTM campaigns, devices, scroll funnel, a section retention curve in page order with the biggest drops flagged, clicks on work samples, CV, contact and outbound links, returning visitors, possible hiring signals (visits after an application or outreach), and a before/after check for each change in `traffic-changes.csv`. It leaves out bots, `?notrack=1` devices and anyone in `known-visitors.json`. Try it: `python3 tools/traffic.py examples/traffic-sample.jsonl`.
- **Site tracker (`site/analytics.js`)**: cookieless tracker for your own site, plus a serverless endpoint (`site/api/track.js`, Upstash Redis) and a privacy notice. See `site/README.md`.
- **PDF reader (`tools/pdftext.swift`)**: macOS helper cvcheck uses to count pages and lines. Compile once (below). Elsewhere, install poppler (`pdftotext`) and cvcheck uses that instead.
- **Login agent (`tools/com.example.jobhub.plist`)**: macOS template that keeps the dashboard running from login.

## Setup

Needs Python 3.9+, a TeX distribution with `xelatex` (MacTeX, TeX Live), and `pandoc` for letters. The CV template uses Arial (present on macOS and Windows).

```sh
git clone https://github.com/daMS2005/job-search-kit.git ~/job-search-kit
KIT=~/job-search-kit

# 1. Copy the hub to where it will live (the skills expect ~/job-search; edit their HUB= line if you choose another place)
cp -R "$KIT/hub" ~/job-search
cd ~/job-search

# 2. Link the five skills into Claude Code
mkdir -p ~/.claude/skills
for s in job-apps cover-letter recruiter-outreach portfolio-traffic unslop; do ln -s "$KIT/skills/$s" ~/.claude/skills/$s; done

# 3. Your data
cp profile.example.json profile.json     # replace every <placeholder>
cp notes.template.md notes.md            # your facts: evidence, experience, stories
cp voice.template.md voice.md            # how you write
#    In profile.json, fill the "search" block (what to look for) and list target companies in targets.csv (the rows there are fictional)
cp resumes/resume-example.tex resumes/resume-<kind>.tex   # one base CV per kind of role; edit the header in resumes/common.tex
rm -r companies/acme-robotics companies/bluebird-studio   # the fictional examples, once you've looked at them
for f in applications.csv companies.csv; do head -1 $f > $f.tmp && mv $f.tmp $f; done   # keep only the headers

# 4. Optional (macOS): PDF reader for cvcheck
swiftc -O tools/pdftext.swift -o tools/pdftext

# 5. Start the dashboard: http://127.0.0.1:8790
python3 tools/hubserver.py &
#    Optional (macOS) at login: edit the paths in tools/com.example.jobhub.plist, then
#    cp tools/com.example.jobhub.plist ~/Library/LaunchAgents/ && launchctl load ~/Library/LaunchAgents/com.example.jobhub.plist

# 6. Optional: site tracker. Follow site/README.md, then list your own devices and friends in known-visitors.json
#    and clear the example row from traffic-changes.csv
```

Then tell Claude: "set up my job search". It asks for the 2 to 4 kinds of roles you target and anything missing from your notes, then sets up the three chats below.

## Search specs

The `search` block at the end of `profile.json` tells the job finder and Claude what to look for. Words match whole words, case-insensitive.

| key | example | what it does |
|---|---|---|
| `titles` | `["analyst", "designer"]` | a posting's title must contain one of these |
| `keywords` | `["excel", "figma"]` | each hit in the title or description adds a point (up to 3) |
| `exclude` | `["senior", "director"]` | drop postings whose title contains any of these |
| `levels` | `["intern", "entry level", "new grad"]` | words that mark your level; a match adds 2 points |
| `max_years` | `2` | postings asking for more years lose 3 points |
| `locations` | `["Chicago"]` | a city match adds 2 points |
| `countries` | `["United States", "US"]` | accepted when no city matches (1 point) |
| `remote_ok`, `hybrid_ok` | `true` | whether remote roles count as a location match, and whether hybrid roles are kept |
| `needs_sponsorship` | `false` | when true, postings that say they don't sponsor visas lose 3 points |
| `salary_min` (+ `currency`) | `50000` | drop postings whose stated range tops out below it; a range starting at or above it adds a point |
| `company_size`, `company_stage`, `industries_favor`, `industries_avoid` | | used by Claude to rank and filter what it finds on job boards |
| `target_companies` | `["Acme Robotics"]` | the companies you care most about; their boards go in `targets.csv` |

Postings with no location match (when you set locations or countries) are dropped. The default minimum score is 3.

## Three chats

The work splits across three standing chats so each keeps a clear job and a short history. The opening prompts are in `hub/sessions/`; Claude offers to start them for you when your app can start sessions, otherwise open three chats and paste one prompt into each.

- **MAIN** (`main.md`): postings, fit checks, CVs, letters, forms, hub logging.
- **TEXT** (`text.md`): outreach to recruiters, hiring managers and alumni, replies, follow-ups, email drafts. It never submits applications.
- **ANALYSIS** (`analysis.md`): stats, response and interview funnels, what to change, and your site traffic.

They pass work through the hub files: MAIN logs an application and lists people to contact, TEXT drafts the outreach for your approval, ANALYSIS reports once a week.

## Adapting to your field

Pick the 2 to 4 kinds of roles you target and keep one base CV per kind. Rename CV sections to fit (`\section{}` takes any title; `resumes/resume-example.tex` lists common swaps). Fill `tools/terms.txt` with your field's words.

- **Business (strategy, finance, marketing, consulting):** lead bullets with quantified impact (revenue, savings, growth, audience). Case competitions, club leadership and research count as evidence. Base CVs might be "analyst" and "marketing".
- **Art and design:** put the portfolio link first in the CV header and every form's link field. Rename "Selected Work" to "Portfolio" or "Exhibitions" and name the pieces. Proof-of-work pitches (a redesign of one of their pages) suit this field well.
- **Computer science and engineering:** name tools in each project heading, link the code or a live demo, and keep separate bases for, say, software and data roles.

The traffic method works the same in every field: mark each part of your site as a `<section id>`, tag your work samples with `data-work`, and let the report show where visitors stop before reaching them.

## Safety defaults

- Nothing is submitted, sent or accepted without your explicit yes: forms stop at Submit, messages wait for your checkbox on the Outreach page, email replies are drafts.
- Claude never enters passwords, creates accounts, solves CAPTCHAs or types government IDs or bank details; it hands those back to you.
- Facts come only from your own `notes.md`, `profile.json`, CVs and the sources they link. Gaps are flagged, never filled with invented numbers or skills.
- Job search is read-only: the job finder uses public job-board APIs with no login, and Claude reads public listings only, at a human pace, and never signs in, applies or messages anyone from a search.
- LinkedIn work goes through a pace gate with daily caps and stops at any security or limit screen.
- The site tracker sets no cookies and stores nothing on visitors' devices; hiring signals in the traffic report are hints, never identities.
- The hub is private: keep it out of public repos and cloud-shared folders you don't control.
