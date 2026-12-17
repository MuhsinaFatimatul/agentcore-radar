from __future__ import annotations
import logging
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)


def collect_npm(config: dict, since: datetime | None = None, **_) -> list[Item]:
    packages = config.get("packages", [])
    items = []

    with get_client() as client:
        for pkg in packages:
            try:
                resp = client.get(f"https://registry.npmjs.org/{pkg}")
                resp.raise_for_status()
                data = resp.json()
                dist_tags = data.get("dist-tags", {})
                time_map = data.get("time", {})

                for tag_name, version in dist_tags.items():
                    if tag_name not in ("latest", "next"):
                        continue
                    pub_str = time_map.get(version)
                    pub = parse_date(pub_str).replace(tzinfo=timezone.utc) if pub_str else None
                    if since and pub and pub < since:
                        continue

                    version_info = data.get("versions", {}).get(version, {})
                    desc = version_info.get("description", data.get("description", ""))

                    items.append(Item(
                        url=f"https://www.npmjs.com/package/{pkg}/v/{version}",
                        title=f"npm: {pkg} {version} ({tag_name})",
                        source=f"npm:{pkg}",
                        source_type=SourceType.PACKAGE,
                        published_at=pub,
                        raw_excerpt=desc[:2000],
                        tags=[version, tag_name],
                    ))
            except Exception as e:
                log.warning("[npm] Failed for %s: %s", pkg, e)

    log.info("[npm] Collected %d items", len(items))
    return items
