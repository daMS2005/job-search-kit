---
name: recruiter-outreach
description: "Find, draft, and send the user's outreach to recruiters, hiring managers, alumni, team members and founders at employers they applied to or are about to apply to, through the Outreach page (http://127.0.0.1:8790/outreach) where the user approves each message before it is sent. Use when the user says send, reach out, connect with recruiters, follow up, or someone replied."
---

# Recruiter outreach

HUB=~/job-search (change this line if your hub lives elsewhere). People live in `companies/<slug>/people.csv`
(`name,title,why,link,email,dm_status,channel,dm_date,draft,reply`; dm_status: to-dm · drafted · sent · followed-up · replied · no-reply · hold-*).

**Nothing is sent without the user's approval of the exact text.** The Outreach page lists every row with its message, channel and a checkbox. A checked box approves that exact text; editing the text clears it. After drafting, review every note against the person's title and the role, fix what you can, and write the doubtful ones into `outreach-flags.json` (`{"company|name": "reason in one or two plain sentences"}`). The page shows those under "Flagged", and "Green-light all N reviewed" approves the rest in one click. Flag when the decision is the user's: a role they may not qualify for, an email to a personal address, a referral ask to the likely hiring manager, a person on a different team, a note that assumes a relationship. Remove a flag once they decide. Rows with no profile link stay out of the one click until a link is found.
Server: `tools/hubserver.py` on 127.0.0.1:8790 (copypad at `/`, Outreach at `/outreach`).

## LinkedIn throttle

LinkedIn restricts accounts that look automated. Every LinkedIn page load, from any session, goes through the gate first; it keeps one shared log (`linkedin-log.jsonl`), so the pace holds across sessions.

- Before opening a profile: `python3 tools/outreach.py li view "<company|name>" --wait`. Before an invite or message: `li invite ...` / `li message ...` with `--wait`. Act only on `OK`; on `STOP` end LinkedIn work for the day and say why.
- What it enforces (rolling windows, edit `LI` in the tool to change): 20 invites and 10 messages per 24 h, 80 invites per 7 days, 60 page loads per 24 h, 2 invites per company per 7 days, 60 to 120 s after an invite or message and 20 to 45 s after a view, 08:00 to 22:00 only. `li status` shows what is left; `approved` lists only what fits today.
- Open LinkedIn for three things only: the profile check right before a send, the send itself, and one look at the sent-invitations page. Never people search, company People tabs, alumni pages or scrolling lists; find people by web search (`site:linkedin.com/in "<company>" recruiter`). Subagents never touch LinkedIn.
- Any verification, security, restriction or invite-limit screen: `li stop "<what the screen said>"` and hand back to the user. Only the user runs `li resume`.
- If the user also works LinkedIn by hand, read the inbox and sent invitations before a send day, log their invites, replies and acceptances in the people sheets, and append their invites to `linkedin-log.jsonl` with `"by": "user"` so the caps count them.
- Many pending invites look like spam. Past about 100 pending, propose withdrawing the ones older than two weeks before sending more.

## Context first

Before every send session, sync with email: rejections, application confirmations, "accepted your invitation" and "messaged you" notifications, and referral invitations ("referred you", "recommended you", "Invitation to Apply"). Update applications.csv and people.csv. `hubserver.py` then marks a draft `stale` and blocks it when its role was rejected or withdrawn, or when it says "about to apply" / "applied" and that isn't true. Before drafting for a company, read its `ledger.csv`, `people.csv` and applications.csv rows, and search email for confirmations. Applications made outside the hub (one-click applies, portals) need logging first.

## Find people

- **Who:** people with a stake in the hire or a reason to help: the recruiter for the role (named on the posting, covering that team, or the campus/early-career recruiter), the hiring manager or team lead, founders at small companies, alumni of the user's school, and experienced people on the same team. Skip very senior or famous people for referral asks (`hold-senior`) and people who just started themselves.
- **Eligibility first:** before outreach, check the role accepts someone at the user's stage (graduation window, years of experience, work authorization). When the wording is unclear, only the recruiter note goes out (asking whether the user qualifies); other asks wait as `hold-eligibility-unclear`.
- **Alumni first:** a shared school is the strongest cold tie. Confirm it is a real degree on their profile.
- Verify current employment the same day; record title, source and date in `title`/`why`.
- Tag each recruiter's `why` with their tie to the role and the A-ids: `tied: A23` when they are named on the posting or cover that team, else `general: A23`.
- **No double dipping:** one message per person per channel kind across all companies. `hubserver.py` marks `dupe` when a LinkedIn vanity, email or name matches an earlier contact, and when a general recruiter's roles already have a contacted tied recruiter. The page disables those and `outreach.py approved` skips them.

## Sound like a person

- Write each message from scratch for that person, the way the user would type it (`$HUB/voice.md`). Two or three short sentences, one reason for writing, one ask.
- Lead with the real reason it is this person (they posted the role, a mutual contact sent the user, shared school, they work on the exact thing). No real reason: one plain question.
- Open with the one thing the user has done that this employer needs, with its outcome (from `notes.md`; true). The research only decides which thing to pick. Then the role and one ask.
- Never tell people what their company does, wants or struggles with. No compliments without a specific, real thing they made. No "I'd love to pick your brain", no request for a call or "15 minutes" in a first note, no availability ("I can start now"), no stock lines ("I'm reaching out to...", "I'm still very interested", "would mean a lot").
- Asks by who they are: already applied → recruiters "Could you flag my application to the hiring team?", hiring managers and founders "My application is in. Could you pull it up?"; not applied yet → team members and alumni "Would you refer me?" (then apply the next day, referral or not). Vary the words; two people at one company never get the same note.
- Role names come from the posting in plain words, never internal requisition codes.
- Replies and follow-ups in an existing thread drop the intro and links; the person already has them.
- Apply the `unslop` skill (it is user-invoked only, so read `~/.claude/skills/unslop/SKILL.md` and apply it): positive direct wording, straight quotes, no em dashes, no CV recap.

## Channels and length

- LinkedIn invite notes ≤300 characters (the page warns when over); aim for 150 to 230. First notes may end with where to see the user's work (portfolio or site) if it fits.
- Email goes the same day as the invite when a public address exists, as a separate "<Name> (email)" row. Public addresses only: the person's own pages, the company's contact or careers pages, author lines. A work address built from the company's format needs at least one real address in that format printed on a primary page; its `why` starts "GUESSED from format <pattern> (<evidence URL>)" and it stays `drafted` so the user sees it is a guess. Never guess personal addresses, and never use data-broker or enrichment sites. A bounced guess goes to `hold-bounced`.
- Email shape: subject "Application: {role}, {user's name}", greeting, the same 3 to 4 short sentences, "My resume is attached, and more of my work is at <link>.", sign-off with name and phone from `profile.json`. Attach the tailored CV from the application folder, or the matching base CV.
- With each draft, tell the user the context used: prior contact (or "none, cold"), the tie or hook, and its source.
- Write drafts into people.csv (`dm_status` drafted, `channel` "LinkedIn invite" / "LinkedIn InMail" / "LinkedIn message" / "Email") and tell the user they are on the Outreach page.

## Wording test (optional)

To learn what gets responses, run `python3 tools/outreach.py arm "<company|name>"` before drafting a LinkedIn invite and write the variant it draws; never pick it yourself. Defaults (edit `ARMS` in the tool): **flag** (ask to flag or pull up the application), **how** ("What can I do to make sure my application gets noticed?"), **noask** (end after the role sentence), **short** (under 140 characters, one fact). `outreach.py arms` reports accept and reply rates for invites 7+ days old; log "accepted <date>" in `reply` when people accept. Judge at about 50 invites per variant; then give the winner the biggest share and replace the weakest. `outreach.py ab` compares recruiters with other contacts at the same companies.

## Proof-of-work pitch (optional, high-fit roles)

For a strong-fit listing where a founder or hiring manager can be reached, propose a proof-of-work email: the user does a small, real piece of the job before asking for it (a short analysis of the employer's market, a redesign of one of their pages, a sample campaign, a prototype, a teardown of a public problem). Build only on the user's yes (a few hours each).
- Two artifacts at most, real and published under the user's name (a shared doc, a portfolio page, a repo). Never lists of people or contact data. Direct links beat attachments.
- Email ≤150 words: role sentence, "How I can help from day 1" with the artifacts and what they show, the links, one "why me" line, and a direct ask for a short call. Every claim matches the artifact. It counts as that person's one email; log it with `channel` "Email (proof-of-work)".

## Send (only when the user says send; send only what is approved)

Roles the user picks personally go first: gate each with `outreach.py li invite "<key>" --wait --priority` (skips count caps; stop file, hours and gaps still apply). Rows marked `"first": true` in `outreach-approvals.json` are listed ahead of the rest.

1. `python3 tools/outreach.py approved` prints the approved, unsent messages with exact text. Send only these, word for word.
2. Email: before each, search sent mail for that address and skip the row if anything already went there. Send from the address in `profile.json`, with the CV attached, between 7 AM and 11 PM in the recipient's time zone; outside that window, schedule it for the morning. Confirm it appears in Sent (or Scheduled). Log with `outreach.py sent "<key>" Email [--on <scheduled date>]`.
3. LinkedIn (through the gate, `li view` then `li invite`, both with `--wait`): open the profile and confirm the current employer in the headline or current-position line, not further down the page; otherwise `hold-left-company`. If an invite is already pending, log `sent` with a note. Add the note, check with a script that the text box equals the approved text exactly, then click Send. No match → `hold-not-found`; "enter their email to connect" → Cancel, `hold-needs-email`; can't tie the profile to the person → `hold-unverified`. Password, CAPTCHA or limit screens → stop and hand back.
4. After each one: `python3 tools/outreach.py sent "<company|name>" "<channel>"` (it refuses a row already sent, and a LinkedIn row with no gate entry; `--no-gate` only when nothing was sent), then report what went out, to whom, by which channel.

## Follow up

- `python3 tools/outreach.py referrals` lists referral asks still waiting. Check it before applying anywhere.
- `python3 tools/outreach.py due` lists sends 3+ business days old with no reply. Before queueing and again before each send, check for replies by person and company (email and the full LinkedIn thread). Each person gets exactly one last try, drafted for approval: a LinkedIn message if they accepted (pending invites wait), or a reply in the email thread. Two short sentences: what is new or the real reason, then one ask; never repeat the first note. Highest-impact people first. After sending: `outreach.py followed "<company|name>" "<channel>"`. Nothing after that.
- Any human reply or next-step email from a company means no more follow-ups there: set its people to `hold-in-process` and log the step in applications.csv.
- Referral received: log it on the referrer's row and in the application (`apply_link` = the referral link, "REFERRED by <name>" at the start of `next_step`), and tell the user the same turn; referral links must be used for the referral to attach.
- Staffing agencies usually place experienced candidates; contact an agency posting only when it states no experience bar or one the user meets.
- Rejected or withdrawn role: reword unsent notes to the company's other active roles; if none, hold them.

## Replies

The user answers replies personally. Log them: the gist in `reply`, `dm_status` replied, and `first_response`, `next_step`, `next_date` on the application.
