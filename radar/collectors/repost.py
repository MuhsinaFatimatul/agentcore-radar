from __future__ import annotations
import logging
import re
from datetime import datetime, timezone
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)


def collect_repost(config: dict, since: datetime | None = None, **_) -> list[Item]:
    url = config.get("url", "")
    if not url:
        return []

    items = []
    max_items = config.get("max_items", 20)

    try:
        with get_client() as client:
            resp = client.get(url)
            if resp.status_code != 200:
                log.warning("[repost] Got status %d for %s", resp.status_code, url)
                return []

            text = resp.text
            links = re.findall(r'href="(/questions/[^"]+)"', text)
            titles = re.findall(r'<h[23][^>]*>.*?<a[^>]*>([^<]+)</a>', text, re.DOTALL)

            for i, link in enumerate(links[:max_items]):
                full_url = f"https://repost.aws{link}"
                title = titles[i].strip() if i < len(titles) else f"re:Post question {i+1}"
                items.append(Item(
                    url=full_url,
                    title=title,
                    source="repost:agentcore",
                    source_type=SourceType.COMMUNITY,
                    raw_excerpt="AWS re:Post question about AgentCore",
                ))
    except Exception as e:
        log.warning("[repost] Failed: %s", e)

    log.info("[repost] Collected %d items", len(items))
    return items
