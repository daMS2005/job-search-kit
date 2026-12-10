"""Optional startup watcher: recent YC companies hiring early-career people in the US, plus fresh funding news.

python3 tools/scout.py  ->  companies/_scout/<date>.md (new since last run) and companies/_scout/scout.csv (all current matches)
Settings (environment variables, all optional):
  SCOUT_ROLES     comma list of YC job roles to keep, e.g. "eng,design,product,sales,marketing,operations" (default: all)
  SCOUT_KEYWORDS  regex of words that raise a role's score, e.g. "brand|illustration|ux" or "finance|strategy|analytics"
  SCOUT_CITY      regex for your preferred city, e.g. "Chicago" (adds a point and a local funding-news query)
  SCOUT_NEWS      semicolon list of Google News queries to replace the default funding-news ones
"""
import csv, html, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
OUT = HUB / "companies/_scout"
SEEN = OUT / "seen.json"
UA = {"User-Agent": "Mozilla/5.0"}
SENIOR = re.compile(r"\b(senior|sr\.?|staff|principal|lead|head|director|manager|vp)\b", re.I)
NEWGRAD = re.compile(r"new grad|^any|\b[01]\+? years?", re.I)
ROLES = {r.strip() for r in os.environ.get("SCOUT_ROLES", "").split(",") if r.strip()}
KEYWORDS = re.compile(os.environ.get("SCOUT_KEYWORDS") or r"(?!)", re.I)
CITY = os.environ.get("SCOUT_CITY", "")
NEWS = [q for q in os.environ.get("SCOUT_NEWS", "").split(";") if q.strip()] or ["startup raises seed OR \"Series A\" when:2d", "accelerator demo day startups when:7d"] + (
    [f"startup raises \"{CITY}\" seed OR \"Series A\" when:2d"] if CITY else [])


def get(url, tries=4):
    for i in range(tries):  # YC answers bursts with 429, so back off and retry
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf8", "ignore")
        except Exception:
            time.sleep(5 * 2 ** i)
    return ""


def yc_jobs(c):
    t = get(f"https://www.ycombinator.com/companies/{c['slug']}/jobs")
    m = re.search(r'data-page="(.*?)"', t, re.S)
    if not m:
        return []
    p = json.loads(html.unescape(m.group(1)))["props"]
    co = p["company"]
    founders = "; ".join(f"{f['full_name']} ({f.get('title') or 'founder'}) {f.get('linkedin_url') or ''}".strip()
                         for f in co.get("founders", []))
    rows = []
    for j in p.get("jobPostings", []):
        us = re.search(r"\b(US|USA|United States|Remote|NY|New York|SF|San Francisco|CA|Boston|Seattle|Austin)\b", j.get("location") or "")
        if (ROLES and j.get("role") not in ROLES) or SENIOR.search(j["title"]) or not us or not NEWGRAD.search(j.get("minExperience") or ""):
            continue
        text = " ".join([j["title"], j.get("roleSpecificType") or "", " ".join(j.get("skills") or []), co.get("one_liner") or "", " ".join(co.get("tags") or [])])
        score = 2 * bool(KEYWORDS.search(text)) + bool(CITY and re.search(CITY, j.get("location") or "", re.I)) + ("new grad" in (j.get("minExperience") or "").lower())
        rows.append(dict(job_id=j["id"], score=score, role=j.get("role"), company=co["name"], batch=co["batch_name"], team=co.get("team_size"),
                         one_liner=co.get("one_liner"), title=j["title"], location=j.get("location"), salary=j.get("salaryRange"),
                         experience=j.get("minExperience"), visa=j.get("visa"), posted=j.get("createdAt"),
                         url="https://www.ycombinator.com" + j["url"], founders=founders, website=co.get("website")))
    return rows


def funding():
    items = []
    for q in NEWS:
        t = get("https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}))
        for title, link in re.findall(r"<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>", t, re.S):
            items.append((html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", title)), link))
    return list(dict.fromkeys(items))


def main():
    OUT.mkdir(exist_ok=True)
    seen = json.loads(SEEN.read_text()) if SEEN.exists() else {"jobs": [], "news": []}
    applied = {r["company"].replace("-", "") for r in csv.DictReader(open(HUB / "applications.csv"))}
    yc = json.loads(get("https://yc-oss.github.io/api/companies/hiring.json") or "[]")
    yc = [c for c in yc if c.get("status") == "Active" and re.search(r"20(2[4-9])", c.get("batch", ""))
          and {"United States of America", "America / Canada", "Remote"} & set(c.get("regions") or [])]
    jobs = []
    for c in yc:  # one page every 3 s: YC rate-limits faster crawls (about 30 min a run)
        jobs += yc_jobs(c); time.sleep(3)
    jobs.sort(key=lambda r: -r["score"])
    for r in jobs:
        r["applied_before"] = re.sub(r"[^a-z0-9]", "", r["company"].lower()) in applied
    with open(OUT / "scout.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(jobs[0]) if jobs else ["job_id"])
        w.writeheader(); w.writerows(jobs)
    new_jobs = [r for r in jobs if r["job_id"] not in seen["jobs"]]
    news = [n for n in funding() if n[1] not in seen["news"]]
    lines = [f"# Startup scout {date.today()}", f"\n{len(yc)} YC companies checked, {len(jobs)} matching roles, {len(new_jobs)} new.\n", "## New YC roles (best fit first)"]
    lines += [f"- [{r['score']}] **{r['company']}** ({r['batch']}, {r['team']} people): {r['title']}, {r['location']}, {r['salary'] or 'no salary'}"
              f"{' (applied there before)' if r['applied_before'] else ''}\n  {r['one_liner']}\n  {r['url']}\n  Founders: {r['founders']}" for r in new_jobs]
    lines += ["\n## Fresh funding news"] + [f"- [{t}]({l})" for t, l in news]
    (OUT / f"{date.today()}.md").write_text("\n".join(lines) + "\n")
    seen["jobs"] += [r["job_id"] for r in new_jobs]; seen["news"] += [l for _, l in news]
    SEEN.write_text(json.dumps(seen))
    print(f"{len(yc)} companies, {len(jobs)} roles ({len(new_jobs)} new), {len(news)} news -> {OUT / f'{date.today()}.md'}")


if __name__ == "__main__":
    main()
