from __future__ import annotations
import logging
from datetime import datetime, timezone
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from .models import Item, Category

log = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


def render_email(
    items: list[Item],
    dashboard_url: str = "",
    focus_categories: list[str] | None = None,
) -> tuple[str, str]:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )

    lab_impact = [i for i in items if i.is_lab_impact]
    top5 = sorted([i for i in items if not i.is_lab_impact], key=lambda x: x.importance, reverse=True)[:5]
    videos = [i for i in items if i.source_type.value == "video"]

    by_category: dict[str, list[Item]] = {}
    for item in items:
        if item.is_lab_impact:
            continue
        cat = item.category.value if item.category else "Uncategorized"
        by_category.setdefault(cat, []).append(item)

    alternatives = by_category.pop(Category.ALTERNATIVES.value, [])

    for cat in by_category:
        by_category[cat] = sorted(by_category[cat], key=lambda x: x.importance, reverse=True)

    now = datetime.now(timezone.utc)
    hour = now.hour
    if hour < 12:
        greeting = "Good morning"
    elif hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    encouraging_lines = [
        "Partners in 5 continents learn AgentCore from you. Stay one release ahead.",
        "Every item you absorb makes the next workshop sharper.",
        "Your workshop attendees are counting on you to know this stuff.",
        "Knowledge compounds. Each item today pays off in the next session.",
        "The best instructors stay curious. Keep reading.",
    ]
    line_idx = now.toordinal() % len(encouraging_lines)

    ctx = {
        "date": now.strftime("%B %d, %Y"),
        "greeting": greeting,
        "encouraging_line": encouraging_lines[line_idx],
        "total_new": len(items),
        "lab_impact_count": len(lab_impact),
        "video_count": len(videos),
        "lab_impact": lab_impact,
        "top5": top5,
        "by_category": by_category,
        "alternatives": alternatives,
        "videos": videos[:8],
        "dashboard_url": dashboard_url,
        "max_per_category": 8,
        "focus_categories": focus_categories,
    }

    html = env.get_template("email.html").render(**ctx)
    plain = env.get_template("email.txt").render(**ctx)
    return html, plain
