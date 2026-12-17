from __future__ import annotations
import hashlib
from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class SourceType(str, Enum):
    OFFICIAL = "official"
    GITHUB = "github"
    PACKAGE = "package"
    VIDEO = "video"
    COMMUNITY = "community"
    ALTERNATIVE = "alternative"


class Category(str, Enum):
    NEW_CAPABILITIES = "New Capabilities"
    CONNECTORS_INTEGRATIONS = "Connectors & Integrations"
    MULTI_AGENT = "Multi-Agent"
    OPS_OBSERVABILITY = "Ops & Observability"
    EVALUATION_TESTING = "Evaluation & Testing"
    SECURITY_IDENTITY = "Security/Identity/Policy"
    BUILDS_SHOWCASES = "Builds & Showcases"
    EXPERIENCES_DRAWBACKS = "Experiences & Drawbacks"
    ALTERNATIVES = "Alternatives"
    LAB_IMPACT = "Lab Impact"


class Sentiment(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


class WorkshopUse(str, Enum):
    MENTION = "mention in talk"
    ADD_TO_LAB = "add to lab"
    FAQ_ANSWER = "FAQ answer"
    JUST_FYI = "just FYI"


class Item(BaseModel):
    id: str = ""
    url: str
    title: str
    source: str
    source_type: SourceType
    published_at: Optional[datetime] = None
    author: Optional[str] = None
    raw_excerpt: str = ""
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    category: Optional[Category] = None
    summary: Optional[str] = None
    why_it_matters: Optional[str] = None
    importance: int = 3
    sentiment: Sentiment = Sentiment.NEUTRAL
    tags: list[str] = Field(default_factory=list)
    workshop_use: WorkshopUse = WorkshopUse.JUST_FYI
    is_lab_impact: bool = False
    lab_impact_detail: Optional[str] = None
    enriched: bool = False

    def model_post_init(self, __context) -> None:
        if not self.id:
            self.id = self._make_id()

    def _make_id(self) -> str:
        canonical = canonicalize_url(self.url)
        return hashlib.sha1(canonical.encode()).hexdigest()[:16]

    @field_validator("raw_excerpt")
    @classmethod
    def truncate_excerpt(cls, v: str) -> str:
        if len(v) > 2000:
            return v[:2000] + "..."
        return v


class State(BaseModel):
    last_run: Optional[datetime] = None
    last_email_date: Optional[datetime] = None
    last_weekly_date: Optional[datetime] = None
    cursors: dict[str, str] = Field(default_factory=dict)
    llm_tokens_used: int = 0


def canonicalize_url(url: str) -> str:
    from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
    parsed = urlparse(url)
    params = parse_qs(parsed.query)
    for key in list(params.keys()):
        low = key.lower()
        if low.startswith("utm_") or low in ("ref", "source", "gi", "sk"):
            del params[key]
    clean_query = urlencode(params, doseq=True)
    cleaned = parsed._replace(
        scheme=parsed.scheme.lower(),
        netloc=parsed.netloc.lower().rstrip("."),
        path=parsed.path.rstrip("/") or "/",
        query=clean_query,
        fragment="",
    )
    return urlunparse(cleaned)


def unwrap_google_redirect(url: str) -> str:
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(url)
    if "google" in parsed.netloc and "/url" in parsed.path:
        qs = parse_qs(parsed.query)
        if "url" in qs:
            return qs["url"][0]
        if "q" in qs:
            return qs["q"][0]
    return url
