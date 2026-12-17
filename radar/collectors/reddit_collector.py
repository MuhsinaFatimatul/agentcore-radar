from __future__ import annotations
import logging
import os
from datetime import datetime, timezone
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)


def collect_reddit(config: dict, since: datetime | None = None, **_) -> list[Item]:
    client_id = os.environ.get("REDDIT_CLIENT_ID", "")
    client_secret = os.environ.get("REDDIT_CLIENT_SECRET", "")
    items = []

    if client_id and client_secret:
        items = _collect_oauth(config, since, client_id, client_secret)
    else:
        items = _collect_public(config, since)

    log.info("[reddit] Collected %d items", len(items))
    return items


def _collect_oauth(config: dict, since: datetime | None, client_id: str, client_secret: str) -> list[Item]:
    items = []
    try:
        with get_client() as client:
            auth_resp = client.post(
                "https://www.reddit.com/api/v1/access_token",
                auth=(client_id, client_secret),
                data={"grant_type": "client_credentials"},
                headers={"User-Agent": "AgentCoreRadar/1.0"},
            )
            auth_resp.raise_for_status()
            token = auth_resp.json().get("access_token", "")
            if not token:
                log.warning("[reddit] OAuth failed: no token")
                return []

            headers = {"Authorization": f"Bearer {token}", "User-Agent": "AgentCoreRadar/1.0"}
            query = config.get("query", "agentcore")
            max_items = config.get("max_items", 20)

            for sub in config.get("subreddits", []):
                try:
                    resp = client.get(
                        f"https://oauth.reddit.com/r/{sub}/search",
                        params={"q": query, "sort": "new", "restrict_sr": "1", "limit": max_items, "t": "month"},
                        headers=headers,
                    )
                    resp.raise_for_status()
                    for post in resp.json().get("data", {}).get("children", []):
                        d = post.get("data", {})
                        created = datetime.fromtimestamp(d.get("created_utc", 0), tz=timezone.utc)
                        if since and created < since:
                            continue
                        items.append(Item(
                            url=f"https://www.reddit.com{d.get('permalink', '')}",
                            title=d.get("title", ""),
                            source=f"reddit:r/{sub}",
                            source_type=SourceType.COMMUNITY,
                            published_at=created,
                            author=d.get("author"),
                            raw_excerpt=d.get("selftext", "")[:2000],
                            tags=[sub],
                        ))
                except Exception as e:
                    log.warning("[reddit] OAuth search failed for r/%s: %s", sub, e)
    except Exception as e:
        log.warning("[reddit] OAuth auth failed: %s", e)
    return items


def _collect_public(config: dict, since: datetime | None) -> list[Item]:
    log.info("[reddit] No OAuth creds, trying public RSS feeds (may be rate-limited)")
    items = []

    with get_client() as client:
        for sub in config.get("subreddits", []):
            try:
                query = config.get("query", "agentcore")
                url = f"https://www.reddit.com/r/{sub}/search.json"
                resp = client.get(
                    url,
                    params={"q": query, "sort": "new", "restrict_sr": "1", "limit": 10, "t": "month"},
                    headers={"User-Agent": "AgentCoreRadar/1.0 (educational; github.com/agentcore-radar)"},
                )
                if resp.status_code == 429:
                    log.warning("[reddit] Rate limited on r/%s, skipping", sub)
                    continue
                resp.raise_for_status()
                for post in resp.json().get("data", {}).get("children", []):
                    d = post.get("data", {})
                    created = datetime.fromtimestamp(d.get("created_utc", 0), tz=timezone.utc)
                    if since and created < since:
                        continue
                    items.append(Item(
                        url=f"https://www.reddit.com{d.get('permalink', '')}",
                        title=d.get("title", ""),
                        source=f"reddit:r/{sub}",
                        source_type=SourceType.COMMUNITY,
                        published_at=created,
                        author=d.get("author"),
                        raw_excerpt=d.get("selftext", "")[:2000],
                        tags=[sub],
                    ))
            except Exception as e:
                log.warning("[reddit] Public fetch failed for r/%s: %s", sub, e)
    return items
