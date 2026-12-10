---
name: job-apps
description: Run the user's job search through a private hub with a global application ledger, company research, fit checks, people to contact, tailored LaTeX CVs, cover letters, browser-assisted applications, follow-ups, and pipeline stats. Use whenever the user shares a job or company, asks to apply, tailor a CV, write a cover letter or outreach note, prepare for an interview, check replies, or review the application pipeline. Works for any field.
---

# Job applications

Everything lives in one private folder, the hub, so it survives across sessions and is writable from any of them. Data goes in CSVs, documents in folders.

```
HUB=~/job-search            (change this line if your hub lives elsewhere)
$HUB/companies.csv        one row per company: name, website, careers, linkedin, hq, founded, size, funding, investors, industry, customers, products, leadership, last_checked, sources
$HUB/applications.csv     GLOBAL LEDGER: one row per application, feeds the stats
$HUB/stats.py             python3 stats.py → rates, by status/source, per week, due follow-ups
$HUB/tools/cvcheck.py     REQUIRED build step for every CV and letter: builds, cleans, and fails on any format error
$HUB/tools/preflight.py   final check per application: keyword coverage, evidence fit, CV + letter checks, optional review shelf
$HUB/profile.json         private form fields (contact, education, authorization, EEO, standard answers) for the copypad; never publish it
$HUB/copypad.py           builds copypad/index.html: one view per posting with form sections, files, letter, DMs
$HUB/notes.md             the user's facts file: evidence with numbers and links, experience, stories, standard answers, rules learned
$HUB/voice.md             how the user writes; read before drafting anything they will send
$HUB/sessions/            opening prompts for the MAIN, TEXT and ANALYSIS chats
$HUB/tools/traffic.py     site traffic report (portfolio-traffic skill); known-visitors.json, traffic-changes.csv
$HUB/resumes/             common.tex (layout + header), one base CV per kind of role (resume-<kind>.tex), cover-letter.tex
$HUB/tools/terms.txt      the user's keyword vocabulary for preflight
$HUB/targets.csv          companies to watch: company, careers (careers URL or board slug), ats (blank = auto-detect), note
$HUB/tools/find_jobs.py   checks every target's public job board against the `search` block in profile.json → leads.csv
$HUB/leads.csv            matching postings to review: found, company, title, location, workplace, salary, level, score, why, url, ats, status
$HUB/companies/_template/ empty ledger.csv + people.csv to copy for a new company (copy only when the file is missing; otherwise append, since other sessions may be writing the same files)
$HUB/companies/<company>/ ONE FOLDER PER COMPANY
    ledger.csv            everything about this company, dated (kinds below)
    people.csv            people to contact: name, title, why, link, email, dm_status, channel, dm_date, draft, reply
    <YYYY-MM-DD>-<role>/  one folder per application, documents only:
        <Exact Role Title>.txt          full posting text, verbatim, with URL and date saved (postings disappear); `/` becomes ` - `
        resume.tex, <Name>_Resume_<Company>.pdf          the exact CV version sent (cvcheck names it)
        cover-letter.txt, <Name>_Cover_Letter_<Company>.pdf
        form.json                       [{section, label, value, note?}] one per form question in form order; a note starting "ask me" marks a question only the user can answer
```

**applications.csv** columns: `id` (A1, A2…), `company` (= folder name), `role`, `team`, `location`, `source` (linkedin, company-site, referral, outreach, recruiter, career-fair…), `found`, `applied`, `status`, `first_response`, `last_update`, `next_step`, `next_date`, `resume`, `cover_letter`, `people_contacted` (count), `link` (where the listing was found), `seniority`, `work_mode`, `salary` (as stated), `posted`, `deadline`, `apply_link`, `folder`. Leave listing fields blank when the posting doesn't state them. Status: interested · applying · applied · interviewing · offer · rejected · withdrawn · ghosted. Keep `first_response` and `last_update` accurate; the stats depend on them.

**Company ledger.csv** columns: `date`, `application` (A-id or empty for company-wide), `kind`, `title`, `detail`, `file_or_sources`. Kinds: `about` · `listing` · `research` · `hook` · `fit` · `keywords` · `cv-version` · `cover-letter` · `form-answer` · `email` · `interview` · `interview-prep` · `event`.

**leads.csv** `status`: new · shortlisted · added (went through "add a job") · skipped · applied. A lead is not an application; it becomes one only through "add a job".

**people.csv** `dm_status`: to-dm · drafted · sent · followed-up · replied · no-reply · hold-* (not to send).

Rules for all CSVs: use a real CSV reader/writer and keep the header order; never splice rows as plain text. Append new rows; when rewriting a CSV, write a temp file and rename it over the original (see `save()` in `tools/merge.py`), so a failed write never truncates a ledger. Dates are `YYYY-MM-DD`; folder names are lowercase-hyphenated. Never delete history; change status or add a dated event. Every action updates both levels: the global row in applications.csv and the company's ledger/people. The hub is private: never publish it or commit credentials. Save curated research and application files here, not transcripts or scratch.

## Set up ("set up my job search")

1. Ask the user for the 2 to 4 kinds of roles they target (for example "strategy analyst, marketing coordinator", "junior designer, design assistant", "software engineer, data analyst") and keep one base CV per kind in `resumes/` (`resume-<kind>.tex`, copied from `resume-example.tex`). Record the kinds and what each base emphasizes in `notes.md` §2.
2. Ask for the search specs and fill the `search` block in `profile.json` (see the example): titles to match, keywords to include and words to exclude, level (intern, entry, 0 to 2 years: `max_years`), locations and whether remote or hybrid is fine, countries, work authorization (`needs_sponsorship`), salary floor, company size and stage, industries to favour or avoid, and target companies. Put the target companies in `targets.csv` (find each one's careers page; set `ats` when you know it).
3. Make sure `notes.md`, `voice.md` and `profile.json` are filled; if a section is empty, ask for it once, in one batched question.
4. Set up three standing chats, each with one job. Their opening prompts are in `$HUB/sessions/`:
   - **MAIN** (`main.md`): postings, fit checks, CVs, letters, forms, hub logging.
   - **TEXT** (`text.md`): outreach to recruiters, hiring managers and alumni, replies, follow-ups, email drafts; never submits applications.
   - **ANALYSIS** (`analysis.md`): `stats.py`, response and interview funnels, what to change, and the site traffic report (portfolio-traffic skill).
   They hand work to each other through the hub: MAIN logs an application and adds people as `to-dm` → TEXT drafts outreach for them → ANALYSIS reports weekly.
   If you can start sessions yourself (for example a start-session tool in the desktop app), offer to start the three with these prompts as their briefs. Otherwise tell the user to open three chats and paste each file's prompt. This chat becomes MAIN unless the user says otherwise.

## The user's feedback becomes a rule (same turn)

Anything the user states about themselves is a fact: add it to `notes.md` with the date and use it. Whenever the user corrects or redirects anything (tone, format, process, a letter, a CV, a file name), write it into the right place before ending the turn: this skill, the cover-letter or recruiter-outreach skill, `tools/cvcheck.py` (if it is a format rule that can be checked mechanically), or `notes.md` §10 (if it is about them). Tell them in one line where it went.

## Facts come from sources, never from imagination

Read `notes.md` first. Recheck volatile facts against their source. Never invent or inflate a metric, title, date, relationship, skill or tool. If a posting asks for something the sources don't support, mark the gap and ask. Contact details come from `\cvheader` in `resumes/common.tex` and `profile.json`; don't repeat private data in chat unless needed. When a posting or form links a video or portfolio brief, watch or read it and use what you saw.

## Writing style (letters, DMs, form answers)

Write everything in the user's own voice: read `$HUB/voice.md` first, then apply the `unslop` skill (it is user-invoked only, so read `~/.claude/skills/unslop/SKILL.md` and apply it). First person, contractions, plain sentences, one idea each. State what is true in positive terms; skip odd negations and defensive wording ("every claim is true", "without any help"). When the user pastes their own words, keep their structure, ideas and phrases; fix spelling and grammar and stop. "Why us" answers give one genuine line on what draws them to this employer, then spend the rest on what they bring: a real story, how they work, what they'd do there. Never restate the employer's product, funding or mission back to them. No recycled stock lines across answers.

## Workflows

**Find jobs** ("find me jobs", "any new jobs this week?"):
1. Run `python3 $HUB/tools/find_jobs.py` (add `--company <name>` for one company, `--min-score N` to be stricter). It reads the `search` block and `targets.csv`, queries each target's public board (Greenhouse, Lever, Ashby, SmartRecruiters, Workable), filters and scores the postings, and adds new ones to `leads.csv`.
2. Broader search for roles outside the target list: use web search and the browser with the same specs on job boards that fit the user's field: general boards (LinkedIn, Indeed, Handshake, Wellfound, university career portals), and field-specific ones (Behance, Dribbble or Working Not Working for design; eFinancialCareers and companies' graduate programs for business and finance; field associations and journals' job boards elsewhere). For each match, find the employer's own posting (its ATS or careers page) and prefer that link over the aggregator's. Drop anything already in `applications.csv` or `leads.csv`, then append rows to `leads.csv` with `status` new, a score on the same scale as the script's (about 3 to 9) and a `why`. Rules: read public listings only; never log in, apply or message anyone without the user's yes; respect each site's terms and robots rules and keep a human pace; stop at any CAPTCHA or sign-in wall.
3. Show a ranked shortlist (best 10 or so): title, company, location, pay when stated, why it fits, gaps (years asked, sponsorship, location). Use `industries_favor`/`industries_avoid` and company size or stage from the specs to break ties.
4. The user picks. Each pick goes through **Add a job** below; set its lead to `added` (and the rest of the shortlist the user rejects to `skipped`).
5. "Add these companies to my targets": append rows to `targets.csv` (company, careers page or slug, ats if known, a note), then run `find_jobs.py --company <name>` for each.
Weekly (or "any new jobs this week?"): rerun steps 1 and 2 and report only the new leads. The Leads view on the dashboard lists them too.

**Add a job** (the user pastes a link or text): fetch the current posting with web or browser tools. Drop links already in applications.csv (match `link`/`apply_link`) and closed postings. Redirect links that stop at a human check (CAPTCHA, Cloudflare) are a hard stop: ask for the company and title and find the employer's own posting. New company → copy `_template` to `companies/<company>/`, add an `about` row and a companies.csv row (fill what research verifies; mark aggregator-only figures "unverified"; leave unknowns blank). Create the application folder, save the full posting as `<Exact Role Title>.txt`, add the applications.csv row with status `interested`, `found` = today and every listing field the posting states (including `posted`), and a `listing` row: must-haves, nice-to-haves, values, the work itself, comp and benefits, visa, tags.

A posting starts the full pass, end to end: research → fit check → people + DM drafts → CV version with the keyword pass → cover letter → preflight. Then reply in 3 to 5 lines: fit verdict, any red flag, and where the files are.

**Level filter.** Keep to postings whose level matches the user (for early-career users: entry level, new grad, 0 to 2 years, internships, or no stated bar). A role that asks for clearly more is a `stretch`: log it with that `next_step` and leave it out of apply batches unless the user asks. Startup postings more than about two months old may be stale; prefer fresh ones. Large employers' graduate programs stay open for months.

**Use the employer's own route.** When a posting offers a special way to apply (a challenge, a portfolio submission, a case prompt, a referral form), flag it in the fit check and use it instead of the plain form, with the user's OK before submitting.

**Research the employer** (before any cover letter): prefer the employer's own pages, recent news, their work (products, campaigns, case studies, publications, portfolio, exhibitions), talks and public professional profiles. Find what the team does now (the last 12 months matter most), the hiring manager or team lead, 2 to 4 people whose work overlaps the user's, and how they describe their culture. A company's claims about itself are "per their site" until another source backs them up. Verify every name and title from a primary source; the row date records when it was checked. Public professional info only. Findings → `research` rows with links; people → people.csv as `to-dm` with `why`. Then pick **hooks** (`hook` rows): 1 to 3 pairings of a specific piece of their work with a specific piece of the user's where the connection is real. No real connection → no hook.

**People to contact**: suggest 1 to 3 from people.csv and draft each a short note in `draft` following the recruiter-outreach skill → `drafted`. The user approves each one on the Outreach page before anything is sent. Bump `people_contacted` when sent. Replies → `replied` + text in `reply`, and `first_response` on the application if it's the first.

**Fit check** (`fit` row, also in chat): requirements met / missing, the strongest 2 to 3 pieces of evidence, red flags (authorization, location, level, deadline), and which base CV to start from. Be honest about weak fits.

**CV version**: copy the closest base from `resumes/` into the application folder as `resume.tex`; build and check it with `python3 $HUB/tools/cvcheck.py resume.tex` (never call xelatex directly). Edit the copy, never the bases unless the user asks. Pick the strongest evidence for this posting from `notes.md`: jobs, projects, portfolio pieces, case competitions, exhibitions, publications, research, leadership. Every entry on the page has to earn its place by matching something in the posting; develop the strongest matching entries with more bullets instead of adding thin ones. The first bullet of each entry says what it was and who it was for; lead with outcomes (numbers for business roles, named pieces and a portfolio link for creative roles). Tailoring preserves credible breadth: reorder and reword before cutting, and record any cut in the `cv-version` row. The checker enforces one full page, no dangling lines, no slop words, straight quotes and no em dashes; fix every FAIL and rerun until OK. Nothing goes to a form until it prints OK. Log a `cv-version` row (which base, what changed) and set `resume` in applications.csv.

**Keyword pass** (part of every CV version; preflight prints the coverage from `tools/terms.txt`): pull the posting's hard skills, tools, methods and repeated phrases → a `keywords` row: each keyword → on the CV / true but worded differently / not something the user has. Use the posting's exact wording where it's true, spell out acronyms once, move the best-matching bullets and skills up. Add new terms to `tools/terms.txt`. Never add a keyword the user can't back up in an interview, and no hidden text or keyword dumps. Report coverage before and after, and the gaps.

**Cover letter**: follow the cover-letter skill. Build with `python3 $HUB/tools/cvcheck.py --letter cover-letter.txt <Company>` until OK, log a `cover-letter` row and set `cover_letter`.

**Preflight**: every time a CV, letter or posting for an unsubmitted application changes, finish with `python3 $HUB/tools/preflight.py <application folder>`. With `JOBHUB_SHELF_APP` set (macOS), it opens the CV and letter once per application for review.

**ATS work-history fields**: open with one line on the role and team, then one line per result with its number (from `profile.json` "Work history (ATS)"). Fill skill pickers with every true skill from `profile.json`, most relevant first; in search-as-you-type pickers check that the top hit is the real skill before selecting. Rate skills when a form asks, using the levels in `notes.md` §6. Link fields follow the priority order in `profile.json`. If the user's school or a skill is missing from a picker, try name variants before choosing "Other".

**Low-stakes questions**: make the reasonable assumption from `notes.md` and `profile.json` and keep going; stop only for facts you can't know or anything untrue. Keep long-term plans (graduate school, moving abroad) out of answers unless the question asks.

**Apply**: use the browser the user names, or an available signed-in tab. Inspect the form before filling it, one tab per filled form (never navigate away from a filled, unsubmitted form). Fill fields from the saved sources and upload the folder's CV and letter PDFs. Draft long free-text answers as `form-answer` rows and show them first. Hard stops, hand back to the user:
- passwords, sign-ins, account creation, CAPTCHAs, government IDs, bank details;
- any EEO or demographic question whose answer is missing from `profile.json`;
- accepting terms, and the final **Submit**: summarize what's filled and wait for an explicit yes.
After submit: status `applied`, `applied` = today, `next_step` "follow up", `next_date` = +10 days, and an `event` row with the date and time.

For essays and free-text answers, draw evidence and working style from `notes.md`. Questions about the user's own feelings or experiences (a failure, a conflict) need a story they have told; use one from `notes.md` §8, and when none fits, ask rather than inferring a feeling from a work fact. If an employer requires the candidate to write the first draft, prepare an evidence worksheet, leave the field blank, and polish the user's own draft.

**Fast mode** (the user marks a session for quick applications): skip research, tailoring and letters. Answer each pasted form question right away in their voice from `notes.md` and `profile.json`. When they say they applied, log it: applications.csv row with status `applied`, `resume` = the base CV used, follow-up +10 days, and `listing` + `event` rows.

**Batch** (several postings to prepare at once):
1. When delegation is available, prepare independent postings in parallel. Brief each worker with this skill's path, `$HUB/notes.md`, `$HUB/voice.md`, the posting, and its folder slug. Each runs the full pass and writes only inside its own `companies/<company>/` folder, and returns one JSON object: `{"applications": {...}, "companies": {...}}` plus a 3-line fit verdict, red flags and its PDF paths.
2. Merge serially as each finishes: run cvcheck on its CV and letter, save its JSON to a scratch file and run `python3 $HUB/tools/merge.py <file>` (assigns the next A-id, appends the global CSVs, tags the company ledger rows, rebuilds the copypad; workers never touch the global CSVs).
3. Report a short table: company, role, fit, red flag.
4. Apply one posting at a time (Apply rules above). Before the first Submit, list the filled applications and get the user's yes for each.

**Status sweep** ("any updates?"): search email for each company with an open application (recruiter / interview / unfortunately / offer). Per email: an `email` row, update status, `first_response`, `last_update`. List anything that needs a reply. Draft replies; never send without an explicit yes. Interviews: an `interview` row, and offer a calendar event (ask first).

**Stats** ("where do things stand"): run `python3 $HUB/stats.py` and present it, plus anything notable (which source converts, what's due). For one company, summarize its ledger and people.

**Interview prep**: from the posting, research and hook rows and `notes.md`: likely questions, the 3 stories to tell with numbers, questions to ask them, as an `interview-prep` row. When reviewing the user's own work, explain how it worked (the steps, decisions and trade-offs), then quiz them until they can explain it themselves.

**Startup watcher** (optional): `python3 $HUB/tools/scout.py` lists recent YC companies hiring early-career people in the US, filtered by `SCOUT_ROLES`, `SCOUT_KEYWORDS` and `SCOUT_CITY`, plus fresh funding headlines. It writes `companies/_scout/<date>.md`. It fetches one page every 3 s to respect rate limits (about 30 minutes a run). Promising roles go through the normal flow.

## Copypad (what the user pastes into forms)

Every application gets `form.json` (Greenhouse and Lever questions are available from their public job APIs). The page at http://127.0.0.1:8790 rebuilds itself on every load (`tools/hubserver.py`; if `curl -s 127.0.0.1:8790` fails, start it in the background). `/outreach` is the Outreach page (recruiter-outreach skill). Contact and EEO fields live in `profile.json`.
