"""Local server for the job hub (http://127.0.0.1:8790; set JOBHUB_PORT to use another port). Run it in the background, or at login with tools/com.example.jobhub.plist (macOS).
  /           copypad, rebuilt from the hub data on every load
  /outreach   everyone to contact, with message, channel and a green-light checkbox
Approvals live in outreach-approvals.json, keyed by company|name and tied to the exact message text."""
import csv, hashlib, json, os, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
APPROVALS = HUB / "outreach-approvals.json"
FLAGS = HUB / "outreach-flags.json"  # key -> why the review doubts this row; you decide those yourself
CONTACTED = ("sent", "replied", "no-reply", "followed-up")


def digest(text):
    return hashlib.sha256(text.strip().encode()).hexdigest()[:16]


def load_approvals(path=APPROVALS):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def save_json(path, data):
    tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")  # one per writer: two agents saving at once collided
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    tmp.replace(path)


def outreach_rows():
    apps, state = {}, {}
    for a in csv.DictReader(open(HUB / "applications.csv")):
        apps.setdefault(a["company"], []).append(f"{a['id']} {a['role']} ({a['status']})")
        state.setdefault(a["company"], {})[a["id"]] = a["status"]
    names = {c["company"]: c["name"] for c in csv.DictReader(open(HUB / "companies.csv"))}
    approvals, flags, rows = load_approvals(), load_approvals(FLAGS), []
    for f in sorted((HUB / "companies").glob("*/people.csv")):
        company = f.parent.name
        if company.startswith("_"):
            continue
        for p in csv.DictReader(open(f)):
            if not p.get("name"):
                continue
            key = f"{company}|{p['name']}"
            ap = approvals.get(key)
            rows.append({"key": key, "company": names.get(company, company), "slug": company,
                         "applications": apps.get(company, []), "name": p["name"], "title": p.get("title", ""),
                         "why": p.get("why", ""), "link": p.get("link", ""), "email": p.get("email", ""),
                         "channel": p.get("channel", ""), "status": p.get("dm_status", ""), "sent": p.get("dm_date", ""),
                         "draft": p.get("draft", ""), "reply": p.get("reply", ""), "flag": flags.get(key, ""),
                         "approved": bool(ap and ap.get("hash") == digest(p.get("draft", "")))})
    # No double dipping: one contact per person per channel kind (email vs LinkedIn), matched by
    # LinkedIn vanity, email or name across all companies. Contacted rows claim first; holds claim nothing.
    # A general recruiter (why starts "general: A23,...") is not needed once every role it names has a
    # contacted tied recruiter (why starts "tied: A23,...").
    owned = {}
    for r in rows:
        m = re.match(r"tied: ([A\d,]+)", r["why"])
        if m and r["status"] in CONTACTED:
            for a in m.group(1).split(","):
                owned.setdefault(a, r["key"])
    seen = {}
    for r in sorted(rows, key=lambda r: (r["status"] not in CONTACTED, r["sent"], r["key"])):
        kind = "email" if r["channel"].lower() == "email" else "linkedin"
        ids = {r["name"].lower().replace("(email)", "").strip()}
        if "/in/" in r["link"]:
            ids.add(r["link"].split("/in/")[1].strip("/").lower())
        if r["email"]:
            ids.add(r["email"].lower())
        keys = {(kind, i) for i in ids}
        r["dupe"] = next((seen[k] for k in keys if k in seen), "")
        m = re.match(r"general: ([A\d,]+)", r["why"])
        if m and not r["dupe"] and r["status"] not in CONTACTED and all(a in owned for a in m.group(1).split(",")):
            r["dupe"] = "role recruiter " + owned[m.group(1).split(",")[0]]
        if not r["status"].startswith("hold"):
            for k in keys:
                seen.setdefault(k, r["key"])
    # A draft goes stale when the applications ledger moves on: the role was rejected or withdrawn,
    # or the note says "about to apply" / "applied" and that is no longer (or not yet) true.
    for r in rows:
        mine = state.get(r["slug"], {})
        if r["dupe"] or r["status"] in CONTACTED or r["status"].startswith("hold") or not mine:
            continue
        live = [mine[i] for i in ([i for i in re.findall(r"\bA\d+\b", r["why"]) if i in mine] or mine) if mine[i] not in ("rejected", "withdrawn", "ghosted")]
        applied = [s for s in live if s not in ("interested", "applying")]
        if not live:
            r["dupe"] = "stale: no active role at this company"
        elif "about to apply" in r["draft"] and len(applied) == len(live):
            r["dupe"] = "stale: says about to apply, but you have applied"
        elif re.search(r"I (just |recently )?applied", r["draft"]) and not applied:
            r["dupe"] = "stale: says applied, but you have not applied yet"
    # Who each person is, and the next batch for the recruiter-vs-peer test: one of each at the
    # same company (same role, same day), 10 pairs, only rows that can be sent as they are.
    for r in rows:
        r["kind"] = ("alum" if r["why"].startswith("alum") else
                     "recruiter" if re.match(r"(tied|general):", r["why"]) or re.search(r"recruit|talent|sourc|campus", r["title"], re.I) else
                     "exec" if re.search(r"founder|\bceo\b|\bcto\b|\bcoo\b|chief|head of|\bvp\b|president|director|professor", r["title"], re.I) else
                     "peer")
    ready = [r for r in rows if r["status"] == "drafted" and not r["dupe"] and r["channel"] == "LinkedIn invite"
             and "/in/" in r["link"] and not re.search("unverified|VERIFY", r["title"] + r["why"])]
    pairs = 0
    for slug in sorted({r["slug"] for r in ready}):
        pair = [next((r for r in ready if r["slug"] == slug and r["kind"] == k), None) for k in ("recruiter", "peer")]
        if all(pair) and pairs < 10:
            pairs += 1
            for r in pair:
                r["batch"] = True
    return sorted(rows, key=lambda r: r["company"].lower())


def update_person(key, **fields):
    company, name = key.split("|", 1)
    f = HUB / "companies" / company / "people.csv"
    header, rows = next(csv.reader(open(f))), list(csv.DictReader(open(f)))
    for r in rows:
        r.pop(None, None)
        if r["name"] == name:
            r.update({k: v for k, v in fields.items() if k in header})
    tmp = f.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(f)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="text/html; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            subprocess.run([sys.executable, str(HUB / "copypad.py")], stdout=subprocess.DEVNULL)
            return self.send(200, (HUB / "copypad" / "index.html").read_bytes())
        if path == "/outreach":
            return self.send(200, (HUB / "tools" / "outreach.html").read_bytes())
        if path == "/api/outreach":
            return self.send(200, json.dumps(outreach_rows(), ensure_ascii=False), "application/json")
        self.send(404, "not found")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        key = body.get("key", "")
        if self.path == "/api/approve":
            approvals = load_approvals()
            if key == "*":  # one click green-lights every reviewed row: sendable as it is and not flagged
                for r in outreach_rows():
                    if (r["status"] == "drafted" and r["draft"].strip() and not r["dupe"] and not r["flag"]
                            and (r["email"] if r["channel"] == "Email" else "/in/" in r["link"])):
                        approvals[r["key"]] = {**approvals.get(r["key"], {}), "hash": digest(r["draft"]), "at": time.strftime("%Y-%m-%d %H:%M")}
                save_json(APPROVALS, approvals)
                return self.send(200, "{}", "application/json")
            row = next((r for r in outreach_rows() if r["key"] == key), None)
            if not row or (body.get("approved") and row["dupe"]):
                return self.send(409 if row else 404, "{}", "application/json")
            if body.get("approved"):
                approvals[key] = {**approvals.get(key, {}), "hash": digest(row["draft"]), "at": time.strftime("%Y-%m-%d %H:%M")}
            else:
                approvals.pop(key, None)
            save_json(APPROVALS, approvals)
            return self.send(200, "{}", "application/json")
        if self.path == "/api/edit":
            fields = {k: body[k] for k in ("draft", "channel", "email") if k in body}
            update_person(key, **fields)  # a new draft no longer matches the approved hash, so it needs re-approval
            return self.send(200, "{}", "application/json")
        self.send(404, "{}", "application/json")


if __name__ == "__main__":
    os.chdir(HUB)
    port = int(os.environ.get("JOBHUB_PORT", 8790))
    print(f"job hub on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
