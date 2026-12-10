"""Job hunt stats from applications.csv. Run: python3 stats.py"""
import csv, statistics
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

rows = list(csv.DictReader(open(Path(__file__).with_name("applications.csv"))))
d = lambda s: date.fromisoformat(s) if s else None
pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "-"

sent = [r for r in rows if r["applied"]]
responded = [r for r in sent if r["first_response"]]
interviewed = [r for r in sent if r["status"] in ("interviewing", "offer")]
offers = [r for r in sent if r["status"] == "offer"]

print(f"Tracked {len(rows)} · applied {len(sent)} · response {pct(len(responded), len(sent))}"
      f" · interview {pct(len(interviewed), len(sent))} · offer {pct(len(offers), len(sent))}")
print("By status:", ", ".join(f"{k} {v}" for k, v in Counter(r["status"] for r in rows).most_common()))

days = [(d(r["first_response"]) - d(r["applied"])).days for r in responded]
if days:
    print(f"Days to first response: median {statistics.median(days)}")

print("By source (applied / responded):")
for src, n in Counter(r["source"] or "?" for r in sent).most_common():
    got = sum(1 for r in responded if (r["source"] or "?") == src)
    print(f"  {src}: {n} / {got} ({pct(got, n)})")

leads_file = Path(__file__).with_name("leads.csv")
if leads_file.exists():
    leads = list(csv.DictReader(open(leads_file)))
    applied_links = {r[k] for r in sent for k in ("link", "apply_link") if r[k]}
    got = sum(1 for l in leads if l["url"] in applied_links or l["status"] == "applied")
    print(f"Leads {len(leads)} · " + ", ".join(f"{k} {v}" for k, v in Counter(l["status"] for l in leads).most_common())
          + f" · leads applied {got} ({pct(got, len(leads))})")

today = date.today()
weeks = Counter((today - d(r["applied"])).days // 7 for r in sent)
print("Applied per week (this week first):", " ".join(str(weeks.get(w, 0)) for w in range(8)))

due = [r for r in rows if r["next_date"] and d(r["next_date"]) <= today and r["status"] not in ("rejected", "withdrawn", "offer")]
stale = [r for r in sent if r["status"] == "applied" and not r["first_response"] and today - d(r["applied"]) > timedelta(days=21)]
for label, group in (("Due", due), ("No reply in 21+ days", stale)):
    if group:
        print(f"{label}:")
        for r in group:
            print(f"  {r['id']} {r['company']} — {r['role']}: {r['next_step'] or r['status']} ({r['next_date'] or r['applied']})")
