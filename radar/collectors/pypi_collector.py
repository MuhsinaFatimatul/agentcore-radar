from __future__ import annotations
import logging
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
from ..models import Item, SourceType
from .base import get_client

log = logging.getLogger(__name__)


def collect_pypi(config: dict, since: datetime | None = None, **_) -> list[Item]:
    packages = config.get("packages", [])
    items = []
    category_override = config.get("category_override")

    with get_client() as client:
        for pkg in packages:
            try:
                resp = client.get(f"https://pypi.org/pypi/{pkg}/json")
                resp.raise_for_status()
                data = resp.json()
                info = data.get("info", {})
                releases = data.get("releases", {})

                for version, files in sorted(releases.items(), key=lambda x: x[0], reverse=True)[:5]:
                    if not files:
                        continue
                    upload_time = files[0].get("upload_time_iso_8601") or files[0].get("upload_time")
                    pub = None
                    if upload_time:
                        pub = parse_date(upload_time)
                        if pub.tzinfo is None:
                            pub = pub.replace(tzinfo=timezone.utc)
                    if since and pub and pub < since:
                        continue

                    yanked = files[0].get("yanked", False)
                    deprecated = "deprecated" in (info.get("summary") or "").lower()
                    title = f"PyPI: {pkg} {version}"
                    if yanked:
                        title += " [YANKED]"
                    if deprecated:
                        title += " [DEPRECATED]"

                    excerpt = info.get("summary", "")
                    if yanked:
                        excerpt = f"YANKED: {files[0].get('yanked_reason', 'No reason given')}. {excerpt}"

                    items.append(Item(
                        url=f"https://pypi.org/project/{pkg}/{version}/",
                        title=title,
                        source=f"pypi:{pkg}",
                        source_type=SourceType.ALTERNATIVE if category_override == "alternatives" else SourceType.PACKAGE,
                        published_at=pub,
                        raw_excerpt=excerpt[:2000],
                        tags=[version],
                    ))
            except Exception as e:
                log.warning("[pypi] Failed for %s: %s", pkg, e)

    log.info("[pypi] Collected %d items from %d packages", len(items), len(packages))
    return items
