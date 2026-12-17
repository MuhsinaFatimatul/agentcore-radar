from radar.models import Item, SourceType, Category
from radar.enrich.keyword_classifier import classify_by_keywords
from radar.enrich.lab_impact import detect_lab_impact


def _make_item(title="Test", excerpt="", source="test", source_type=SourceType.COMMUNITY):
    return Item(url="https://example.com", title=title, source=source, source_type=source_type, raw_excerpt=excerpt)


def test_keyword_classifier_new_capability():
    item = _make_item("Introducing AgentCore Browser Tool", "AgentCore now supports browser automation")
    classify_by_keywords(item, {})
    assert item.category == Category.NEW_CAPABILITIES
    assert item.importance >= 4
    assert item.enriched


def test_keyword_classifier_breaking_change():
    item = _make_item("Breaking change in CLI", "deprecated command removed")
    classify_by_keywords(item, {})
    assert item.importance == 5


def test_keyword_classifier_alternative():
    item = _make_item("CrewAI release", source_type=SourceType.ALTERNATIVE)
    classify_by_keywords(item, {})
    assert item.category == Category.ALTERNATIVES


def test_keyword_classifier_tutorial():
    item = _make_item("Getting started with AgentCore", "tutorial on how to build agents")
    classify_by_keywords(item, {})
    assert item.workshop_use.value == "add to lab"


def test_lab_impact_deprecated_package():
    item = _make_item(
        "PyPI: strands-agents-tools 0.9.0 [DEPRECATED]",
        "strands-agents-tools deprecated",
        source="pypi:strands-agents-tools",
        source_type=SourceType.PACKAGE,
    )
    lab_cfg = {
        "packages": {
            "strands-agents-tools": {"current_version": "0.9.0"},
        },
        "npm_packages": {},
        "cli_commands": [],
        "api_names": [],
        "capabilities_used": [],
    }
    impacted = detect_lab_impact([item], lab_cfg)
    assert len(impacted) == 1
    assert impacted[0].is_lab_impact
    assert impacted[0].importance == 5


def test_lab_impact_major_version_bump():
    item = Item(
        url="https://pypi.org/project/strands-agents/2.0.0/",
        title="PyPI: strands-agents 2.0.0",
        source="pypi:strands-agents",
        source_type=SourceType.PACKAGE,
        raw_excerpt="Major release",
        tags=["2.0.0"],
    )
    lab_cfg = {
        "packages": {
            "strands-agents": {"current_version": "1.69.0"},
        },
        "npm_packages": {},
        "cli_commands": [],
        "api_names": [],
        "capabilities_used": [],
    }
    impacted = detect_lab_impact([item], lab_cfg)
    assert len(impacted) == 1
    assert "Major version bump" in impacted[0].lab_impact_detail


def test_lab_impact_no_false_positive():
    item = _make_item("New feature added", "great new thing", source="pypi:some-other-package", source_type=SourceType.PACKAGE)
    lab_cfg = {"packages": {"strands-agents": {"current_version": "1.0.0"}}, "npm_packages": {}, "cli_commands": [], "api_names": [], "capabilities_used": []}
    impacted = detect_lab_impact([item], lab_cfg)
    assert len(impacted) == 0
