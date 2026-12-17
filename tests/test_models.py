from radar.models import Item, SourceType, canonicalize_url, unwrap_google_redirect


def test_canonicalize_strips_utm():
    url = "https://aws.amazon.com/blogs/aws/post?utm_source=twitter&utm_medium=social&ref=foo"
    result = canonicalize_url(url)
    assert "utm_" not in result
    assert "ref=" not in result
    assert result.startswith("https://aws.amazon.com/blogs/aws/post")


def test_canonicalize_normalizes_case():
    assert canonicalize_url("HTTPS://AWS.Amazon.COM/Path/") == canonicalize_url("https://aws.amazon.com/Path")


def test_canonicalize_strips_trailing_slash():
    assert canonicalize_url("https://example.com/page/") == canonicalize_url("https://example.com/page")


def test_unwrap_google_redirect():
    url = "https://www.google.com/url?q=https://example.com/article&sa=D"
    assert unwrap_google_redirect(url) == "https://example.com/article"


def test_unwrap_google_redirect_passthrough():
    url = "https://example.com/article"
    assert unwrap_google_redirect(url) == url


def test_item_id_from_url():
    item = Item(url="https://example.com/article", title="Test", source="test", source_type=SourceType.COMMUNITY)
    assert len(item.id) == 16
    item2 = Item(url="https://example.com/article?utm_source=foo", title="Test", source="test", source_type=SourceType.COMMUNITY)
    assert item.id == item2.id


def test_item_excerpt_truncation():
    long_text = "x" * 3000
    item = Item(url="https://example.com", title="Test", source="test", source_type=SourceType.COMMUNITY, raw_excerpt=long_text)
    assert len(item.raw_excerpt) <= 2003
