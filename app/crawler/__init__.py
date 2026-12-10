"""Website crawler package."""

from app.crawler.crawler import (
    CrawlError,
    CrawlNetworkError,
    CrawlResult,
    CrawlTimeoutError,
    LinkCheckResult,
    WebsiteCrawler,
)
from app.crawler.url_utils import (
    SSRFSecurityError,
    URLValidationError,
    is_internal_url,
    normalize_url,
    validate_and_normalize_url,
    validate_url_ssrf,
)

__all__ = [
    "CrawlError",
    "CrawlNetworkError",
    "CrawlResult",
    "CrawlTimeoutError",
    "LinkCheckResult",
    "SSRFSecurityError",
    "URLValidationError",
    "WebsiteCrawler",
    "is_internal_url",
    "normalize_url",
    "validate_and_normalize_url",
    "validate_url_ssrf",
]
