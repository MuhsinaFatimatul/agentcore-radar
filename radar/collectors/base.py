from __future__ import annotations
import logging
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

log = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 30.0
USER_AGENT = "AgentCoreRadar/1.0 (github.com/agentcore-radar; contact@workshop.dev)"


def get_client(**kwargs) -> httpx.Client:
    return httpx.Client(
        timeout=kwargs.pop("timeout", DEFAULT_TIMEOUT),
        headers={"User-Agent": USER_AGENT, **kwargs.pop("headers", {})},
        follow_redirects=True,
        **kwargs,
    )


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
    reraise=True,
)
def fetch_url(url: str, client: httpx.Client | None = None, **kwargs) -> httpx.Response:
    if client:
        return client.get(url, **kwargs)
    with get_client() as c:
        return c.get(url, **kwargs)


def safe_collect(name: str, func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except Exception as e:
        log.warning("[%s] Collection failed: %s", name, e)
        return []
