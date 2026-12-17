from __future__ import annotations
import json
import logging
from pathlib import Path
from datetime import datetime, timezone
from .models import Item, State, canonicalize_url

log = logging.getLogger(__name__)

DATA_DIR = Path("data")
ITEMS_PATH = DATA_DIR / "items.jsonl"
STATE_PATH = DATA_DIR / "state.json"


def load_state() -> State:
    if STATE_PATH.exists():
        raw = json.loads(STATE_PATH.read_text())
        return State.model_validate(raw)
    return State()


def save_state(state: State) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(state.model_dump_json(indent=2))


def load_items() -> dict[str, Item]:
    items: dict[str, Item] = {}
    if not ITEMS_PATH.exists():
        return items
    for line in ITEMS_PATH.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = Item.model_validate_json(line)
            items[item.id] = item
        except Exception as e:
            log.warning("Skipping malformed item: %s", e)
    return items


def save_items(items: dict[str, Item]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    lines = []
    for item in sorted(items.values(), key=lambda i: i.collected_at or datetime.min.replace(tzinfo=timezone.utc)):
        lines.append(item.model_dump_json())
    ITEMS_PATH.write_text("\n".join(lines) + "\n" if lines else "")


def merge_items(existing: dict[str, Item], new_items: list[Item]) -> tuple[dict[str, Item], list[Item]]:
    added = []
    url_to_id: dict[str, str] = {}
    for item in existing.values():
        canonical = canonicalize_url(item.url)
        url_to_id[canonical] = item.id

    for item in new_items:
        canonical = canonicalize_url(item.url)
        if canonical in url_to_id:
            existing_id = url_to_id[canonical]
            if item.id != existing_id:
                item.id = existing_id
            continue
        if item.id in existing:
            continue
        existing[item.id] = item
        url_to_id[canonical] = item.id
        added.append(item)

    log.info("Merged %d new items (total: %d)", len(added), len(existing))
    return existing, added
