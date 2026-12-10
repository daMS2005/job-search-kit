"""Portfolio traffic report from site/analytics.js events -> traffic-report.md in the hub.
  python3 tools/traffic.py <events.jsonl | https://url-returning-json> [--days N]
A URL may return a JSON list of events or Upstash's {"result": [...]} (e.g. <UPSTASH_REDIS_REST_URL>/lrange/events/0/-1);
set TRAFFIC_TOKEN to send it as a Bearer token. Excludes bots, notrack events and sessions matching known-visitors.json.
Unique and returning visitors are approximate: the tracker stores no identifiers, so a visitor is a coarse key
(city, OS, browser, screen width, language, time zone)."""
import csv, json, os, re, statistics, sys, urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
EXPECTED_DROP = re.compile(r"footer|legal|privacy|imprint|colophon|credits", re.I)
WORK = re.compile(r"work|project|portfolio|case|gallery|selected", re.I)
SIGNAL_DAYS, LONG_DWELL = 14, 60


def load(src):
    if re.match(r"https?://", src):
        req = urllib.request.Request(src, headers={"Authorization": f"Bearer {os.environ['TRAFFIC_TOKEN']}"} if os.environ.get("TRAFFIC_TOKEN") else {})
        data = json.loads(urllib.request.urlopen(req, timeout=60).read())
        items = data.get("result", data) if isinstance(data, dict) else data
    else:
        items = [l for l in Path(src).read_text().splitlines() if l.strip()]
    return [json.loads(i) if isinstance(i, str) else i for i in items]


def when(t):
    return datetime.fromtimestamp(t / 1000) if isinstance(t, (int, float)) else datetime.fromisoformat(str(t).replace("Z", "+00:00")).replace(tzinfo=None)


def source(pv):
    if pv.get("source"):
        return pv["source"]
    if pv.get("utm"):
        return pv["utm"].lower()
    host = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", pv.get("ref", ""))
    for name, pat in (("linkedin", r"linkedin\.|lnkd\.in"), ("google", r"google\."), ("github", r"github\."), ("email", r"mail\.|outlook\.")):
        if re.search(pat, host):
            return name
    return host or "direct"


def sessions_from(events, known):
    by = defaultdict(list)
    for ev in events:
        if ev.get("sid") and not ev.get("bot") and not ev.get("notrack"):
            by[ev["sid"]].append(ev)
    out, excluded = [], 0
    for sid, evs in by.items():
        evs.sort(key=lambda e: when(e["t"]))
        pv = next((e for e in evs if e["e"] == "pageview"), None)
        if not pv:
            continue
        s = {"sid": sid, "start": when(pv["t"]), "page": pv.get("page") or pv.get("m", ""), "source": source(pv),
             "campaign": pv.get("campaign", ""), "device": pv.get("device", "unknown"), "city": pv.get("city", ""),
             "country": pv.get("country", ""), "os": pv.get("os", ""), "browser": pv.get("browser", ""), "vw": pv.get("vw", ""),
             "ref": pv.get("ref", ""),
             "key": "|".join(str(pv.get(k, "")) for k in ("city", "os", "browser", "vw", "lang", "tz")),
             "scroll": {int(e["m"]) for e in evs if e["e"] == "scroll" and str(e.get("m", "")).isdigit()},
             "sections": {e["m"]: e.get("i") for e in evs if e["e"] == "section"},
             "clicks": [(e["e"], e.get("label") or e.get("m", "")) for e in evs if e["e"] not in ("pageview", "scroll", "section", "visit-end")],
             "dwell": next((e.get("dwell", {}) for e in evs if e["e"] == "visit-end"), {}),
             "seconds": next((int(e["m"]) for e in evs if e["e"] == "visit-end" and str(e.get("m", "")).isdigit()), None)}
        if any(match(s, rule) for rule in known):
            excluded += 1
            continue
        out.append(s)
    return out, excluded


def match(s, rule):
    """A known-visitors rule matches when every field it names (city, country, os, browser, device, vw, source) is equal."""
    fields = {k: v for k, v in rule.items() if k not in ("label", "note")}
    return bool(fields) and all(str(s.get(k, "")).lower() == str(v).lower() for k, v in fields.items())


def pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "-"


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]


def retention(ss):
    """Sections of one page in page order: share of sessions reaching each, median dwell, drop from the previous one."""
    order = defaultdict(list)
    for s in ss:
        for rank, (sec, i) in enumerate(sorted(s["sections"].items(), key=lambda kv: (kv[1] is None, kv[1]))):
            order[sec].append(i if i is not None else rank)
    secs = sorted(order, key=lambda k: statistics.median(order[k]))
    rows, prev = [], 1.0
    for sec in secs:
        reach = sum(sec in s["sections"] for s in ss) / len(ss)
        dw = [s["dwell"][sec] for s in ss if s["dwell"].get(sec)]
        rows.append([sec, reach, round(statistics.median(dw)) if dw else 0, prev - reach])
        prev = reach
    return rows


def ledger_dates():
    """(date, company, what) for every application and outreach send in the hub."""
    out = []
    names = {c["company"]: c for c in csv.DictReader(open(HUB / "companies.csv"))} if (HUB / "companies.csv").exists() else {}
    if (HUB / "applications.csv").exists():
        for a in csv.DictReader(open(HUB / "applications.csv")):
            if a["applied"]:
                out.append((date.fromisoformat(a["applied"]), a["company"], f"applied {a['id']} {a['role']}"))
    for f in (HUB / "companies").glob("*/people.csv"):
        for p in csv.DictReader(open(f)):
            if p.get("dm_date"):
                out.append((date.fromisoformat(p["dm_date"]), f.parent.name, f"outreach to {p['name']}"))
    return out, names


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    known_file = HUB / "known-visitors.json"
    known = json.loads(known_file.read_text()).get("visitors", []) if known_file.exists() else []
    ss, excluded = sessions_from(load(args[0]), known)
    if "--days" in sys.argv:
        cut = datetime.now() - timedelta(days=int(sys.argv[sys.argv.index("--days") + 1]))
        ss = [s for s in ss if s["start"] >= cut]
    if not ss:
        sys.exit("no sessions to report")
    n = len(ss)
    first, last = min(s["start"] for s in ss).date(), max(s["start"] for s in ss).date()
    keys = Counter(s["key"] for s in ss)
    days_per_key = defaultdict(set)
    for s in ss:
        days_per_key[s["key"]].add(s["start"].date())
    md = [f"# Traffic report {first} to {last}", "",
          f"{n} sessions, about {len(keys)} unique visitors; {excluded} sessions excluded as known visitors (bots and notrack are dropped before counting).", ""]

    md += ["## Sessions by day", ""] + table(["day", "sessions", "visitors (approx.)"], [
        [d, sum(s["start"].date() == d for s in ss), len({s["key"] for s in ss if s["start"].date() == d})]
        for d in sorted({s["start"].date() for s in ss})]) + [""]

    md += ["## Sources", ""] + table(["source", "sessions", "share"], [[k, v, pct(v, n)] for k, v in Counter(s["source"] for s in ss).most_common()])
    camps = Counter(s["campaign"] for s in ss if s["campaign"])
    md += ([""] + table(["UTM campaign", "sessions"], camps.most_common()) if camps else []) + [""]

    md += ["## Devices", ""] + table(["device", "sessions", "share"], [[k, v, pct(v, n)] for k, v in Counter(s["device"] for s in ss).most_common()]) + [""]

    md += ["## Scroll funnel", ""] + table(["depth", "sessions", "share"], [[f"{m}%", c, pct(c, n)] for m in (25, 50, 75, 100) for c in [sum(m in s["scroll"] for s in ss)]]) + [""]

    md += ["## Section retention (page order)", "",
           "Share of the page's sessions that reached each section, median seconds spent there, and the drop from the section before. "
           "Drops at footers and legal sections are expected; the steepest unexpected drop is where to make one change.", ""]
    pages = defaultdict(list)
    for s in ss:
        pages[s["page"]].append(s)
    for page, group in sorted(pages.items(), key=lambda kv: -len(kv[1])):
        rows = retention(group)
        if not rows:
            continue
        flagged = sorted((r for r in rows if not EXPECTED_DROP.search(r[0]) and r[3] > 0), key=lambda r: -r[3])[:2]
        md += [f"### {page} ({len(group)} sessions)", ""] + table(["section", "reached", "curve", "median dwell (s)", "drop", ""], [
            [r[0], pct(r[1], 1), "█" * round(r[1] * 20), r[2], pct(r[3], 1) if r[3] > 0 else "",
             "expected" if EXPECTED_DROP.search(r[0]) and r[3] > 0 else ("**steepest drop**" if r is (flagged[0] if flagged else None) else ("next steepest" if r in flagged else ""))]
            for r in rows]) + [""]
        if flagged:
            r = flagged[0]
            md += [f"Steepest unexpected drop: {pct(r[3], 1)} of sessions leave before **{r[0]}**. Form one hypothesis about the section before it and make one change there (see the portfolio-traffic skill).", ""]

    clicks = Counter()
    for s in ss:
        for kind, label in set(s["clicks"]):
            if kind in ("work-item", "cv", "contact", "outbound"):
                clicks[(kind, label)] += 1
    md += ["## Click-through on key targets", ""] + (table(["kind", "target", "sessions", "click-through"], [[k, l, c, pct(c, n)] for (k, l), c in clicks.most_common(20)])
                                                    if clicks else ["No work-item, CV, contact or outbound clicks yet."]) + [""]

    returning = {k for k, d in days_per_key.items() if len(d) > 1}
    md += ["## Returning visitors", "", f"{len(returning)} of about {len(keys)} visitors came back on another day (approximate).", ""]

    dates, companies = ledger_dates()
    signals = []
    for s in ss:
        d = s["start"].date()
        latest = {}
        for ld, co, what in sorted(dates):
            if 0 <= (d - ld).days <= SIGNAL_DAYS:
                latest[co] = (ld, co, what)  # most recent application or send per company
        near = list(latest.values())
        work_dwell = sum(v for k, v in s["dwell"].items() if WORK.search(k))
        why, matched = [], False
        for ld, co, what in near:
            c = companies.get(co, {})
            host = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", c.get("website", ""))
            hq = c.get("hq", "").split(",")[0].strip().lower()
            ref_host = re.sub(r"^https?://(www\.)?([^/]+).*", r"\2", s["ref"])
            hits = [m for m, ok in (("referrer is their site", host and host == ref_host), ("same city as their HQ", hq and hq == s["city"].lower())) if ok]
            matched = matched or bool(hits)
            why.append(f"{(d - ld).days} days after {what} at {c.get('name', co)}" + (f" ({', '.join(hits)})" if hits else ""))
        if s["key"] in returning and any(WORK.search(k) for k in s["sections"]):
            why.append("repeat visitor who reached the work")
        if work_dwell >= LONG_DWELL:
            why.append(f"{work_dwell}s on work sections")
        if near and (matched or len(why) > len(near)):
            signals.append([d, s["source"], f"{s['city']} {s['country']}".strip() or "?", s["device"], "; ".join(why)])
    md += ["## Possible hiring signals", "",
           f"Sessions within {SIGNAL_DAYS} days of an application or outreach send that also came back to the work, spent {LONG_DWELL}+ seconds on work sections, "
           "or match the company's site or city. Coarse data: treat these as hints, never as proof of who visited.", ""]
    md += table(["day", "source", "place", "device", "why"], sorted(signals, key=lambda r: r[0])) if signals else ["None in this window."]
    md += [""]

    changes = HUB / "traffic-changes.csv"
    rows = [r for r in csv.DictReader(open(changes)) if r.get("date")] if changes.exists() else []
    if rows:
        md += ["## Change log check", "", "Reach of the changed section in equal windows before and after each change (call it at 50+ sessions a side or 2+ weeks).", ""]
        out = []
        for r in rows:
            d = date.fromisoformat(r["date"])
            span = min(28, max(1, (last - d).days))
            before = [s for s in ss if s["page"] == r["page"] and d - timedelta(days=span) <= s["start"].date() < d]
            after = [s for s in ss if s["page"] == r["page"] and d <= s["start"].date() < d + timedelta(days=span)]
            reach = lambda g: pct(sum(r["section"] in s["sections"] for s in g), len(g))
            verdict = "too early" if min(len(before), len(after)) < 50 and span < 14 else "enough data to decide"
            out.append([r["date"], r["page"], r["section"], r["change"], f"{reach(before)} of {len(before)}", f"{reach(after)} of {len(after)}", verdict])
        md += table(["date", "page", "section", "change", "before", "after", "status"], out) + [""]

    report = HUB / "traffic-report.md"
    report.write_text("\n".join(md) + "\n")
    print(f"{n} sessions -> {report}")


if __name__ == "__main__":
    main()
