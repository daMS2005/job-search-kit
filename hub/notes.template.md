# Notes: <your name>

Copy this file to `notes.md` and fill it in your own words. It is the single source of facts for every CV, letter, form answer and message. Claude reads it first and never claims anything that is not here or in a source it links to.

Write facts, not polish: numbers, dates, links, who did what. Date anything that may change. Keep the section numbers; `tools/preflight.py` reads sections 3 to 5 to rank your evidence against each posting.

---

## 1. Snapshot

- **One-line positioning:** what you do and for whom, as you'd say it to a friend.
- **Education:** school, degree, field, start and end dates (or expected), honors if any.
- **Location and work status:** where you live, where you'd move, work authorization in plain terms (needed for forms only).
- **Languages:** each with its level.
- **Links:** portfolio, LinkedIn, and any field-specific profile (GitHub, Behance, Dribbble, Google Scholar), in the order forms should get them.
- **Off limits:** anything Claude must never mention in applications or posts (health, family, grades, a past employer, a project under NDA).

## 2. What I'm looking for

- **Search specs:** the job finder reads them from the `search` block in `profile.json` (titles, keywords, exclude words, level, locations, salary floor, target companies). Keep the reasons here and the values there.
- **Kinds of roles (2 to 4):** each kind with the base CV it uses, e.g. "Strategy / business analyst → resumes/resume-strategy.tex".
- **Level:** e.g. entry level, new grad, 0 to 2 years, internships.
- **Industries and employer types:** what excites you, and what you'd rather avoid.
- **Locations and work mode:** on-site, hybrid or remote; cities.
- **Salary:** how to answer required salary fields (e.g. "use the posted range's midpoint; leave optional fields blank").
- **Start date:** for forms that ask only.

## 3. Main evidence

The work you'd most like to talk about: jobs' biggest results, projects, portfolio pieces, case competitions, exhibitions, research, publications. One `###` heading per item.

### <Item name> (<year>)
- **What it is and who it was for:** one or two plain sentences.
- **What you did:** your part, with the verbs that show ownership.
- **Result:** numbers, audience, awards, adoption, feedback. Say where each number comes from.
- **Links:** portfolio page, file, article, video, repo.
- **Words it matches:** skills, tools and methods a posting might use for this.
- **Limits:** what not to claim (e.g. "team project; I did the research, not the design").

## 4. Experience

One `###` heading per role, with bullets you are happy to reuse on any CV.

### <Organization> | <Role> | <Location> | <Start to end>
- What the organization does, in a few words.
- 2 to 4 results, each a full sentence with its number or outcome.
- Words it matches.

## 5. Smaller items

Shorter projects, coursework, volunteering and side work, one line each so preflight can rank them:

- **<Name>** (<year>): what it was, your part, the result, the words it matches.

## 6. Skills

Every true skill, roughly by how much you've used it, with a level from 1 to 5 for forms that ask you to rate yourself. Group them however suits your field (tools, methods, software, languages, soft skills).

## 7. Standard answers and references

- Answers you give on most forms that are not in `profile.json` (how you heard about roles, ideal work environment, what you read).
- References: name, relationship, contact, and when each may be used. Ask each person first.

## 8. Stories

Real moments, told the way you'd tell them in an interview. Each one: the situation, what you did, what happened, what it shows about how you work. Aim for 5 to 8 covering: a result you're proud of, a failure or mistake, a disagreement, a time you led, a time you learned something fast, why this field.

## 9. How I work and why this field

A few lines in your own words: how you approach problems, what people who worked with you say, what draws you to this field. Letters and "why us" answers draw on this.

## 10. Rules learned

Dated corrections you have given Claude about yourself ("2026-02-03: call it the spring campaign, not the launch"). Claude adds to this list whenever you correct a fact or framing.
