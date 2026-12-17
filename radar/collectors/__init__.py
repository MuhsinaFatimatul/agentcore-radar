from .rss import collect_rss
from .github_collector import collect_github
from .pypi_collector import collect_pypi
from .npm_collector import collect_npm
from .youtube import collect_youtube_api, collect_youtube_rss
from .hackernews import collect_hackernews
from .reddit_collector import collect_reddit
from .devto import collect_devto
from .stackoverflow import collect_stackoverflow
from .google_alerts import collect_google_alerts
from .repost import collect_repost
from .docs_scrape import collect_docs_scrape

COLLECTOR_MAP = {
    "rss": collect_rss,
    "github": collect_github,
    "pypi": collect_pypi,
    "npm": collect_npm,
    "youtube_api": collect_youtube_api,
    "youtube_rss": collect_youtube_rss,
    "hackernews": collect_hackernews,
    "reddit": collect_reddit,
    "devto": collect_devto,
    "stackoverflow": collect_stackoverflow,
    "google_alerts": collect_google_alerts,
    "repost": collect_repost,
    "docs_scrape": collect_docs_scrape,
}
