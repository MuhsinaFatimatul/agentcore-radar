from __future__ import annotations
import json
import logging
import shutil
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from .models import Item

log = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
STATIC_DIR = Path(__file__).parent.parent / "site_static"
SITE_DIR = Path("site")


def render_site(items: list[Item], curriculum: dict) -> None:
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    data_dir = SITE_DIR / "data"
    data_dir.mkdir(exist_ok=True)

    items_data = []
    for item in sorted(items, key=lambda i: i.collected_at, reverse=True):
        items_data.append({
            "id": item.id,
            "url": item.url,
            "title": item.title,
            "source": item.source,
            "source_type": item.source_type.value,
            "published_at": item.published_at.isoformat() if item.published_at else None,
            "author": item.author,
            "collected_at": item.collected_at.isoformat() if item.collected_at else None,
            "category": item.category.value if item.category else None,
            "summary": item.summary,
            "why_it_matters": item.why_it_matters,
            "importance": item.importance,
            "sentiment": item.sentiment.value if item.sentiment else "neutral",
            "tags": item.tags,
            "workshop_use": item.workshop_use.value if item.workshop_use else "just FYI",
            "is_lab_impact": item.is_lab_impact,
            "lab_impact_detail": item.lab_impact_detail,
        })

    (data_dir / "items.json").write_text(json.dumps(items_data, indent=2))
    (data_dir / "curriculum.json").write_text(json.dumps(curriculum, indent=2))

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    html = env.get_template("dashboard.html").render()
    (SITE_DIR / "index.html").write_text(html)

    if STATIC_DIR.exists():
        for subdir in ("css", "js", "icons"):
            src = STATIC_DIR / subdir
            dst = SITE_DIR / subdir
            if src.exists():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)

    log.info("[site] Generated site in %s (%d items)", SITE_DIR, len(items_data))
