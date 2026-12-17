from __future__ import annotations
import logging
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)

DEVTO_API = "https://dev.to/api"


def collect_devto(config: dict, since: datetime | None = None, **_) -> list[Item]:
    items = []
    seen_urls: set[str] = set()
    max_items = config.get("max_items", 20)

    with get_client() as client:
        for tag in config.get("tags", []):
            try:
                resp = client.get(f"{DEVTO_API}/articles", params={"tag": tag, "per_page": max_items, "top": 30})
                resp.raise_for_status()
                for article in resp.json():
                    url = article.get("url", "")
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    pub = parse_date(article["published_at"]) if article.get("published_at") else None
                    if since and pub and pub < since:
                        continue
                    items.append(Item(
                        url=url,
                        title=article.get("title", ""),
                        source="dev.to",
                        source_type=SourceType.COMMUNITY,
                        published_at=pub,
                        author=article.get("user", {}).get("username"),
                        raw_excerpt=article.get("description", "")[:2000],
                        tags=article.get("tag_list", []),
                    ))
            except Exception as e:
                log.warning("[devto] Tag fetch failed for '%s': %s", tag, e)

        for query in config.get("search_queries", []):
            try:
                resp = client.get(f"{DEVTO_API}/articles", params={"per_page": max_items, "top": 30})
                resp.raise_for_status()
                for article in resp.json():
                    url = article.get("url", "")
                    title = article.get("title", "")
                    desc = article.get("description", "")
                    text = f"{title} {desc}".lower()
                    if query.lower() not in text:
                        continue
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)
                    pub = parse_date(article["published_at"]) if article.get("published_at") else None
                    if since and pub and pub < since:
                        continue
                    items.append(Item(
                        url=url,
                        title=title,
                        source="dev.to",
                        source_type=SourceType.COMMUNITY,
                        published_at=pub,
                        author=article.get("user", {}).get("username"),
                        raw_excerpt=desc[:2000],
                        tags=article.get("tag_list", []),
                    ))
            except Exception as e:
                log.warning("[devto] Search failed for '%s': %s", query, e)

    log.info("[devto] Collected %d items", len(items))
    return items
