from __future__ import annotations
import logging
import os
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
import feedparser
from ..models import Item, SourceType
from .base import get_client, fetch_url

log = logging.getLogger(__name__)


def collect_youtube_api(config: dict, since: datetime | None = None, keywords: list[str] | None = None, **_) -> list[Item]:
    api_key = os.environ.get("YOUTUBE_API_KEY", "")
    if not api_key:
        log.warning("[youtube_api] No YOUTUBE_API_KEY set, skipping")
        return []

    items = []
    max_per = config.get("max_results_per_query", 10)

    with get_client() as client:
        for query in config.get("queries", []):
            try:
                params = {
                    "part": "snippet",
                    "q": query,
                    "type": "video",
                    "order": "date",
                    "maxResults": max_per,
                    "key": api_key,
                }
                if since:
                    params["publishedAfter"] = since.strftime("%Y-%m-%dT%H:%M:%SZ")
                resp = client.get("https://www.googleapis.com/youtube/v3/search", params=params)
                resp.raise_for_status()
                data = resp.json()

                for entry in data.get("items", []):
                    snippet = entry.get("snippet", {})
                    video_id = entry.get("id", {}).get("videoId", "")
                    if not video_id:
                        continue
                    pub = parse_date(snippet["publishedAt"]) if snippet.get("publishedAt") else None
                    items.append(Item(
                        url=f"https://www.youtube.com/watch?v={video_id}",
                        title=snippet.get("title", ""),
                        source=f"youtube:{snippet.get('channelTitle', 'unknown')}",
                        source_type=SourceType.VIDEO,
                        published_at=pub,
                        author=snippet.get("channelTitle"),
                        raw_excerpt=snippet.get("description", "")[:2000],
                    ))
            except Exception as e:
                log.warning("[youtube_api] Search failed for '%s': %s", query, e)

    log.info("[youtube_api] Collected %d items", len(items))
    return items


def collect_youtube_rss(config: dict, since: datetime | None = None, keywords: list[str] | None = None, **_) -> list[Item]:
    items = []
    channels = config.get("channels", [])

    with get_client() as client:
        for ch in channels:
            ch_id = ch.get("id")
            handle = ch.get("handle")
            ch_name = ch.get("name", "unknown")

            if not ch_id and handle:
                ch_id = _resolve_channel_id(handle, client)
            if not ch_id:
                log.warning("[youtube_rss] No channel_id for %s, skipping", ch_name)
                continue

            try:
                url = f"https://www.youtube.com/feeds/videos.xml?channel_id={ch_id}"
                resp = fetch_url(url, client=client)
                feed = feedparser.parse(resp.text)
                max_items = config.get("max_items_per_channel", 15)

                for entry in feed.entries[:max_items]:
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

                    title = entry.get("title", "")
                    link = entry.get("link", "")
                    if not link:
                        continue

                    if keywords and config.get("keywords_filter"):
                        text = (title + " " + entry.get("summary", "")).lower()
                        if not any(kw.lower() in text for kw in keywords):
                            continue

                    items.append(Item(
                        url=link,
                        title=title,
                        source=f"youtube:{ch_name}",
                        source_type=SourceType.VIDEO,
                        published_at=pub,
                        author=ch_name,
                        raw_excerpt=entry.get("summary", "")[:2000],
                    ))
            except Exception as e:
                log.warning("[youtube_rss] Failed for channel %s: %s", ch_name, e)

    log.info("[youtube_rss] Collected %d items from %d channels", len(items), len(channels))
    return items


def _resolve_channel_id(handle: str, client) -> str | None:
    try:
        resp = client.get(f"https://www.youtube.com/{handle}")
        text = resp.text
        marker = '"externalId":"'
        idx = text.find(marker)
        if idx != -1:
            start = idx + len(marker)
            end = text.find('"', start)
            ch_id = text[start:end]
            if ch_id.startswith("UC"):
                return ch_id
    except Exception as e:
        log.warning("[youtube_rss] Failed to resolve handle %s: %s", handle, e)
    return None
