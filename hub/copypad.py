"""Build copypad/index.html: one view per job posting (newest first) with one-click copy for every field.
Run: python3 copypad.py (tools/hubserver.py runs it on every page load at http://127.0.0.1:8790).
Reads profile.json, or profile.example.json until you create it."""
import csv, json, re
from pathlib import Path

HUB = Path(__file__).parent
names = {c["company"]: c["name"] for c in csv.DictReader(open(HUB / "companies.csv"))}


def abs_path(v):
    if isinstance(v, list):
        return ", ".join(map(abs_path, v))
    return str(HUB / v) if v.endswith(".pdf") and not v.startswith("/") else v


apps = []
for a in csv.DictReader(open(HUB / "applications.csv")):
    folder = HUB / a["folder"]
    files = [{"name": p.name, "path": str(p)} for p in
             [*sorted(folder.glob("*_Resume_*.pdf")), *sorted(folder.glob("*_Cover_Letter_*.pdf"))] if p.exists()]
    sections = {}
    if (folder / "form.json").exists():
        for q in json.loads((folder / "form.json").read_text()):
            sections.setdefault(q.get("section", "Form"), []).append(
                {"label": q["label"], "value": abs_path(q["value"]), "note": q.get("note", "")})
    letter = ""
    if (folder / "cover-letter.txt").exists():
        letter = re.sub(r"\\\n", "\n", (folder / "cover-letter.txt").read_text()).strip()
    dms = []
    people = HUB / "companies" / a["company"] / "people.csv"
    if people.exists():
        dms = [{"name": p["name"], "title": p["title"], "link": p["link"], "draft": p["draft"]}
               for p in csv.DictReader(open(people)) if p["draft"]]
    apps.append({**{k: a[k] for k in ("id", "role", "found", "deadline", "status", "location", "salary",
                                      "work_mode", "apply_link", "link")},
                 "company": names.get(a["company"], a["company"]), "files": files,
                 "sections": [{"title": t, "fields": f} for t, f in sections.items()],
                 "letter": letter, "dms": dms})
apps.sort(key=lambda x: (x["found"], int(x["id"][1:])), reverse=True)

profile = HUB / "profile.json" if (HUB / "profile.json").exists() else HUB / "profile.example.json"
leads = list(csv.DictReader(open(HUB / "leads.csv"))) if (HUB / "leads.csv").exists() else []
data = {"profile": [g for g in json.loads(profile.read_text()) if "fields" in g], "apps": apps, "leads": leads}
template = (HUB / "copypad.template.html").read_text()
out = HUB / "copypad"
out.mkdir(exist_ok=True)
(out / "index.html").write_text(template.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
print(out / "index.html")
