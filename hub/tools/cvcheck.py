"""Build a CV or cover letter and refuse to pass it unless the format is clean.
  python3 tools/cvcheck.py path/to/resume.tex [Company_RoleTag]
  python3 tools/cvcheck.py --letter path/to/cover-letter.txt Company
Exits 1 and lists every problem; fix them and rerun until it prints OK.
Only format checks: one page, page filled, no dangling lines, no slop words, straight quotes, no em dashes,
and a letter that does not repeat the CV. Content is your call.
Needs xelatex (and pandoc for letters). Reads PDFs with tools/pdftext (macOS: swiftc -O tools/pdftext.swift -o tools/pdftext)
or, when that is missing, pdftotext/pdfinfo from poppler."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

HUB = Path(__file__).resolve().parent.parent
PDFTEXT = HUB / "tools" / "pdftext"
env = dict(os.environ, TEXINPUTS=f"{HUB / 'resumes'}:")
MIN_CV_TEXT_LINES = 45  # tuned for resumes/common.tex at 10pt; lower it if your layout is airier


def file_prefix():
    """'Alex Example' -> 'Alex_Example', from the Full name field in profile.json (or profile.example.json)."""
    for name in ("profile.json", "profile.example.json"):
        p = HUB / name
        if p.exists():
            for group in json.loads(p.read_text()):
                for label, value in group.get("fields", []):
                    if label == "Full name" and value and not value.startswith("<"):
                        return re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_")
    return "My"


PREFIX = file_prefix()


def xelatex(cwd, args):
    result = subprocess.run(["xelatex", "-interaction=nonstopmode", *args], cwd=cwd, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError(f"xelatex failed for {args[-1]} (rerun it by hand to see the log)")


def clean(cwd, stem):
    for ext in (".aux", ".log", ".out"):
        (cwd / f"{stem}{ext}").unlink(missing_ok=True)
    (cwd / "body.tex").unlink(missing_ok=True)


def render(pdf):
    """(page count, non-empty text lines) of a PDF."""
    if not pdf.exists():
        raise RuntimeError(f"expected PDF was not created: {pdf.name}")
    if PDFTEXT.exists():
        out = subprocess.run([str(PDFTEXT), str(pdf)], capture_output=True, text=True).stdout.splitlines()
        pages, text = int(out[0]), out[1:]
    elif shutil.which("pdftotext"):
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
        pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout.splitlines()
    else:
        raise RuntimeError("no PDF reader: compile tools/pdftext.swift (macOS) or install poppler (pdftotext)")
    return pages, [l.strip() for l in text if l.strip()]


SLOP = re.compile(r"\b(additionally|crucial|delve|enduring|enhance[ds]?|fostering|garner|interplay|intricate|landscape|pivotal|showcas\w*|tapestry|testament|underscor\w*|vibrant|leverag\w*|utiliz\w*|passionate|synergy|fast-paced|seamless\w*|cutting-edge|spearhead\w*|serves as|stands as|boasts|not just|in order to|I am writing to)\b", re.I)


def slop(text, where):
    return [f"{where}: AI-slop phrase '{m}' (see the unslop skill)" for m in sorted({m.group(0) for m in SLOP.finditer(text)})]


def typography(text, where):
    errs = []
    if "—" in text:
        errs.append(f"em dash in {where}")
    if re.search(r"[“”‘’]", text):
        errs.append(f"curly quotes in {where}")
    return errs


def dangling(lines):
    bad = []
    for prev, cur in zip(lines, lines[1:]):
        if re.fullmatch(r"[\d\s–-]+|[A-Z][\w.\- ]*, [A-Z][\w.\- ]*", cur):  # right-aligned dates and locations come out as their own line
            continue
        if len(cur.split()) <= 2 and len(prev) >= 85 and not (cur.isupper() and not re.search(r"\d", cur)) and not cur.startswith("●"):
            bad.append(f"dangling line '{cur}' after '…{prev[-40:]}'")
    return bad


def resume_name(tex, tag=None):
    """<Prefix>_Resume_<Company> inside an application folder (same tag as the letter); base CVs keep their stem."""
    if tag:
        return f"{PREFIX}_Resume_{tag}"
    if tex.parent.parent.parent.name != "companies":
        return tex.stem
    letters = sorted(tex.parent.glob("*_Cover_Letter_*.pdf"))
    if letters:
        return f"{PREFIX}_Resume_" + letters[0].stem.split("_Cover_Letter_")[-1]
    import csv
    names = {c["company"]: c["name"] for c in csv.DictReader(open(HUB / "companies.csv"))}
    return f"{PREFIX}_Resume_" + re.sub(r"[^A-Za-z0-9]", "", names.get(tex.parent.parent.name, tex.parent.parent.name))


def check_cv(tex, tag=None):
    cwd, src = tex.parent, tex.read_text()
    errs = typography(src, "CV") + slop(src, "CV")
    job = resume_name(tex, tag)
    output = cwd / f"{job}.pdf"
    output.unlink(missing_ok=True)
    xelatex(cwd, [f"-jobname={job}", tex.name])
    clean(cwd, job)
    pages, lines = render(output)
    if pages != 1:
        errs.append(f"{pages} pages; must be exactly 1")
    if pages == 1 and len(lines) < MIN_CV_TEXT_LINES:
        errs.append(f"underfilled page ({len(lines)} rendered text lines; need at least {MIN_CV_TEXT_LINES}); add real, relevant content")
    if pages == 1:  # fill the page: fail if two more lines would still fit
        probe = cwd / "_fillprobe.tex"
        probe.write_text(src.replace("\\end{document}", "\\vspace*{2\\baselineskip}\\mbox{}\n\\end{document}"))
        try:
            xelatex(cwd, ["-jobname=_fillprobe", probe.name])
            if render(cwd / "_fillprobe.pdf")[0] == 1:
                errs.append("page not full: room for 2+ more lines; add real content (a bullet, an entry, skills)")
        finally:
            clean(cwd, "_fillprobe")
            for p in (probe, cwd / "_fillprobe.pdf"):
                p.unlink(missing_ok=True)
    errs += dangling(lines)
    return errs


def check_letter(txt, company):
    cwd, src = txt.parent, txt.read_text()
    errs = typography(src, "letter") + slop(src, "letter")
    cv = txt.parent / "resume.tex"
    if cv.exists():
        norm = lambda t: re.findall(r"[a-z0-9]+", re.sub(r"\\[a-zA-Z]+|[{}]", " ", t.lower()))
        cvw, lw = norm(cv.read_text()), norm(src)
        grams = lambda w, n: {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
        shared = sorted(grams(lw, 5) & grams(cvw, 5))
        if shared:
            errs.append(f"letter restates the CV ({len(shared)} shared 5-word phrases, e.g. '{shared[0]}'); say something the CV can't")
        nums = {n for n in re.findall(r"\d[\d.,×x%+]*", src)} & {n for n in re.findall(r"\d[\d.,×x%+]*", cv.read_text())}
        if len(nums) > 1:
            errs.append(f"letter repeats {len(nums)} CV numbers ({', '.join(sorted(nums))}); keep at most one")
    subprocess.run(["pandoc", "-f", "markdown-smart", "-t", "latex", txt.name, "-o", "body.tex"], cwd=cwd, check=True)
    job = f"{PREFIX}_Cover_Letter_{company}"
    output = cwd / f"{job}.pdf"
    output.unlink(missing_ok=True)
    xelatex(cwd, [f"-jobname={job}", str(HUB / "resumes" / "cover-letter.tex")])
    clean(cwd, job)
    pages, _ = render(output)
    if pages != 1:
        errs.append(f"{pages} pages; must be exactly 1")
    return errs


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        errs = check_letter(Path(a[1]).resolve(), a[2]) if a[0] == "--letter" else check_cv(Path(a[0]).resolve(), a[1] if len(a) > 1 else None)
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        errs = [str(exc)]
    print("\n".join(f"FAIL {e}" for e in errs) or "OK")
    sys.exit(1 if errs else 0)
