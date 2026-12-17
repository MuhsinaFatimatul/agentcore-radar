from __future__ import annotations
import logging
import re
from datetime import datetime, timezone
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)


def collect_docs_scrape(config: dict, since: datetime | None = None, **_) -> list[Item]:
    url = config.get("url", "")
    if not url:
        return []

    items = []

    try:
        with get_client() as client:
            resp = client.get(url)
            if resp.status_code != 200:
                log.warning("[docs_scrape] Got status %d", resp.status_code)
                return []

            text = resp.text
            sections = re.split(r'<h[23][^>]*>', text)

            for section in sections[1:]:
                title_match = re.match(r'[^<]*', section)
                title = title_match.group(0).strip() if title_match else ""
                if not title:
                    continue

                content = re.sub(r'<[^>]+>', ' ', section)
                content = re.sub(r'\s+', ' ', content).strip()[:2000]

                items.append(Item(
                    url=url,
                    title=f"Release: {title}",
                    source="agentcore_docs",
                    source_type=SourceType.OFFICIAL,
                    raw_excerpt=content,
                ))
    except Exception as e:
        log.warning("[docs_scrape] Failed: %s", e)

    log.info("[docs_scrape] Collected %d items", len(items))
    return items[:config.get("max_items", 20)]
