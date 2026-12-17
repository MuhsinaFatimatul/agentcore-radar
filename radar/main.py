from __future__ import annotations
import argparse
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
import yaml
from .models import Item
from .store import load_state, save_state, load_items, save_items, merge_items
from .collectors import COLLECTOR_MAP
from .collectors.base import safe_collect
from .enrich import enrich_items, detect_lab_impact
from .render_email import render_email
from .render_site import render_site
from .send_email import send_email

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

CONFIG_DIR = Path("config")


def load_yaml(path: Path) -> dict:
    if path.exists():
        return yaml.safe_load(path.read_text()) or {}
    return {}


def main():
    parser = argparse.ArgumentParser(description="AgentCore Radar")
    parser.add_argument("--dry-run", action="store_true", help="Write output to out/ without sending email")
    parser.add_argument("--lookback-days", type=int, default=None, help="Override lookback window")
    parser.add_argument("--weekly", action="store_true", help="Force weekly roundup mode")
    args = parser.parse_args()

    sources_cfg = load_yaml(CONFIG_DIR / "sources.yaml")
    keywords_cfg = load_yaml(CONFIG_DIR / "keywords.yaml")
    lab_cfg = load_yaml(CONFIG_DIR / "lab.yaml")
    curriculum_cfg = load_yaml(CONFIG_DIR / "curriculum.yaml")

    state = load_state()
    existing_items = load_items()

    if args.lookback_days:
        since = datetime.now(timezone.utc) - timedelta(days=args.lookback_days)
    elif state.last_run:
        since = state.last_run
    else:
        since = datetime.now(timezone.utc) - timedelta(days=60)

    log.info("Collecting since %s", since.isoformat())

    all_keywords = keywords_cfg.get("primary", []) + keywords_cfg.get("secondary", [])
    noise_words = keywords_cfg.get("noise_words", [])

    # Collect
    new_raw: list[Item] = []
    source_stats: dict[str, dict] = {}

    for source_name, source_cfg in sources_cfg.get("sources", {}).items():
        if not source_cfg.get("enabled", True):
            continue
        source_type = source_cfg.get("type", "")
        collector = COLLECTOR_MAP.get(source_type)
        if not collector:
            log.warning("Unknown source type '%s' for %s", source_type, source_name)
            continue

        log.info("Collecting from %s (%s)", source_name, source_type)
        collected = safe_collect(
            source_name,
            collector,
            source_cfg,
            since=since,
            keywords=all_keywords,
        )
        source_stats[source_name] = {"fetched": len(collected), "kept": 0, "errors": 0}

        # Filter noise
        filtered = []
        for item in collected:
            text = f"{item.title} {item.raw_excerpt}".lower()
            if any(nw.lower() in text for nw in noise_words):
                continue
            if not item.url.startswith("http"):
                continue
            filtered.append(item)

        source_stats[source_name]["kept"] = len(filtered)
        new_raw.extend(filtered)

    log.info("Total collected: %d raw items", len(new_raw))

    # Merge & dedupe
    existing_items, added = merge_items(existing_items, new_raw)
    log.info("New unique items: %d", len(added))

    # Enrich
    if added:
        enrich_items(added, keywords_cfg)
        detect_lab_impact(added, lab_cfg)

    # Save
    state.last_run = datetime.now(timezone.utc)
    save_items(existing_items)
    save_state(state)

    # Load focus if exists
    focus_cfg = load_yaml(CONFIG_DIR / "focus.yaml")
    focus_categories = focus_cfg.get("categories") if focus_cfg else None

    # Render email
    dashboard_url = os.environ.get("DASHBOARD_URL", "")
    if added:
        subject = f"AgentCore Radar: {datetime.now(timezone.utc).strftime('%b %d, %Y')}"
        if args.weekly:
            subject = f"AgentCore Radar Weekly: {datetime.now(timezone.utc).strftime('%b %d, %Y')}"
        html, plain = render_email(added, dashboard_url=dashboard_url, focus_categories=focus_categories)

        if args.dry_run:
            out_dir = Path("out")
            out_dir.mkdir(exist_ok=True)
            (out_dir / "email.html").write_text(html)
            (out_dir / "email.txt").write_text(plain)
            log.info("Dry run: wrote email to out/email.html")
        else:
            send_email(html, plain, subject)
            state.last_email_date = datetime.now(timezone.utc)
            if args.weekly:
                state.last_weekly_date = datetime.now(timezone.utc)
            save_state(state)
    else:
        log.info("No new items to email")

    # Render site
    render_site(list(existing_items.values()), curriculum_cfg)
    log.info("Site generated in site/")

    # Summary
    log.info("=== Run Summary ===")
    for name, stats in source_stats.items():
        log.info("  %s: fetched=%d kept=%d errors=%d", name, stats["fetched"], stats["kept"], stats["errors"])
    log.info("  Total new: %d | Total stored: %d", len(added), len(existing_items))


if __name__ == "__main__":
    main()
