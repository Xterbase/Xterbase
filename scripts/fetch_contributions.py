#!/usr/bin/env python3
"""Fetch Xterbase's public GitHub contribution calendar and write data/contributions.json.

Standard library only. Parses https://github.com/users/Xterbase/contributions
(day cells + tooltip counts) into the schema render_readme_cards.py expects.
"""
import datetime
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser

USERNAME = os.environ.get("PROFILE_USERNAME", "Xterbase")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data", "contributions.json")


class CalendarParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}      # id -> {date, level}
        self.tips = {}       # id -> text
        self._tip_for = None
        self._tip_text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "ContributionCalendar-day" in (a.get("class") or "") and a.get("data-date"):
            self.cells[a.get("id")] = {"date": a["data-date"], "level": int(a.get("data-level") or 0)}
        elif tag == "tool-tip" and a.get("for"):
            self._tip_for = a["for"]
            self._tip_text = []

    def handle_data(self, data):
        if self._tip_for:
            self._tip_text.append(data)

    def handle_endtag(self, tag):
        if tag == "tool-tip" and self._tip_for:
            self.tips[self._tip_for] = "".join(self._tip_text).strip()
            self._tip_for = None


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (profile-cards)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def main():
    html = fetch(f"https://github.com/users/{USERNAME}/contributions")
    p = CalendarParser()
    p.feed(html)
    days = []
    for cid, cell in p.cells.items():
        tip = p.tips.get(cid, "")
        m = re.match(r"([\d,]+)\s+contributions?", tip)
        count = int(m.group(1).replace(",", "")) if m else 0
        if not tip:
            print(f"warning: no tooltip for {cell['date']}", file=sys.stderr)
        days.append({"date": cell["date"], "count": count, "level": cell["level"]})
    days.sort(key=lambda d: d["date"])
    if len(days) < 300:
        sys.exit(f"parsed only {len(days)} days; refusing to overwrite data")

    monthly = {}
    for d in days:
        ym = d["date"][:7]
        monthly[ym] = monthly.get(ym, 0) + d["count"]

    active = sum(1 for d in days if d["count"] > 0)
    best = max(days, key=lambda d: d["count"])

    longest = cur = 0
    for d in days:
        cur = cur + 1 if d["count"] > 0 else 0
        longest = max(longest, cur)

    # current streak: count back from the last day; a zero today doesn't break yesterday's streak
    current = 0
    idx = len(days) - 1
    if days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        current += 1
        idx -= 1

    data = {
        "username": USERNAME,
        "fetched_at": datetime.date.today().isoformat(),
        "total_contributions": sum(d["count"] for d in days),
        "active_days": active,
        "best_day": {"date": best["date"], "count": best["count"]},
        "current_streak": {"length": current},
        "longest_streak": {"length": longest},
        "monthly": [{"month": k, "total": monthly[k]} for k in sorted(monthly)],
        "days": days,
    }

    # keep fetched_at stable when nothing else changed, so daily runs don't commit date-only churn
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding="utf-8"))
            if {k: v for k, v in old.items() if k != "fetched_at"} == {k: v for k, v in data.items() if k != "fetched_at"}:
                data["fetched_at"] = old.get("fetched_at", data["fetched_at"])
        except Exception:
            pass

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"wrote data/contributions.json: {data['total_contributions']} contributions, "
          f"{len(days)} days, current streak {current}, longest {longest}")


if __name__ == "__main__":
    main()
