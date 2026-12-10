"""Final step for every application: status, keyword coverage, evidence fit, CV and letter checks, then the review shelf.
  python3 tools/preflight.py companies/<company>/<application-folder> [Company_RoleTag] [--reopen]
Exits 1 if anything fails. When everything passes it opens the CV and letter once per application (marker: .shelf)
in the app named by the JOBHUB_SHELF_APP environment variable (macOS, e.g. JOBHUB_SHELF_APP=Dropover or Preview).
Without it, it just prints the file paths. --reopen opens them again."""
import csv, os, re, subprocess, sys, time
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
folder = (HUB / sys.argv[1]).resolve() if not sys.argv[1].startswith("/") else Path(sys.argv[1])
reopen = "--reopen" in sys.argv
args = [a for a in sys.argv[1:] if a != "--reopen"]
tag = args[1] if len(args) > 1 else None
rel = str(folder.relative_to(HUB))
row = next((r for r in csv.DictReader(open(HUB / "applications.csv")) if r["folder"] == rel), None)
if row and row["status"] in ("applied", "interviewing", "offer", "rejected", "withdrawn", "ghosted"):
    print(f"{row['id']} is '{row['status']}': nothing to prepare"); sys.exit(0)
if not tag and row and "_Resume_" in row["resume"]:  # rebuild under the tracked name, never a second copy
    tag = Path(row["resume"]).stem.split("_Resume_")[-1]

posting = next((p for p in sorted(folder.glob("*.txt")) if not p.name.startswith("cover-letter")), None)
fails = [] if posting else ["no saved posting .txt in the folder"]

# keyword coverage: terms from your own vocabulary (tools/terms.txt) that the posting uses, on the CV or not
terms = [t.strip() for t in (HUB / "tools" / "terms.txt").read_text().splitlines() if t.strip() and not t.startswith("#")]
has = lambda text, t: re.search(r"(?<![\w+#])" + re.escape(t.lower()) + r"(?![\w+#])", text) is not None
post_text = posting.read_text().lower() if posting else ""
cv_tex = (folder / "resume.tex").read_text().lower() if (folder / "resume.tex").exists() else ""
cv_text = re.sub(r"\\[a-z]+|[{}]", " ", cv_tex)
wanted = [t for t in terms if has(post_text, t)]
hit = [t for t in wanted if has(cv_text, t)]
print(f"Keywords: {len(hit)}/{len(wanted)} posting terms on the CV" + ("" if terms else " (tools/terms.txt is empty; add the words your field's postings use)"))
print("  on CV:  " + ", ".join(hit))
print("  missing (add only if true): " + ", ".join(t for t in wanted if t not in hit))

# evidence fit: how many posting terms each item in notes.md sections 3-5 covers, so the best ones go on the CV
notes = HUB / "notes.md"
text = notes.read_text() if notes.exists() else ""
if "## 3." in text and "## 6." in text:
    items, cur, in5 = {}, None, False
    for line in text[text.index("## 3."):text.index("## 6.")].splitlines():
        m = re.match(r"- \*\*(.+?)\*\*", line)
        if line.startswith("## 5."):
            in5, cur = True, None
        elif line.startswith("### "):
            cur = re.split(r" [—(|]", line[4:])[0].strip(); items[cur] = ""
        elif in5 and m:
            cur = m.group(1).split(" (")[0]; items[cur] = line.lower()
        elif cur:
            items[cur] += " " + line.lower()
    print("Evidence fit (posting terms each item in notes.md covers; * = on this CV):")
    for name, body in sorted(items.items(), key=lambda kv: -sum(has(kv[1], t) for t in wanted)):
        print(f"  {'*' if name.lower().split()[0] in cv_text else ' '} {sum(has(body, t) for t in wanted):2d}  {name}")

check = lambda *a: subprocess.run([sys.executable, str(HUB / "tools" / "cvcheck.py"), *a], capture_output=True, text=True).stdout.strip()
letter_txt = folder / "cover-letter.txt"
letter_tag = tag or next((p.stem.split("_Cover_Letter_")[-1] for p in folder.glob("*_Cover_Letter_*.pdf")), None)
if letter_txt.exists():
    out = check("--letter", str(letter_txt), letter_tag or re.sub(r"[^A-Za-z0-9]", "", folder.parent.name.title()))
    if out != "OK": fails += [f"letter: {l}" for l in out.splitlines()]
else:
    fails.append("no cover-letter.txt in the folder")
if (folder / "resume.tex").exists():
    out = check(str(folder / "resume.tex"), *([tag] if tag else []))
    if out != "OK": fails += [f"cv: {l}" for l in out.splitlines()]
else:
    fails.append("no resume.tex in the folder")

if fails:
    print("PREFLIGHT FAILED:\n  " + "\n  ".join(fails)); sys.exit(1)
newest = lambda pat: max(folder.glob(pat), key=lambda p: p.stat().st_mtime, default=None)
files = [p for p in (newest("*_Resume_*.pdf"), newest("*_Cover_Letter_*.pdf")) if p]
marker, app = folder / ".shelf", os.environ.get("JOBHUB_SHELF_APP")
if not app or (marker.exists() and not reopen):
    print("PREFLIGHT OK: " + ", ".join(str(p) for p in files)); sys.exit(0)
subprocess.run(["open", "-a", app, *map(str, files)])
marker.write_text(time.strftime("%Y-%m-%d %H:%M"))
time.sleep(4)  # some shelf apps drop files opened in quick succession
print(f"PREFLIGHT OK, opened in {app}: " + ", ".join(p.name for p in files))
