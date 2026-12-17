from __future__ import annotations
import logging
from datetime import datetime, timezone
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)

SO_API = "https://api.stackexchange.com/2.3"


def collect_stackoverflow(config: dict, since: datetime | None = None, **_) -> list[Item]:
    items = []
    max_items = config.get("max_items", 15)
    seen_ids: set[int] = set()

    with get_client() as client:
        for query in config.get("queries", []):
            try:
                params = {
                    "order": "desc",
                    "sort": "activity",
                    "intitle": query,
                    "site": "stackoverflow",
                    "pagesize": min(max_items, 30),
                    "filter": "!nNPvSNdWme",
                }
                if since:
                    params["fromdate"] = str(int(since.timestamp()))
                resp = client.get(f"{SO_API}/search", params=params)
                resp.raise_for_status()
                data = resp.json()

                for q in data.get("items", []):
                    qid = q.get("question_id", 0)
                    if qid in seen_ids:
                        continue
                    seen_ids.add(qid)
                    created = datetime.fromtimestamp(q.get("creation_date", 0), tz=timezone.utc)
                    items.append(Item(
                        url=q.get("link", ""),
                        title=q.get("title", ""),
                        source="stackoverflow",
                        source_type=SourceType.COMMUNITY,
                        published_at=created,
                        author=q.get("owner", {}).get("display_name"),
                        raw_excerpt=f"Score: {q.get('score', 0)}, Answers: {q.get('answer_count', 0)}, Views: {q.get('view_count', 0)}",
                        tags=q.get("tags", []),
                    ))
            except Exception as e:
                log.warning("[stackoverflow] Search failed for '%s': %s", query, e)

        for tag in config.get("tags", []):
            try:
                params = {
                    "order": "desc",
                    "sort": "activity",
                    "tagged": tag,
                    "site": "stackoverflow",
                    "pagesize": min(max_items, 30),
                    "filter": "!nNPvSNdWme",
                }
                if since:
                    params["fromdate"] = str(int(since.timestamp()))
                resp = client.get(f"{SO_API}/questions", params=params)
                resp.raise_for_status()
                for q in resp.json().get("items", []):
                    qid = q.get("question_id", 0)
                    if qid in seen_ids:
                        continue
                    seen_ids.add(qid)
                    created = datetime.fromtimestamp(q.get("creation_date", 0), tz=timezone.utc)
                    items.append(Item(
                        url=q.get("link", ""),
                        title=q.get("title", ""),
                        source="stackoverflow",
                        source_type=SourceType.COMMUNITY,
                        published_at=created,
                        author=q.get("owner", {}).get("display_name"),
                        raw_excerpt=f"Score: {q.get('score', 0)}, Answers: {q.get('answer_count', 0)}",
                        tags=q.get("tags", []),
                    ))
            except Exception as e:
                log.warning("[stackoverflow] Tag fetch failed for '%s': %s", tag, e)

    log.info("[stackoverflow] Collected %d items", len(items))
    return items[:max_items]
