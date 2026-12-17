from __future__ import annotations
import logging
import os
from datetime import datetime, timezone
from dateutil.parser import parse as parse_date
from ..models import Item, SourceType, Category
from .base import get_client

log = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"


def collect_github(config: dict, since: datetime | None = None, **_) -> list[Item]:
    token = os.environ.get("GITHUB_TOKEN", "")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    items = []
    category_override = config.get("category_override")

    with get_client(headers=headers) as client:
        for repo_cfg in config.get("repos", []):
            owner, name = repo_cfg["owner"], repo_cfg["name"]
            tracks = repo_cfg.get("track", ["releases"])
            repo_slug = f"{owner}/{name}"

            if "releases" in tracks:
                try:
                    resp = client.get(f"{GITHUB_API}/repos/{repo_slug}/releases", params={"per_page": 10})
                    resp.raise_for_status()
                    for rel in resp.json():
                        pub = parse_date(rel["published_at"]) if rel.get("published_at") else None
                        if since and pub and pub < since:
                            continue
                        tag = rel.get("tag_name", "")
                        title = f"[{repo_slug}] {rel.get('name') or tag}"
                        body = (rel.get("body") or "")[:2000]
                        items.append(Item(
                            url=rel["html_url"],
                            title=title,
                            source=f"github:{repo_slug}",
                            source_type=SourceType.ALTERNATIVE if category_override == "alternatives" else SourceType.GITHUB,
                            published_at=pub,
                            author=rel.get("author", {}).get("login"),
                            raw_excerpt=body,
                            tags=[tag],
                        ))
                except Exception as e:
                    log.warning("[github] Releases failed for %s: %s", repo_slug, e)

            if "issues" in tracks:
                max_issues = config.get("max_issues_per_repo", 10)
                if max_issues <= 0:
                    continue
                try:
                    params = {"state": "open", "sort": "created", "direction": "desc", "per_page": max_issues}
                    if since:
                        params["since"] = since.isoformat()
                    resp = client.get(f"{GITHUB_API}/repos/{repo_slug}/issues", params=params)
                    resp.raise_for_status()
                    for issue in resp.json():
                        if issue.get("pull_request"):
                            continue
                        pub = parse_date(issue["created_at"]) if issue.get("created_at") else None
                        items.append(Item(
                            url=issue["html_url"],
                            title=f"[{repo_slug}] #{issue['number']}: {issue['title']}",
                            source=f"github:{repo_slug}",
                            source_type=SourceType.GITHUB,
                            published_at=pub,
                            author=issue.get("user", {}).get("login"),
                            raw_excerpt=(issue.get("body") or "")[:2000],
                            tags=[l["name"] for l in issue.get("labels", [])],
                        ))
                except Exception as e:
                    log.warning("[github] Issues failed for %s: %s", repo_slug, e)

        for query in config.get("search_queries", []):
            max_search = config.get("max_search_results", 20)
            try:
                params = {"q": query, "sort": "updated", "order": "desc", "per_page": min(max_search, 30)}
                resp = client.get(f"{GITHUB_API}/search/repositories", params=params)
                resp.raise_for_status()
                for repo in resp.json().get("items", [])[:max_search]:
                    updated = parse_date(repo["updated_at"]) if repo.get("updated_at") else None
                    if since and updated and updated < since:
                        continue
                    items.append(Item(
                        url=repo["html_url"],
                        title=f"Repo: {repo['full_name']} ({repo.get('stargazers_count', 0)}★)",
                        source="github:search",
                        source_type=SourceType.GITHUB,
                        published_at=updated,
                        author=repo.get("owner", {}).get("login"),
                        raw_excerpt=(repo.get("description") or "")[:2000],
                        tags=repo.get("topics", []),
                    ))
            except Exception as e:
                log.warning("[github] Search failed for '%s': %s", query, e)

    log.info("[github] Collected %d items", len(items))
    return items
