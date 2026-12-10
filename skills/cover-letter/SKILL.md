---
name: cover-letter
description: "Write the user's cover letters so they make a case the CV cannot: why this employer, how they work, and context for any gap, told through one concrete story. Use whenever a cover letter, application letter, why-this-company answer, or recruiter email is being drafted or revised, including inside the job-apps skill. Works for any field."
---

# Cover letters

HUB=~/job-search (change this line if your hub lives elsewhere). Write in the user's own voice: read `$HUB/voice.md` before drafting, and facts come only from `$HUB/notes.md` and the CV.

Sources for the method: Alison Green, Ask a Manager, "how to write a great cover letter" (2018), plus hiring-side advice that a letter should be about the employer's problems, not the candidate's wishes.

## The one rule

The CV is on the next page. A letter that restates it wastes the page. Every sentence must carry something the CV cannot show:
- **why this employer**: a specific thing they are doing or a problem they have right now, and why it matters to the user;
- **how they work**: judgment, habits, what people who worked with them say, how they handle a mess or a mistake;
- **context**: an unusual or thin part of the candidacy (recent graduate, fewer years than asked, switching fields, a gap), named once, with why they'd still be good at the job.

Litmus test (Green): could another applicant send this letter? If yes, it is too generic. Second test: highlight every phrase that also appears in the CV and rewrite or cut it. `tools/cvcheck.py --letter` fails on shared 5-word phrases and on more than one number copied from the CV.

## Research before writing (required)

Read the company's ledger rows (`about`, `research`, `hook`, `listing`) and, if they are thin, research more: what the team does now, a recent launch, campaign, project or decision, who they serve, what the role will spend its days on. Pick ONE concrete "why them" that connects to the user's real motivations (`notes.md` §2 and §9). Name the specific thing (a product, a campaign, a case, a show, a client problem), never generic praise.

## Mission-driven organizations

For non-profits, public institutions, museums and other mission-led employers, center the letter on their mission in their own words and why it is the user's too, and choose the story that shows the user living that mission. The proposal paragraph still names concrete work.

## Shape (one page, 200 to 300 words, warm and conversational)

1. **Opening (2 to 3 sentences).** A plain first line is fine ("I'd love to be considered for your X role because..."). Go straight to the specific why-them and what it connects to in the user.
2. **One story, shown (the body).** A single moment from `notes.md` §8 told for what it reveals about how the user operates, not what it produced: a result that didn't hold up and what they did next, a project they stopped when the evidence said so, a client or teammate who needed something unexpected, a time they led outside their comfort zone. Tie it to what this role needs (client roles: people and ambiguity; analytical roles: rigor; creative roles: process and taste; operational roles: reliability). At most one number in the whole letter.
3. **Context or approach (short).** If there is a gap, name it once and answer it. Otherwise say concretely how they would approach the employer's problem in the first months.
4. **Close (one line).** Simple: they'd welcome a conversation.

## Never

- Recite skills, tools or a list of projects; describe an entry the way the CV bullet does.
- Assert traits ("detail-oriented", "great communicator"); show them through the story.
- Flatter the employer or name-drop people; mention someone's public work only as engagement with an idea, never implying a relationship that doesn't exist.
- Mention availability, or invent anything.
- Skip the `unslop` skill (it is user-invoked only, so read `~/.claude/skills/unslop/SKILL.md` and apply it) or the positive-wording rule (no odd negations, no em dashes, straight quotes).

## Short versions

- **Founder or "note to the team" fields** (startup job boards): the letter's core in 100 to 150 words, addressed by first name: why them in their own terms, one concrete thing the user did that faces the same problem, one line on how they work, one line on what they'd do there.
- **"Additional information" or motivation boxes:** 60 to 80 words: one line of why, one line of context if the user wants it, one role-specific line. No recaps.
- A DM to a founder or hiring manager follows the recruiter-outreach skill and goes only after the application is in and the user has approved the text.

## Build

Write `cover-letter.txt` (recipient block, greeting, body, `Best,\` and the user's name), then `python3 $HUB/tools/cvcheck.py --letter cover-letter.txt <Company>` until it prints OK. Log a `cover-letter` row naming the why-them, the story used, and any gap addressed.

**Polishing the user's own drafts.** When the user pastes a letter they wrote, keep their sentences, order, opinions and tone. Fix spelling, grammar and punctuation, split run-ons, and stop. Suggest bigger changes separately, never silently.
