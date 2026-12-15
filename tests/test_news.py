import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fetch_news  # noqa: E402

RSS = """<rss><channel>
<item><title>Retail inflation eases to 4.2% in November - Example Times</title><link>https://news.example/a</link>
<pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate><source url="https://example">Example Times</source></item>
<item><title>Cricket team wins series - Example Times</title><link>https://news.example/b</link>
<pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate><source url="https://example">Example Times</source></item>
<item><title>Retail inflation eases to 4.2% in November</title><link>https://news.example/c</link>
<pubDate>Sun, 13 Dec 2026 10:00:00 GMT</pubDate><source url="https://other">Other Daily</source></item>
</channel></rss>"""


def test_parse_keeps_inflation_headlines_only():
    items = fetch_news.parse(RSS)
    assert [i["title"] for i in items][0] == "Retail inflation eases to 4.2% in November"
    assert all("Cricket" not in i["title"] for i in items)
    assert items[0]["source"] == "Example Times"


def test_merge_removes_duplicates_and_old_items():
    now = datetime(2026, 12, 15, tzinfo=timezone.utc)
    old = [{"title": "Old story on prices", "source": "X", "link": "https://x",
            "published": "2026-10-01T00:00:00+00:00"}]
    out = fetch_news.merge(fetch_news.parse(RSS), old, now)
    assert len(out) == 1
