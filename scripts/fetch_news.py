"""Fetch recent Indian inflation headlines (title, source, date, link only) into data/news/news.json.

Runs every 2 days on GitHub Actions (.github/workflows/news.yml). Standard library only.
Only headlines and links are stored; article text is never copied.
"""
from __future__ import annotations

import email.utils
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "news" / "news.json"
QUERIES = ["India inflation", "India CPI retail inflation", "RBI inflation", "India food prices inflation"]
KEEP = re.compile(r"inflation|\bcpi\b|prices?\b|\brbi\b|repo rate|monetary policy", re.I)
MAX_AGE_DAYS, MAX_ITEMS = 21, 40


def feed_url(q: str) -> str:
    return "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": f"{q} when:14d", "hl": "en-IN", "gl": "IN", "ceid": "IN:en"})


def parse(xml_text: str) -> list[dict]:
    items = []
    for it in ET.fromstring(xml_text).iter("item"):
        title = (it.findtext("title") or "").strip()
        source = (it.findtext("source") or "").strip()
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3].strip()
        try:
            when = email.utils.parsedate_to_datetime(it.findtext("pubDate") or "")
        except (TypeError, ValueError):
            continue
        link = (it.findtext("link") or "").strip()
        if title and link.startswith("https://") and KEEP.search(title):
            items.append({"title": title, "source": source or "News", "link": link,
                          "published": when.astimezone(timezone.utc).isoformat()})
    return items


def merge(new: list[dict], old: list[dict], now: datetime) -> list[dict]:
    seen, out = set(), []
    for it in sorted(new + old, key=lambda x: x["published"], reverse=True):
        key = re.sub(r"\W+", " ", it["title"].lower()).strip()
        if key in seen or datetime.fromisoformat(it["published"]) < now - timedelta(days=MAX_AGE_DAYS):
            continue
        seen.add(key)
        out.append(it)
    return out[:MAX_ITEMS]


def main() -> int:
    now = datetime.now(timezone.utc)
    old = json.loads(OUT.read_text())["items"] if OUT.exists() else []
    new = []
    for q in QUERIES:
        try:
            req = urllib.request.Request(feed_url(q), headers={"User-Agent": "inflation-line-newsroom/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                new += parse(r.read().decode("utf-8"))
        except Exception as e:  # one failed feed should not stop the others
            print(f"skip {q!r}: {e}", file=sys.stderr)
    if not new:
        print("No headlines fetched; keeping the old file.", file=sys.stderr)
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"updated": now.isoformat(), "items": merge(new, old, now)}, indent=1))
    print(f"Saved {len(merge(new, old, now))} headlines.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
