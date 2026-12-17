from __future__ import annotations
import logging
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
import feedparser
from ..models import Item, SourceType
from .base import fetch_url, get_client

log = logging.getLogger(__name__)


def collect_rss(config: dict, since: datetime | None = None, keywords: list[str] | None = None) -> list[Item]:
    urls = config.get("urls", [])
    if "url" in config and not urls:
        urls = [config["url"]]
    items = []
    max_items = config.get("max_items", 50)
    source_type = SourceType(config.get("source_type", "official"))
    category_override = config.get("category_override")
    needs_filter = config.get("keywords_filter", False)

    with get_client() as client:
        for url in urls:
            try:
                resp = fetch_url(url, client=client)
                feed = feedparser.parse(resp.text)
                for entry in feed.entries[:max_items]:
                    pub = _parse_pub_date(entry)
                    if since and pub and pub < since:
                        continue
                    title = entry.get("title", "").strip()
                    link = entry.get("link", "").strip()
                    if not link:
                        continue
                    excerpt = entry.get("summary", entry.get("description", ""))[:2000]
                    if needs_filter and keywords and not _matches_keywords(title + " " + excerpt, keywords):
                        continue
                    item = Item(
                        url=link,
                        title=title,
                        source=feed.feed.get("title", url),
                        source_type=SourceType.ALTERNATIVE if category_override == "alternatives" else source_type,
                        published_at=pub,
                        author=entry.get("author"),
                        raw_excerpt=excerpt,
                    )
                    items.append(item)
            except Exception as e:
                log.warning("[rss] Failed to fetch %s: %s", url, e)
    log.info("[rss] Collected %d items from %d feeds", len(items), len(urls))
    return items


def _parse_pub_date(entry) -> datetime | None:
    for field in ("published", "updated", "created"):
        val = entry.get(field)
        if val:
            try:
                dt = parse_date(val)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except (ValueError, TypeError):
                continue
    return None


def _matches_keywords(text: str, keywords: list[str]) -> bool:
    text_lower = text.lower()
    return any(kw.lower() in text_lower for kw in keywords)
