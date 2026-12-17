import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from radar.models import Item, SourceType
from radar.store import merge_items, load_items, save_items


def _make_item(url="https://example.com/1", title="Test"):
    return Item(url=url, title=title, source="test", source_type=SourceType.COMMUNITY)


def test_merge_deduplicates():
    existing = {}
    item1 = _make_item("https://example.com/1", "First")
    item2 = _make_item("https://example.com/1", "Duplicate")
    item3 = _make_item("https://example.com/2", "Second")

    existing, added = merge_items(existing, [item1])
    assert len(added) == 1
    assert len(existing) == 1

    existing, added = merge_items(existing, [item2, item3])
    assert len(added) == 1
    assert len(existing) == 2


def test_merge_canonical_dedup():
    existing = {}
    item1 = _make_item("https://example.com/page", "No UTM")
    item2 = _make_item("https://example.com/page?utm_source=twitter", "With UTM")

    existing, added = merge_items(existing, [item1])
    assert len(added) == 1

    existing, added = merge_items(existing, [item2])
    assert len(added) == 0
    assert len(existing) == 1


def test_save_load_roundtrip(tmp_path):
    items_path = tmp_path / "items.jsonl"
    state_path = tmp_path / "state.json"

    item = _make_item()
    items = {item.id: item}

    with patch("radar.store.ITEMS_PATH", items_path), patch("radar.store.DATA_DIR", tmp_path):
        save_items(items)
        loaded = load_items()

    with patch("radar.store.ITEMS_PATH", items_path):
        loaded = load_items()

    assert len(loaded) == 1
    assert list(loaded.values())[0].title == "Test"
