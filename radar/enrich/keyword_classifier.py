from __future__ import annotations
from ..models import Item, Category, WorkshopUse


CATEGORY_KEYWORDS = {
    Category.NEW_CAPABILITIES: ["launch", "announce", "generally available", "preview", "new feature", "introducing", "now supports"],
    Category.CONNECTORS_INTEGRATIONS: ["connector", "integration", "gateway target", "mcp server", "identity provider"],
    Category.MULTI_AGENT: ["multi-agent", "multi agent", "orchestration", "a2a", "agent-to-agent", "supervisor"],
    Category.OPS_OBSERVABILITY: ["observability", "monitoring", "logging", "deploy", "runtime", "harness", "scaling", "cost", "pricing"],
    Category.EVALUATION_TESTING: ["evaluation", "eval", "testing", "benchmark", "quality", "metrics"],
    Category.SECURITY_IDENTITY: ["security", "identity", "authentication", "authorization", "policy", "iam", "oauth", "guardrails"],
    Category.BUILDS_SHOWCASES: ["built with", "case study", "demo", "tutorial", "workshop", "sample", "how to"],
    Category.EXPERIENCES_DRAWBACKS: ["issue", "bug", "problem", "limitation", "workaround", "pain point", "breaking change"],
    Category.LAB_IMPACT: ["breaking change", "deprecat", "migration", "removed", "renamed", "replaced"],
    Category.ALTERNATIVES: ["langgraph", "crewai", "openai agents", "google adk", "azure foundry", "vertex ai", "gemini agent"],
}


def classify_by_keywords(item: Item, keywords_config: dict) -> None:
    text = f"{item.title} {item.raw_excerpt}".lower()

    if item.source_type.value == "alternative":
        item.category = Category.ALTERNATIVES
    else:
        scores: dict[Category, int] = {}
        for cat, kws in CATEGORY_KEYWORDS.items():
            score = sum(1 for kw in kws if kw.lower() in text)
            if score > 0:
                scores[cat] = score

        hints = keywords_config.get("category_hints", {})
        for cat_key, kws in hints.items():
            cat_name = cat_key.replace("_", " ").title()
            for c in Category:
                if c.value.lower().replace("/", " ").replace("&", " ") == cat_name.lower().replace("/", " ").replace("&", " "):
                    score = sum(1 for kw in kws if kw.lower() in text)
                    if score > 0:
                        scores[c] = scores.get(c, 0) + score
                    break

        if scores:
            item.category = max(scores, key=scores.get)
        else:
            item.category = Category.BUILDS_SHOWCASES

    item.importance = 3
    if any(kw in text for kw in ["breaking", "deprecat", "removed", "migration"]):
        item.importance = 5
    elif any(kw in text for kw in ["generally available", "launch", "new feature", "introducing", "now supports", "announce"]):
        item.importance = 4
    elif any(kw in text for kw in ["issue", "bug", "problem"]):
        item.importance = 4

    if item.source_type.value == "github" and ("issue" in text or "bug" in text):
        item.workshop_use = WorkshopUse.FAQ_ANSWER
    elif any(kw in text for kw in ["tutorial", "sample", "how to", "getting started"]):
        item.workshop_use = WorkshopUse.ADD_TO_LAB
    elif item.importance >= 4:
        item.workshop_use = WorkshopUse.MENTION
    else:
        item.workshop_use = WorkshopUse.JUST_FYI

    item.summary = item.raw_excerpt[:200] if item.raw_excerpt else item.title
    item.why_it_matters = f"Relevant to AgentCore workshops: {item.category.value.lower()}"
    item.enriched = True
