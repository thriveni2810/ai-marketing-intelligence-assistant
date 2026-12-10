"""Breadth-first internal website crawler with SSRF protection and deduplication."""

from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from app.crawler.robots import RobotsChecker
from app.crawler.url_utils import (
    SSRFSecurityError,
    URLValidationError,
    is_internal_url,
    normalize_url,
    validate_and_normalize_url,
    validate_url_ssrf,
)
from app.schemas.audit import CrawledPage

logger = logging.getLogger(__name__)

MAX_REDIRECT_HOPS = 5
MAX_EXTRA_LINK_CHECKS = 50


class CrawlError(Exception):
    """Base exception for fatal crawl failures."""


class CrawlTimeoutError(CrawlError):
    """Raised when the seed URL times out and no pages can be crawled."""


class CrawlNetworkError(CrawlError):
    """Raised when the seed URL fails due to network/DNS/HTTP errors."""


@dataclass
class LinkCheckResult:
    """Cached HTTP status check result for an internal destination URL."""

    url: str
    final_url: str
    status_code: Optional[int] = None
    error: Optional[str] = None
    error_type: Optional[str] = None  # "http_error", "timeout", "connection_error", "ssrf_blocked"


@dataclass
class CrawlResult:
    """Complete output from WebsiteCrawler.crawl()."""

    seed_url: str
    normalized_url: str
    effective_root_url: str
    pages: list[CrawledPage] = field(default_factory=list)
    failed_pages: list[CrawledPage] = field(default_factory=list)
    internal_link_edges: list[tuple[str, str]] = field(default_factory=list)
    link_check_cache: dict[str, LinkCheckResult] = field(default_factory=dict)
    crawled_urls: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


class WebsiteCrawler:
    """Crawls internal HTML pages starting from a validated seed URL."""

    def __init__(
        self,
        max_pages: int = 30,
        max_depth: int = 3,
        timeout_seconds: int = 10,
        request_delay: float = 0.25,
        user_agent: str = "AIMarketingIntelligenceBot/1.0 (+https://github.com/ai-marketing-intelligence-assistant)",
        session: Optional[requests.Session] = None,
    ) -> None:
        self.max_pages = max(1, max_pages)
        self.max_depth = max(0, max_depth)
        self.timeout_seconds = max(1, timeout_seconds)
        self.request_delay = max(0.0, request_delay)
        self.user_agent = user_agent
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})

    def _safe_request(self, method: str, url: str) -> tuple[requests.Response, list[str], str]:
        """Perform an HTTP request while manually validating every redirect hop for SSRF."""
        current_url = url
        redirect_chain: list[str] = []

        for _ in range(MAX_REDIRECT_HOPS + 1):
            validate_url_ssrf(current_url)
            response = self.session.request(
                method=method,
                url=current_url,
                timeout=self.timeout_seconds,
                allow_redirects=False,
            )

            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("Location")
                if not location:
                    return response, redirect_chain, current_url

                next_url = normalize_url(location, base_url=current_url)
                if not next_url:
                    raise SSRFSecurityError(f"Invalid or unsupported redirect target: {location}")

                if next_url in redirect_chain or next_url == current_url:
                    raise CrawlNetworkError(f"Redirect loop detected at {next_url}")

                redirect_chain.append(current_url)
                current_url = next_url
                continue

            return response, redirect_chain, current_url

        raise CrawlNetworkError(f"Exceeded maximum redirect limit ({MAX_REDIRECT_HOPS}) for {url}")

    def _fetch_robots_response(self, robots_url: str) -> requests.Response:
        response, _, _ = self._safe_request("GET", robots_url)
        return response

    def _check_link_status(self, url: str) -> LinkCheckResult:
        """Check HTTP status for an internal URL without re-fetching if already cached."""
        try:
            response, _, final_url = self._safe_request("HEAD", url)
            if response.status_code == 405:
                response, _, final_url = self._safe_request("GET", url)
            error_msg = (
                f"HTTP {response.status_code} {response.reason or ''}".strip()
                if response.status_code >= 400
                else None
            )
            error_type = "http_error" if response.status_code >= 400 else None
            return LinkCheckResult(
                url=url,
                final_url=final_url,
                status_code=response.status_code,
                error=error_msg,
                error_type=error_type,
            )
        except SSRFSecurityError as exc:
            return LinkCheckResult(
                url=url,
                final_url=url,
                status_code=None,
                error=str(exc),
                error_type="ssrf_blocked",
            )
        except requests.Timeout:
            return LinkCheckResult(
                url=url,
                final_url=url,
                status_code=None,
                error=f"Request timed out after {self.timeout_seconds}s",
                error_type="timeout",
            )
        except (requests.RequestException, CrawlNetworkError) as exc:
            return LinkCheckResult(
                url=url,
                final_url=url,
                status_code=None,
                error=str(exc),
                error_type="connection_error",
            )

    def _extract_links_and_canonical(
        self,
        html: str,
        page_url: str,
        effective_root_url: str,
    ) -> tuple[Optional[str], list[str], list[str]]:
        """Extract canonical URL, internal links, and external links from HTML."""
        soup = BeautifulSoup(html, "html.parser")

        # Respect <base href="..."> if present
        base_tag = soup.find("base", href=True)
        link_base = page_url
        if base_tag and base_tag.get("href"):
            resolved_base = normalize_url(base_tag["href"], base_url=page_url)
            if resolved_base:
                link_base = resolved_base

        canonical_url: Optional[str] = None
        canonical_tag = soup.find("link", rel=lambda v: v and "canonical" in [x.lower() for x in (v if isinstance(v, list) else [v])])
        if canonical_tag and canonical_tag.get("href"):
            canonical_url = normalize_url(canonical_tag["href"], base_url=link_base)

        internal_links: list[str] = []
        external_links: list[str] = []
        seen_internal: set[str] = set()
        seen_external: set[str] = set()

        for anchor in soup.find_all("a", href=True):
            raw_href = anchor.get("href", "")
            normalized_link = normalize_url(raw_href, base_url=link_base)
            if not normalized_link:
                continue

            if is_internal_url(normalized_link, effective_root_url):
                if normalized_link not in seen_internal:
                    seen_internal.add(normalized_link)
                    internal_links.append(normalized_link)
            else:
                if normalized_link not in seen_external:
                    seen_external.add(normalized_link)
                    external_links.append(normalized_link)

        return canonical_url, internal_links, external_links

    def crawl(self, seed_url: str) -> CrawlResult:
        """Crawl internal pages of the target website starting at seed_url."""
        normalized_seed = validate_and_normalize_url(seed_url)
        validate_url_ssrf(normalized_seed)

        effective_root_url = normalized_seed
        warnings: list[str] = []
        errors: list[str] = []

        robots = RobotsChecker(user_agent=self.user_agent, timeout_seconds=self.timeout_seconds)
        robots.load(normalized_seed, fetch_fn=self._fetch_robots_response)
        if robots.warning:
            warnings.append(robots.warning)

        effective_delay = self.request_delay
        if robots.crawl_delay_seconds is not None and robots.crawl_delay_seconds > effective_delay:
            effective_delay = robots.crawl_delay_seconds
            warnings.append(f"Respecting robots.txt crawl-delay of {effective_delay}s.")

        queue: deque[tuple[str, int]] = deque([(normalized_seed, 0)])
        queued_or_visited: set[str] = {normalized_seed}
        crawled_pages: list[CrawledPage] = []
        failed_pages: list[CrawledPage] = []
        link_check_cache: dict[str, LinkCheckResult] = {}
        internal_link_edges: list[tuple[str, str]] = []
        seen_edges: set[tuple[str, str]] = set()
        first_request = True

        while queue and (len(crawled_pages) + len(failed_pages)) < self.max_pages:
            current_url, depth = queue.popleft()

            if not robots.can_fetch(current_url):
                warnings.append(f"Skipped by robots.txt: {current_url}")
                continue

            if not first_request and effective_delay > 0:
                time.sleep(effective_delay)
            first_request = False

            start_time = time.perf_counter()
            try:
                response, redirect_chain, final_url = self._safe_request("GET", current_url)
            except SSRFSecurityError as exc:
                if depth == 0 and not crawled_pages:
                    raise
                msg = f"SSRF check blocked {current_url}: {exc}"
                errors.append(msg)
                failed_pages.append(
                    CrawledPage(
                        url=current_url,
                        final_url=current_url,
                        depth=depth,
                        error=str(exc),
                        error_type="ssrf_blocked",
                    )
                )
                link_check_cache[current_url] = LinkCheckResult(
                    url=current_url,
                    final_url=current_url,
                    error=str(exc),
                    error_type="ssrf_blocked",
                )
                continue
            except requests.Timeout as exc:
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                if depth == 0 and not crawled_pages:
                    raise CrawlTimeoutError(
                        f"Timed out while fetching seed URL '{current_url}' after {self.timeout_seconds}s."
                    ) from exc
                msg = f"Timeout fetching {current_url} after {self.timeout_seconds}s"
                warnings.append(msg)
                failed_pages.append(
                    CrawledPage(
                        url=current_url,
                        final_url=current_url,
                        depth=depth,
                        error=msg,
                        error_type="timeout",
                        fetch_time_ms=round(elapsed_ms, 2),
                    )
                )
                link_check_cache[current_url] = LinkCheckResult(
                    url=current_url,
                    final_url=current_url,
                    error=msg,
                    error_type="timeout",
                )
                continue
            except (requests.RequestException, CrawlNetworkError) as exc:
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                if depth == 0 and not crawled_pages:
                    raise CrawlNetworkError(
                        f"Failed to fetch seed URL '{current_url}': {exc}"
                    ) from exc
                msg = f"Network error fetching {current_url}: {exc}"
                errors.append(msg)
                failed_pages.append(
                    CrawledPage(
                        url=current_url,
                        final_url=current_url,
                        depth=depth,
                        error=str(exc),
                        error_type="connection_error",
                        fetch_time_ms=round(elapsed_ms, 2),
                    )
                )
                link_check_cache[current_url] = LinkCheckResult(
                    url=current_url,
                    final_url=current_url,
                    error=str(exc),
                    error_type="connection_error",
                )
                continue

            elapsed_ms = (time.perf_counter() - start_time) * 1000
            status_code = response.status_code
            content_type = response.headers.get("Content-Type", "")

            # If seed URL redirected to a www/non-www canonical host, update effective root host
            if depth == 0 and final_url != current_url:
                parsed_init = urlparse(current_url)
                parsed_final = urlparse(final_url)
                if parsed_init.netloc.lower() != parsed_final.netloc.lower():
                    effective_root_url = final_url
                    warnings.append(
                        f"Seed URL redirected from {parsed_init.netloc} to {parsed_final.netloc}; "
                        "using redirected host as internal domain."
                    )
                    # Reload robots.txt for the effective host if domain changed
                    robots.load(effective_root_url, fetch_fn=self._fetch_robots_response)

            # Prevent duplicate crawl if redirect destination was already processed
            if final_url != current_url:
                queued_or_visited.add(final_url)

            # Record link check result for both requested and final URL
            is_http_error = status_code >= 400
            link_res = LinkCheckResult(
                url=current_url,
                final_url=final_url,
                status_code=status_code,
                error=f"HTTP {status_code} {response.reason or ''}".strip() if is_http_error else None,
                error_type="http_error" if is_http_error else None,
            )
            link_check_cache[current_url] = link_res
            link_check_cache[final_url] = link_res

            if is_http_error:
                if depth == 0 and not crawled_pages:
                    raise CrawlNetworkError(
                        f"Seed URL '{current_url}' returned HTTP {status_code}."
                    )
                msg = f"HTTP {status_code} at {current_url}"
                errors.append(msg)
                failed_pages.append(
                    CrawledPage(
                        url=current_url,
                        final_url=final_url,
                        status_code=status_code,
                        depth=depth,
                        content_type=content_type,
                        redirect_chain=redirect_chain,
                        error=msg,
                        error_type="http_error",
                        fetch_time_ms=round(elapsed_ms, 2),
                    )
                )
                continue

            # Only parse HTML documents for SEO content and child links
            is_html = "text/html" in content_type.lower() or "application/xhtml+xml" in content_type.lower() or not content_type
            if not is_html:
                warnings.append(f"Skipped non-HTML content ({content_type}) at {final_url}")
                continue

            if "charset=" not in content_type.lower() and (
                getattr(response, "encoding", None) or ""
            ).lower() in ("iso-8859-1", "latin-1"):
                response.encoding = getattr(response, "apparent_encoding", None) or "utf-8"

            html_content = response.text
            canonical_url, internal_links, external_links = self._extract_links_and_canonical(
                html=html_content,
                page_url=final_url,
                effective_root_url=effective_root_url,
            )

            page = CrawledPage(
                url=current_url,
                final_url=final_url,
                status_code=status_code,
                depth=depth,
                content_type=content_type,
                html=html_content,
                canonical_url=canonical_url,
                internal_links=internal_links,
                external_links=external_links,
                redirect_chain=redirect_chain,
                fetch_time_ms=round(elapsed_ms, 2),
            )
            crawled_pages.append(page)

            for dest_url in internal_links:
                edge = (final_url, dest_url)
                if edge not in seen_edges:
                    seen_edges.add(edge)
                    internal_link_edges.append(edge)

                if depth < self.max_depth and dest_url not in queued_or_visited:
                    queued_or_visited.add(dest_url)
                    queue.append((dest_url, depth + 1))

        # Check any discovered internal link destinations not yet in link_check_cache (bounded)
        unchecked_destinations: list[str] = []
        seen_unchecked: set[str] = set()
        for _, dest in internal_link_edges:
            if dest not in link_check_cache and dest not in seen_unchecked:
                seen_unchecked.add(dest)
                unchecked_destinations.append(dest)

        if len(unchecked_destinations) > MAX_EXTRA_LINK_CHECKS:
            warnings.append(
                f"Checked first {MAX_EXTRA_LINK_CHECKS} additional unvisited internal links out of "
                f"{len(unchecked_destinations)} remaining to stay within crawl budget."
            )

        for dest in unchecked_destinations[:MAX_EXTRA_LINK_CHECKS]:
            if not robots.can_fetch(dest):
                continue
            if effective_delay > 0:
                time.sleep(effective_delay)
            link_check_cache[dest] = self._check_link_status(dest)

        return CrawlResult(
            seed_url=seed_url,
            normalized_url=normalized_seed,
            effective_root_url=effective_root_url,
            pages=crawled_pages,
            failed_pages=failed_pages,
            internal_link_edges=internal_link_edges,
            link_check_cache=link_check_cache,
            crawled_urls=[p.final_url for p in crawled_pages],
            warnings=warnings,
            errors=errors,
        )
