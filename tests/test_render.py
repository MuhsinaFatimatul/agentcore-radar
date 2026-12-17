from datetime import datetime, timezone
from radar.models import Item, SourceType, Category, Sentiment, WorkshopUse
from radar.render_email import render_email


def _make_items():
    return [
        Item(
            url="https://example.com/1",
            title="Breaking change in CLI",
            source="github:aws/agentcore-cli",
            source_type=SourceType.GITHUB,
            published_at=datetime(2026, 12, 15, tzinfo=timezone.utc),
            category=Category.LAB_IMPACT,
            summary="The CLI has a breaking change.",
            why_it_matters="Your lab uses these commands.",
            importance=5,
            is_lab_impact=True,
            lab_impact_detail="Affects lab command: agentcore deploy",
            enriched=True,
        ),
        Item(
            url="https://example.com/2",
            title="New Memory Feature",
            source="AWS What's New",
            source_type=SourceType.OFFICIAL,
            published_at=datetime(2026, 12, 14, tzinfo=timezone.utc),
            category=Category.NEW_CAPABILITIES,
            summary="AgentCore Memory now supports cross-region replication.",
            why_it_matters="Workshop exercises on memory will need updating.",
            importance=4,
            workshop_use=WorkshopUse.MENTION,
            enriched=True,
        ),
        Item(
            url="https://www.youtube.com/watch?v=abc123",
            title="AgentCore Deep Dive",
            source="youtube:AWS Events",
            source_type=SourceType.VIDEO,
            published_at=datetime(2026, 12, 13, tzinfo=timezone.utc),
            category=Category.BUILDS_SHOWCASES,
            summary="A deep dive into AgentCore Runtime.",
            importance=3,
            enriched=True,
        ),
    ]


def test_render_email_html():
    items = _make_items()
    html, plain = render_email(items, dashboard_url="https://example.github.io/radar/")
    assert "AgentCore Radar" in html
    assert "Breaking change in CLI" in html
    assert "Lab Impact" in html
    assert "New Memory Feature" in html
    assert "example.github.io/radar" in html
    assert '<script' not in html


def test_render_email_plain():
    items = _make_items()
    html, plain = render_email(items, dashboard_url="https://example.github.io/radar/")
    assert "LAB IMPACT" in plain
    assert "Breaking change in CLI" in plain


def test_render_email_escapes_html():
    items = [Item(
        url="https://example.com",
        title='<script>alert("xss")</script>',
        source="test",
        source_type=SourceType.COMMUNITY,
        category=Category.BUILDS_SHOWCASES,
        summary="Test <b>bold</b>",
        importance=3,
        enriched=True,
    )]
    html, _ = render_email(items)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
