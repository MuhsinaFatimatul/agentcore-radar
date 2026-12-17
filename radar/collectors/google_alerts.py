from __future__ import annotations
import logging
import os
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
import feedparser
from ..models import Item, SourceType, unwrap_google_redirect
from .base import get_client, fetch_url

log = logging.getLogger(__name__)


def collect_google_alerts(config: dict, since: datetime | None = None, **_) -> list[Item]:
    feeds = list(config.get("feeds", []))
    env_feeds = os.environ.get("GOOGLE_ALERTS_FEEDS", "")
    if env_feeds:
        feeds.extend(f.strip() for f in env_feeds.split(",") if f.strip())

    if not feeds:
        log.info("[google_alerts] No feeds configured, skipping")
        return []

    items = []

    with get_client() as client:
        for url in feeds:
            try:
                resp = fetch_url(url, client=client)
                feed = feedparser.parse(resp.text)

                for entry in feed.entries[:30]:
                    link = entry.get("link", "")
                    link = unwrap_google_redirect(link)
                    if not link or not link.startswith("http"):
                        continue

                    pub = None
                    for field in ("published", "updated"):
                        val = entry.get(field)
                        if val:
                            try:
                                pub = parse_date(val)
                                if pub.tzinfo is None:
                                    pub = pub.replace(tzinfo=timezone.utc)
                                break
                            except (ValueError, TypeError):
                                continue

                    if since and pub and pub < since:
                        continue

                    items.append(Item(
                        url=link,
                        title=entry.get("title", "").replace("<b>", "").replace("</b>", ""),
                        source="google_alerts",
                        source_type=SourceType.COMMUNITY,
                        published_at=pub,
                        raw_excerpt=entry.get("summary", "").replace("<b>", "").replace("</b>", "")[:2000],
                    ))
            except Exception as e:
                log.warning("[google_alerts] Failed to fetch %s: %s", url, e)

    log.info("[google_alerts] Collected %d items from %d feeds", len(items), len(feeds))
    return items
