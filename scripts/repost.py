#!/usr/bin/env python3
"""Pick old posts that are ready to go out again.

  repost.py LOG.csv --from 2027-01-10 --days 7 [--platform tiktok] [--rest 60]

LOG.csv has one row for every time something was posted or scheduled:
  title,date,platform,person,views,again
  person = who's in it (optional; put a comma or "and" between two people). again = no, if it should never go out again (optional).
Order: posts that were never reposted go first, then the ones that waited longest.
Plain Python 3.9+, nothing to install.
"""
import argparse
import csv
import datetime
import io
import re
import sys
from pathlib import Path

DAY = datetime.timedelta(days=1)


def read_text(path):
    """a file saved by Excel, Google Sheets or anything else, or a plain message"""
    try:
        raw = Path(path).expanduser().read_bytes()
    except OSError:
        sys.exit(f"STOPPED: I can't open {path}. Check the name and the folder.")
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")


def table(path):
    """rows of a CSV with commas, semicolons or tabs, blank rows kept"""
    text = read_text(path)
    first = text.lstrip().split("\n")[0]
    csv.field_size_limit(10 ** 9)
    got = list(csv.reader(io.StringIO(text, newline=""), delimiter=max(",;\t", key=first.count)))
    if got and not any(x.strip() for x in got[0]):
        sys.exit(f"STOPPED: the first line of {path} is empty. The column names go there.")
    return got


def a_day(text):
    """2027-01-10, with or without a time after it"""
    return datetime.date.fromisoformat(text.strip()[:10])


def people(text):
    return {x.strip().lower() for x in re.split(r",|;|&|\+|/|\band\b", text) if x.strip()}


def count(text):
    """41,000 or 1.2K or 3M"""
    m = re.match(r"\s*([\d.,]+)\s*([km]?)", re.sub(r"(?<=\d)\s(?=\d)", "", text.lower()))
    if not m or not re.search(r"\d", m[1]):
        return 0
    if not m[2]:
        return int(re.sub(r"\D", "", m[1]))
    n = m[1].replace(",", "") if "." in m[1] else m[1].replace(",", ".")
    return int(float(n.strip(".")) * (1000 if m[2] == "k" else 1_000_000)) if n.count(".") < 2 else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("log")
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--only", default="", help="days of the week to fill, like mon,wed,fri")
    p.add_argument("--platform", default="")
    p.add_argument("--rest", type=int, default=60, help="days a post rests before it goes out again")
    a = p.parse_args()
    try:
        start = a_day(a.start)
    except ValueError:
        sys.exit("STOPPED: --from needs a date like 2027-01-10.")
    if not (1 <= a.days <= 366 and 2000 <= start.year <= 2100):
        sys.exit("STOPPED: pick 1 to 366 days, starting on a real date.")
    only = {x.strip().lower()[:3] for x in a.only.split(",") if x.strip()}
    if only - {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}:
        sys.exit("STOPPED: --only needs days like mon,wed,fri.")
    posts, busy, seen = {}, {}, 0
    rows = table(a.log)
    if len(rows) < 2:
        sys.exit("STOPPED: the log is empty.")
    head = [h.strip().lower() for h in rows[0]]
    if not {"title", "date"} <= set(head):
        sys.exit(f"STOPPED: the log needs a title column and a date column. I see: {', '.join(head)}")
    for n, cells in enumerate(rows[1:], 2):
        if not any(c.strip() for c in cells):
            continue
        r = dict(zip(head, (c.strip() for c in cells)))
        try:
            day = a_day(r.get("date", ""))
        except ValueError:
            sys.exit(f"STOPPED: row {n} needs a date like 2027-01-10.")
        if not r.get("title"):
            sys.exit(f"STOPPED: row {n} has no title.")
        if a.platform and r.get("platform", "").lower() != a.platform.lower():
            continue
        seen += 1
        x = posts.setdefault(r["title"].lower(), {"title": r["title"], "dates": [], "person": "", "views": 0, "never": False})
        x["dates"].append(day)
        x["person"] = r.get("person") or x["person"]
        x["views"] = max(x["views"], count(r.get("views", "")))
        x["never"] = x["never"] or r.get("again", "").lower() in ("no", "never", "n")
        busy.setdefault(day, set()).update(people(r.get("person", "")))
    if not seen:
        sys.exit("STOPPED: no posts for that platform in the log." if a.platform else "STOPPED: the log is empty.")
    empty = skipped = 0
    for i in range(a.days):
        day = start + i * DAY
        if only and f"{day:%a}".lower() not in only:
            skipped += 1
            continue
        near = set().union(*(busy.get(day + k * DAY, set()) for k in (-1, 0, 1)))
        rested = [x for x in posts.values() if not x["never"] and (day - max(x["dates"])).days >= a.rest]
        ready = [x for x in rested if not people(x["person"]) & near]
        ready.sort(key=lambda x: (len(x["dates"]) > 1, max(x["dates"]) if len(x["dates"]) > 1 else datetime.date.min,
                                  -x["views"], x["title"]))
        label = f"{day:%a} {day.isoformat()}"
        if not ready:
            empty += 1
            why = ("the only posts that are ready have someone who's already on that day or the day next to it" if rested
                   else "nothing is rested enough")
            print(f"{label}  EMPTY: {why}. Post something new or skip it.")
            continue
        x = ready[0]
        times = len(x["dates"])
        print(f"{label}  {x['title']}" + (f"  (with {x['person']})" if x["person"] else ""))
        print(f"                last out {max(x['dates'])}, posted {times} time{'s' if times > 1 else ''}"
              + (f", best {x['views']:,} views" if x["views"] else ""))
        x["dates"].append(day)
        busy.setdefault(day, set()).update(people(x["person"]))
    left = sum(not x["never"] and (start + a.days * DAY - max(x["dates"])).days >= a.rest for x in posts.values())
    print(f"\n{a.days - empty - skipped} picked, {empty} empty. {left} more are rested and ready after this.")
    print("Nothing is posted yet. Watch each one, then add it to the log once it's scheduled.")


if __name__ == "__main__":
    main()
