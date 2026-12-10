"""Merge one subagent result into the global ledgers, then rebuild the copypad.
  python3 tools/merge.py result.json
result.json = {"applications": {...}, "companies": {...}} as returned by a prep subagent."""
import csv, json, subprocess, sys
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
r = json.loads(Path(sys.argv[1]).read_text())


def load(name):
    f = HUB / name
    return next(csv.reader(open(f))), list(csv.DictReader(open(f)))


def save(name, header, rows):
    """Write to a temp file and rename, so a failure never truncates the ledger; extra columns are kept in the last field."""
    path = HUB / name
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            extra = r.pop(None, None)
            if extra:
                r[header[-1]] = " | ".join([r.get(header[-1]) or "", *extra])
            w.writerow(r)
    tmp.replace(path)


h, apps = load("applications.csv")
app = r["applications"]
existing = next((a for a in apps if a["folder"] == app["folder"]), None)
aid = existing["id"] if existing else f"A{max(int(a['id'][1:]) for a in apps) + 1}"
if not existing:
    apps.append({k: str(app.get(k, "")) for k in h} | {"id": aid})
    save("applications.csv", h, apps)

h, comps = load("companies.csv")
if not any(c["company"] == r["companies"]["company"] for c in comps):
    comps.append({k: str(r["companies"].get(k, "")) for k in h})
    save("companies.csv", h, comps)

ledger = HUB / "companies" / app["company"] / "ledger.csv"
h, rows = next(csv.reader(open(ledger))), list(csv.DictReader(open(ledger)))
folder_date = Path(app["folder"]).name[:10]
# several roles on one date: tag only rows that name this role (folder, title, or [Tag]); the rest stay company-wide
siblings = len(list(ledger.parent.glob(folder_date + "-*"))) > 1
tag = Path(app.get("resume", "")).stem.split("_Resume_")[-1]
marks = [Path(app["folder"]).name, app["role"], tag, "[" + tag.split("_")[-1] + "]"]
for row in rows:
    if not row["application"] and row["kind"] not in ("about",) and row["date"] == folder_date:
        if not siblings or any(m and m in row["title"] + row["file_or_sources"] for m in marks):
            row["application"] = aid
save(ledger.relative_to(HUB), h, rows)

subprocess.run([sys.executable, str(HUB / "copypad.py")], check=True, stdout=subprocess.DEVNULL)
print(aid, app["company"], app["role"])
