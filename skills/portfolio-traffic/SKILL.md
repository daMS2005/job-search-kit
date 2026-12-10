---
name: portfolio-traffic
description: "Analyze traffic to the user's personal site or portfolio and decide the one change most likely to keep visitors on their best work. Runs the hub's traffic report (sources, devices, scroll funnel, section retention curve, clicks, returning visitors, possible hiring signals), finds the steepest unexpected drop, and keeps a dated change log to judge each change. Use when the user says 'analyze my site traffic', 'why are people leaving my portfolio?', 'did anyone from <company> look at my site?', or asks whether a site change worked. Works for any field: design portfolios, business case studies, software projects."
---

# Portfolio traffic

HUB=~/job-search (change this line if your hub lives elsewhere). The tracker and its backends are in the kit's `site/` folder (see its README).

## Run the report

`python3 $HUB/tools/traffic.py <events.jsonl or URL> [--days N]` writes `$HUB/traffic-report.md`. It leaves out bots, devices opted out with `?notrack=1`, and every session matching `$HUB/known-visitors.json` (the user's own devices, friends and family; ask the user to fill it in the first time). Read the report, then answer in a few lines: how many sessions and where they came from, the steepest unexpected drop, the one change you propose, and any hiring signals worth a look.

## The method

1. **Expect low retention.** Most visitors to a personal site leave early. Drops at the footer, legal pages and "thanks for visiting" sections are expected and need no fix.
2. **Find the steepest unexpected drop before the content that matters most** (the work samples, case studies, projects, the CV or contact). The report flags it on the section retention curve.
3. **Form one hypothesis about why**, looking at the section just before the drop on the live site, on both desktop and phone: a slow load (large images, video), a wall of text, a weak hook or headline, nothing changing on screen for a long scroll, the best work buried below weaker material.
4. **Make ONE change right at that point**, such as:
   - a transition or reveal between the sections, so something changes on screen;
   - a stronger hook or headline;
   - a visual or a short demo clip in place of a paragraph;
   - moving the best work higher;
   - cutting or splitting a long block;
   - a clear call to action (see the work, download the CV, get in touch).
5. **Ship it and log it** the same day in `$HUB/traffic-changes.csv`: `date,page,section,change,hypothesis,decision` (decision starts as `pending`).
6. **Compare the same metric over the next equal window** (the report's "Change log check" does this for the changed section's reach). Wait for at least about 50 sessions on each side or 2 weeks before calling it. Then keep or revert, and write `keep` or `revert` in `decision` with the numbers.

Rules that hold throughout:
- Aesthetics never block access to the actual work. An animation, intro or effect that delays the work is the first suspect.
- Check mobile separately: the device table shows how much traffic is on phones, and a layout that works on desktop can bury the work on a phone.
- Never read much into tiny samples. Under about 50 sessions, report what happened and say it is too early to judge.
- One change at a time per page, so each result can be traced to its cause.

## Possible hiring signals

The report lists sessions within 14 days of an application or outreach send (from `applications.csv` and `people.csv`) that also returned to the work, spent a minute or more on work sections, or came from the company's site or its HQ city. Present these as hints, never as proof of who visited; the data is coarse and cookieless. Use them to prioritize follow-ups in the recruiter-outreach skill, never to mention the visit to anyone.

## Field notes

- **Design and art portfolios:** the work is the page. A slow hero image or an intro animation before the first piece is the usual culprit; track each piece with `data-work` so the click-through table shows which pieces people open.
- **Business case studies:** lead each case with its result in one line; long problem statements before the result are a common drop point.
- **Software projects:** a demo clip or screenshot above the description usually beats a paragraph; link the code and the live demo as separate tracked links.
