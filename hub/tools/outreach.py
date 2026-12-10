"""Outreach queue, read and written by the send workflow (recruiter-outreach skill).
  python3 tools/outreach.py approved                 green-lit, unsent messages (exact text you approved), within today's LinkedIn budget
  python3 tools/outreach.py sent "<company|name>" [channel] [--on YYYY-MM-DD]   mark one sent (today, or the day a scheduled email goes), drop its approval
  python3 tools/outreach.py followed "<company|name>" [channel]  mark the one last try sent today
  python3 tools/outreach.py due                      sent 3+ business days ago with no reply (last-try candidates)
  python3 tools/outreach.py ab [since]               recruiter vs peer test: sent, accepted, replied by kind
  python3 tools/outreach.py arm "<company|name>"...  draw each person's wording at random before drafting (kept once drawn)
  python3 tools/outreach.py arms                     accept and reply rate per wording, invites 7+ days old
  python3 tools/outreach.py referrals                referral asks sent and waiting, by company, with the roles they cover
LinkedIn throttle: every LinkedIn page load goes through the gate first, whichever session makes it.
  python3 tools/outreach.py li view|invite|message|withdraw "<company|name>" [--wait] [--priority]   OK and logged, or WAIT <s> / STOP <why> (exit 1)
  python3 tools/outreach.py li status                today's use and what is left
  python3 tools/outreach.py li stop "<why>"          block all LinkedIn work until you run: li resume"""
import json, random, sys, time
from collections import Counter
from datetime import date, timedelta
from hubserver import APPROVALS, CONTACTED, HUB, load_approvals, outreach_rows, save_json, update_person

LI_LOG, LI_STOP = HUB / "linkedin-log.jsonl", HUB / "linkedin-stop.txt"
# Rolling caps per 24 h and 7 days, and the pause (seconds, random in range) after each action.
LI = {"invite": {"day": 20, "week": 80, "gap": (60, 120)},
      "message": {"day": 10, "week": 40, "gap": (60, 120)},
      "view": {"day": 60, "week": 300, "gap": (20, 45)},
      "withdraw": {"day": 40, "week": 200, "gap": (20, 45)}}
LI_LOADS_DAY, LI_PER_COMPANY_WEEK, DAY = 60, 2, 86400
ARMS, ARMS_FILE = {"flag": 40, "how": 20, "noask": 20, "short": 20}, HUB / "outreach-arms.json"  # wording test, share in %; edit to your own variants


def li_log():
    try:
        return [json.loads(line) for line in open(LI_LOG)]
    except OSError:
        return []


def accepted(r):  # a LinkedIn last try only goes to people who accepted
    return "accepted" in r["reply"].lower() or r["status"] == "replied" or (r["status"] == "followed-up" and "message" in r["channel"].lower())


def li_used(log, now, kind, span, company=None):
    return sum(e["kind"] == kind and now - e["t"] < span and (not company or e["key"].split("|")[0] == company) for e in log)


def li_check(kind, key, now, priority=False):
    """Why this LinkedIn action can't happen now, as (code, detail), or None when it can.
    priority: roles you picked yourself go out the same day, so the count caps are skipped; stop file, hours and gaps still apply."""
    log, company = li_log(), key.split("|")[0]
    if LI_STOP.exists():
        return "STOP", "stopped: " + LI_STOP.read_text().strip() + " (clear it with: li resume)"
    if kind not in LI:
        return "STOP", f"'{kind}' is not allowed on LinkedIn; find people by web search"
    if not 8 <= time.localtime(now).tm_hour < 22:
        return "STOP", "outside 08:00-22:00 local time"
    if priority:
        pass
    elif sum(now - e["t"] < DAY and e["kind"] != "withdraw" for e in log) >= LI_LOADS_DAY:  # withdrawals are clicks on one page
        return "STOP", f"{LI_LOADS_DAY} LinkedIn page loads in the last 24 h"
    elif li_used(log, now, kind, DAY) >= LI[kind]["day"]:
        return "STOP", f"{LI[kind]['day']} {kind}s in the last 24 h"
    elif li_used(log, now, kind, 7 * DAY) >= LI[kind]["week"]:
        return "STOP", f"{LI[kind]['week']} {kind}s in the last 7 days"
    elif kind == "invite" and li_used(log, now, kind, 7 * DAY, company) >= LI_PER_COMPANY_WEEK:
        return "STOP", f"{LI_PER_COMPANY_WEEK} invites to {company} in the last 7 days"
    if log and log[-1]["t"] + log[-1]["gap"] > now:
        return "WAIT", round(log[-1]["t"] + log[-1]["gap"] - now)


cmd = sys.argv[1] if len(sys.argv) > 1 else "approved"
if cmd == "li":
    kind, key, now = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else ""), time.time()
    if kind == "stop":
        LI_STOP.write_text(f"{time.strftime('%Y-%m-%d %H:%M')} {key}\n")
    elif kind == "resume":
        LI_STOP.unlink(missing_ok=True)
    elif kind == "status":
        log = li_log()
        for k, c in LI.items():
            print(f"{k}: {li_used(log, now, k, DAY)}/{c['day']} in 24 h, {li_used(log, now, k, 7 * DAY)}/{c['week']} in 7 days")
        print(f"page loads: {sum(now - e['t'] < DAY and e['kind'] != 'withdraw' for e in log)}/{LI_LOADS_DAY} in 24 h")
        print("state:", li_check("view", "", now) or "open")
    else:
        pri = "--priority" in sys.argv
        why = li_check(kind, key, now, pri)
        if why and why[0] == "WAIT" and "--wait" in sys.argv:
            time.sleep(why[1] + 1)
            now = time.time()
            why = li_check(kind, key, now, pri)
        if why:
            sys.exit(f"{why[0]} {why[1]}")
        with open(LI_LOG, "a") as fh:
            fh.write(json.dumps({"t": now, "at": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, "key": key, "gap": random.uniform(*LI[kind]["gap"])}) + "\n")
        print("OK", kind, key)
    sys.exit()

rows = outreach_rows()
if cmd == "approved":
    log, now, later = li_log(), time.time(), 0
    room = LI["invite"]["day"] - li_used(log, now, "invite", DAY)
    per = Counter(e["key"].split("|")[0] for e in log if e["kind"] == "invite" and now - e["t"] < 7 * DAY)
    first = {k for k, v in load_approvals().items() if v.get("first")}  # your "queue first" picks, then the test pairs
    for r in sorted(rows, key=lambda r: (r["key"] not in first, not r.get("batch"))):
        if r["approved"] and r["status"] not in CONTACTED and not r["status"].startswith("hold"):
            if r["dupe"]:
                print(f"## SKIP {r['key']}: {r['dupe'] if r['dupe'].startswith('stale') else 'already contacted as ' + r['dupe']}\n")
                continue
            if r["channel"].lower() != "email":  # spread LinkedIn sends: daily cap, and a few per company a week
                if room <= 0 or per[r["slug"]] >= LI_PER_COMPANY_WEEK:
                    later += 1
                    continue
                room, per[r["slug"]] = room - 1, per[r["slug"]] + 1
            print(f"## {r['key']}\nvia: {r['channel'] or 'LinkedIn'} | {r['email'] or r['link']}\n{r['draft']}\n")
    if later:
        print(f"## {later} more green-lit LinkedIn notes wait for another day ({LI['invite']['day']} invites a day, {LI_PER_COMPANY_WEEK} per company a week)")
elif cmd in ("sent", "followed"):
    key = sys.argv[2]
    row = next(r for r in rows if r["key"] == key)
    channel = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else row["channel"]
    if row["status"] in CONTACTED and cmd == "sent":
        sys.exit(f"already {row['status']} on {row['sent']}: {key}")
    if "linkedin" in channel.lower() and "--no-gate" not in sys.argv and not any(
            e["key"] == key and e["kind"] != "view" and time.time() - e["t"] < DAY for e in li_log()):
        sys.exit(f"no LinkedIn gate entry for {key}: run `li invite` before sending (--no-gate if nothing was sent, e.g. already pending)")
    on = sys.argv[sys.argv.index("--on") + 1] if "--on" in sys.argv else time.strftime("%Y-%m-%d")
    update_person(key, dm_status="sent" if cmd == "sent" else "followed-up", dm_date=on, channel=channel)
    approvals = load_approvals()
    approvals.pop(key, None)
    save_json(APPROVALS, approvals)
    print(f"marked {'sent' if cmd == 'sent' else 'followed-up'}:", key)
elif cmd == "ab":  # recruiter vs peer test: LinkedIn invites sent on or after the given date (default: test start)
    since, tally = (sys.argv[2] if len(sys.argv) > 2 else "2000-01-01"), {}
    for r in rows:
        if r["status"] in CONTACTED and r["sent"] >= since and "linkedin" in r["channel"].lower():
            t = tally.setdefault(r["kind"], [0, 0, 0])
            t[0] += 1
            t[1] += accepted(r)
            t[2] += r["status"] == "replied"
    for k, (n, acc, rep) in sorted(tally.items()):
        print(f"{k}: sent {n}, accepted {acc} ({acc * 100 // n}%), replied {rep} ({rep * 100 // n}%)")
elif cmd in ("arm", "arms"):
    arms = json.loads(ARMS_FILE.read_text()) if ARMS_FILE.exists() else {}
    if cmd == "arm":
        for key in sys.argv[2:]:
            print(arms.setdefault(key, random.choices(list(ARMS), ARMS.values())[0]), key)
        save_json(ARMS_FILE, arms)
        sys.exit()
    invited = {e["key"]: e["t"] for e in li_log() if e["kind"] == "invite"}
    for arm in ARMS:
        sent = [r for r in rows if arms.get(r["key"]) == arm and r["key"] in invited and r["status"] in CONTACTED]
        old = [r for r in sent if time.time() - invited[r["key"]] >= 7 * DAY]
        acc, rep = sum(map(accepted, old)), sum(r["status"] == "replied" for r in old)
        print(f"{arm}: {len(old)} judged, accepted {acc} ({acc * 100 // max(len(old), 1)}%), replied {rep}; {len(sent) - len(old)} too recent")
elif cmd == "due":
    for r in rows:
        if r["status"] == "sent" and r["sent"]:
            d, n = date.fromisoformat(r["sent"]), 0
            while d < date.today():
                d += timedelta(days=1)
                n += d.weekday() < 5
            if n >= 3:  # 3 business days without a reply
                print(f"{r['key']}  sent {r['sent']} via {r['channel']}")
elif cmd == "referrals":
    for r in sorted(rows, key=lambda r: (r["company"], r["sent"] or "")):
        if r["status"] in ("sent", "followed-up") and "referral" in r["draft"].lower():
            print(f"{r['company']:<24} {r['name']:<28} sent {r['sent']}  {r['applications']}")
