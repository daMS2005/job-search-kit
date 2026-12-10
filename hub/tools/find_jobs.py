"""Find postings that match your search specs on the public job boards of your target companies.
  python3 tools/find_jobs.py [--company <name or slug>] [--min-score N]
Reads the "search" block in profile.json (or profile.example.json) and targets.csv (company, careers, ats, note;
careers = a careers-page URL or the company's board slug, ats = greenhouse/lever/ashby/smartrecruiters/workable or blank
to auto-detect). Queries each board's public, no-login API, keeps postings that pass your filters, scores them, and
merges new ones into leads.csv sorted by score. Skips URLs already in applications.csv or leads.csv. Standard library only."""
import csv, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from datetime import date
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
LEADS = HUB / "leads.csv"
FIELDS = ["found", "company", "title", "location", "workplace", "salary", "level", "score", "why", "url", "ats", "status"]
UA = {"User-Agent": "job-search-kit/1.0 (personal job search; public job-board APIs)"}
DELAY, TIMEOUT = 1.5, 20
SENIOR = re.compile(r"\b(senior|sr\.?|staff|principal|lead|head|director|manager|vp|vice president|chief)\b", re.I)
LEVEL_WORDS = re.compile(r"\b(intern(ship)?|entry[- ]level|junior|jr\.?|new grad(uate)?|graduate|early[- ]career|associate|apprentice|trainee|fellow(ship)?)\b", re.I)
NO_SPONSOR = re.compile(r"(not|unable to|cannot|can't|won't|will not|does not|do not)\s+(provide\s+|offer\s+)?sponsor|without (the need for )?(visa )?sponsorship|no (visa )?sponsorship", re.I)


def get(url):
    try:
        return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=TIMEOUT).read())
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None


def text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(s or "")))).strip()


def money(n, interval=""):
    n = float(n)
    if re.search(r"hour", str(interval), re.I) or n < 500:  # hourly -> yearly
        n *= 2080
    return int(n)


# --- one fetcher per board: each returns [{title, location, workplace, url, text, salary: (min, max) or None}] or None ---

def greenhouse(slug):
    d = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    return None if not d or "jobs" not in d else [
        {"title": j["title"], "location": (j.get("location") or {}).get("name", ""), "workplace": "", "url": j["absolute_url"],
         "text": text(j.get("content")), "salary": None} for j in d["jobs"]]


def lever(slug):
    d = get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if not isinstance(d, list):
        return None
    out = []
    for j in d:
        sr, cat = j.get("salaryRange") or {}, j.get("categories") or {}
        out.append({"title": j.get("text", ""), "location": cat.get("location", ""), "workplace": j.get("workplaceType", ""),
                    "url": j.get("hostedUrl", ""), "text": j.get("descriptionPlain", "") + " " + text(" ".join(l.get("content", "") for l in j.get("lists", []))),
                    "salary": (money(sr["min"], sr.get("interval")), money(sr["max"], sr.get("interval"))) if sr.get("min") and sr.get("max") else None})
    return out


def ashby(slug):
    d = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
    if not d or "jobs" not in d:
        return None
    out = []
    for j in d["jobs"]:
        sal = None
        for c in ((j.get("compensation") or {}).get("summaryComponents") or []):
            if c.get("compensationType") == "Salary" and c.get("minValue") and c.get("maxValue"):
                sal = (money(c["minValue"], c.get("interval")), money(c["maxValue"], c.get("interval")))
        out.append({"title": j.get("title", ""), "location": j.get("location", ""),
                    "workplace": j.get("workplaceType") or ("Remote" if j.get("isRemote") else ""),
                    "url": j.get("jobUrl", ""), "text": j.get("descriptionPlain", ""), "salary": sal})
    return out


def smartrecruiters(slug):
    d = get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100")
    if not d or not d.get("content"):
        return None
    out = []
    for j in d["content"]:
        loc = j.get("location") or {}
        out.append({"title": j.get("name", ""), "location": ", ".join(x for x in (loc.get("city"), loc.get("region"), loc.get("country")) if x),
                    "workplace": "Remote" if loc.get("remote") else "", "url": f"https://jobs.smartrecruiters.com/{slug}/{j.get('id')}",
                    "text": (j.get("experienceLevel") or {}).get("label", ""), "salary": None})
    return out


def workable(slug):
    d = get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}")
    if not d or not d.get("jobs"):
        return None
    return [{"title": j.get("title", ""), "location": ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x),
             "workplace": "Remote" if j.get("telecommuting") else "", "url": j.get("url") or j.get("application_url", ""),
             "text": text(j.get("description")), "salary": None} for j in d["jobs"]]


ATS = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby, "smartrecruiters": smartrecruiters, "workable": workable}
URL_PATTERNS = [("greenhouse", r"greenhouse\.io/(?:embed/job_board\?for=)?([\w-]+)"), ("lever", r"jobs\.lever\.co/([\w-]+)"),
                ("ashby", r"jobs\.ashbyhq\.com/([\w.-]+)"), ("smartrecruiters", r"smartrecruiters\.com/([\w-]+)"),
                ("workable", r"apply\.workable\.com/([\w-]+)")]


def detect(careers):
    """(ats, slug) candidates from a careers URL or a bare slug. A careers page on the company's own site is read once,
    only when its robots.txt allows it, to find the board it embeds."""
    for ats, pat in URL_PATTERNS:
        m = re.search(pat, careers)
        if m:
            return [(ats, m.group(1))]
    if not careers.startswith("http"):
        return [(a, careers) for a in ATS]
    rp = urllib.robotparser.RobotFileParser(urllib.parse.urljoin(careers, "/robots.txt"))
    try:
        rp.read()
        allowed = rp.can_fetch(UA["User-Agent"], careers)
    except (urllib.error.URLError, TimeoutError):
        allowed = True
    if allowed:
        try:
            page = urllib.request.urlopen(urllib.request.Request(careers, headers=UA), timeout=TIMEOUT).read().decode("utf8", "ignore")
            for ats, pat in URL_PATTERNS:
                m = re.search(pat, page)
                if m:
                    return [(ats, m.group(1))]
        except (urllib.error.URLError, TimeoutError):
            pass
    labels = (urllib.parse.urlparse(careers).hostname or "").split(".")
    while len(labels) > 2 and labels[0] in ("www", "careers", "jobs", "apply", "work", "join"):
        labels = labels[1:]
    guess = labels[0]
    return [(a, guess) for a in ATS]


def has(t, word):
    return re.search(r"(?<!\w)" + re.escape(word.lower()) + r"(?!\w)", t.lower()) is not None


def salary_in_text(t):
    m = re.search(r"\$\s?(\d[\d,.]*)\s?(k|K)?\s*(?:-|–|—|to)\s*\$?\s?(\d[\d,.]*)\s?(k|K)?(\s*(?:per|an|/)\s*hour)?", t)
    if not m:
        return None
    lo, hi = (float(m.group(i).replace(",", "")) * (1000 if m.group(i + 1) else 1) for i in (1, 3))
    return (money(lo, "hour" if m.group(5) else ""), money(hi, "hour" if m.group(5) else ""))


def score(job, s):
    """(score, level guess, why) or None when a hard filter drops the posting."""
    title, body = job["title"], job["text"]
    where = f"{job['location']} {job['workplace']}"
    if any(has(title, w) for w in s.get("exclude", [])):
        return None
    hits = [t for t in s.get("titles", []) if has(title, t)]
    if s.get("titles") and not hits:
        return None
    if SENIOR.search(title) and not any(SENIOR.search(t) for t in s.get("titles", [])):
        return None
    pts, why = 3 + (len(hits) > 1), [f"title: {', '.join(hits)}" if hits else "any title"]
    kw = [k for k in s.get("keywords", []) if has(f"{title} {body}", k)]
    if kw:
        pts += min(3, len(kw)); why.append("keywords: " + ", ".join(kw[:5]))
    level = (LEVEL_WORDS.search(title) or LEVEL_WORDS.search(body[:1500]) or [""])[0].lower()
    if any(has(f"{title} {body[:1500]}", l) for l in s.get("levels", [])):
        pts += 2; why.append(f"level: {level or 'matches'}")
    years = [int(y) for y in re.findall(r"(\d{1,2})\+?\s*(?:or more\s+)?years", body)]
    if years and s.get("max_years") is not None:
        if min(years) > s["max_years"]:
            pts -= 3; why.append(f"asks {min(years)}+ years")
        else:
            pts += 1
    remote = re.search(r"remote", where, re.I)
    hybrid = re.search(r"hybrid", where, re.I)
    city = [l for l in s.get("locations", []) if has(where, l)]
    country = [c for c in s.get("countries", []) if has(where, c)]
    if city:
        pts += 2; why.append(f"in {city[0]}" + (" (hybrid)" if hybrid else ""))
    elif remote and s.get("remote_ok"):
        pts += 2; why.append("remote")
    elif country:
        pts += 1; why.append(f"in {country[0]}")
    elif s.get("locations") or s.get("countries"):
        return None
    if hybrid and not s.get("hybrid_ok", True):
        return None
    sal = job["salary"] or salary_in_text(body)
    floor = s.get("salary_min") or 0
    if sal and floor:
        if sal[1] < floor:
            return None
        pts += sal[0] >= floor
    if s.get("needs_sponsorship") and NO_SPONSOR.search(body):
        pts -= 3; why.append("says no visa sponsorship")
    return pts, level or ("senior" if SENIOR.search(title) else ""), "; ".join(why), sal


def main():
    args = sys.argv[1:]
    only = args[args.index("--company") + 1].lower() if "--company" in args else None
    min_score = int(args[args.index("--min-score") + 1]) if "--min-score" in args else 3
    prof = HUB / "profile.json" if (HUB / "profile.json").exists() else HUB / "profile.example.json"
    spec = next((g["search"] for g in json.loads(prof.read_text()) if "search" in g), None)
    if not spec:
        sys.exit(f"no search block in {prof.name}; see profile.example.json")
    seen = set()
    if (HUB / "applications.csv").exists():
        for a in csv.DictReader(open(HUB / "applications.csv")):
            seen |= {a.get("link", ""), a.get("apply_link", "")}
    leads = list(csv.DictReader(open(LEADS))) if LEADS.exists() else []
    seen |= {l["url"] for l in leads}
    targets = [t for t in csv.DictReader(open(HUB / "targets.csv")) if t.get("company") and t.get("careers")]
    if only:
        targets = [t for t in targets if only in (t["company"].lower(), t["careers"].lower()) or only in t["careers"].lower()]
    new, today = [], date.today().isoformat()
    for t in targets:
        tries = [(t["ats"].strip().lower(), detect(t["careers"])[0][1])] if t.get("ats", "").strip() else detect(t["careers"])
        jobs, used = None, ""
        for ats, slug in tries:  # when guessing, keep the board with the most postings (a slug can exist on several)
            if ats in ATS:
                found = ATS[ats](slug)
                time.sleep(DELAY / 3)
                if found is not None and len(found) > len(jobs or []):
                    jobs, used = found, f"{ats}:{slug}"
        if jobs is None:
            print(f"  {t['company']}: no public board found (set ats and the exact slug in targets.csv)")
            continue
        kept = 0
        for j in jobs:
            if not j["url"] or j["url"] in seen:
                continue
            r = score(j, spec)
            if not r or r[0] < min_score:
                continue
            pts, level, why, sal = r
            seen.add(j["url"]); kept += 1
            new.append({"found": today, "company": t["company"], "title": j["title"], "location": j["location"], "workplace": j["workplace"],
                        "salary": f"{sal[0]:,}-{sal[1]:,}" if sal else "", "level": level, "score": pts, "why": why,
                        "url": j["url"], "ats": used.split(":")[0], "status": "new"})
        print(f"  {t['company']} ({used}): {len(jobs)} postings, {kept} new matches" + ("" if t.get("ats") else f"  (detected; set ats={used.split(':')[0]} in targets.csv to skip detection)"))
        time.sleep(DELAY)
    rows = sorted(leads + new, key=lambda r: (r["status"] != "new", -int(r["score"] or 0)))
    tmp = LEADS.with_suffix(".tmp")
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    tmp.replace(LEADS)
    print(f"{len(new)} new leads from {len(targets)} companies -> {LEADS}")
    for r in sorted(new, key=lambda r: -r["score"])[:10]:
        print(f"  [{r['score']}] {r['company']}: {r['title']} ({r['location'] or r['workplace']}) {r['salary']}  {r['why']}")


if __name__ == "__main__":
    main()
