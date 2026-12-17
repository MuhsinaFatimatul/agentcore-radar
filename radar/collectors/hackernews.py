from __future__ import annotations
import logging
from datetime import datetime, timezone
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)

HN_API = "https://hn.algolia.com/api/v1"


def collect_hackernews(config: dict, since: datetime | None = None, **_) -> list[Item]:
    queries = config.get("queries", [])
    max_items = config.get("max_items", 30)
    items = []
    seen_ids: set[str] = set()

    with get_client() as client:
        for query in queries:
            try:
                params = {"query": query, "tags": "(story,show_hn,ask_hn)", "hitsPerPage": min(max_items, 50)}
                if since:
                    params["numericFilters"] = f"created_at_i>{int(since.timestamp())}"
                resp = client.get(f"{HN_API}/search", params=params)
                resp.raise_for_status()
                data = resp.json()

                for hit in data.get("hits", []):
                    obj_id = hit.get("objectID", "")
                    if obj_id in seen_ids:
                        continue
                    seen_ids.add(obj_id)

                    url = hit.get("url") or f"https://news.ycombinator.com/item?id={obj_id}"
                    pub = datetime.fromtimestamp(hit["created_at_i"], tz=timezone.utc) if hit.get("created_at_i") else None
                    points = hit.get("points", 0)
                    comments = hit.get("num_comments", 0)

                    items.append(Item(
                        url=url,
                        title=hit.get("title", ""),
                        source="hackernews",
                        source_type=SourceType.COMMUNITY,
                        published_at=pub,
                        author=hit.get("author"),
                        raw_excerpt=f"{points} points, {comments} comments. {hit.get('story_text', '')[:1500]}",
                    ))
            except Exception as e:
                log.warning("[hackernews] Search failed for '%s': %s", query, e)

    items.sort(key=lambda i: i.raw_excerpt.split(" points")[0] if " points" in i.raw_excerpt else "0", reverse=True)
    log.info("[hackernews] Collected %d items", len(items))
    return items[:max_items]
