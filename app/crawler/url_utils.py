"""URL validation, normalization, and SSRF security utilities."""

from __future__ import annotations

import ipaddress
import socket
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse


EXCLUDED_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "sms:", "blob:", "about:")
ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"}
# CGNAT range 100.64.0.0/10 (RFC 6598) is not always marked private across older libraries
CGNAT_NETWORK = ipaddress.ip_network("100.64.0.0/10")


class URLValidationError(ValueError):
    """Raised when a supplied URL is malformed or uses an unsupported scheme."""


class SSRFSecurityError(ValueError):
    """Raised when a URL resolves to a blocked, private, or local network address."""


def validate_and_normalize_url(raw_url: str) -> str:
    """Validate an external seed URL and return its normalized form.

    Only HTTP and HTTPS URLs with a valid hostname are accepted.
    """
    if not isinstance(raw_url, str):
        raise URLValidationError("URL must be a string.")

    cleaned = raw_url.strip()
    if not cleaned:
        raise URLValidationError("Website URL cannot be empty.")

    if any(ch.isspace() for ch in cleaned):
        raise URLValidationError("Website URL must not contain whitespace.")

    parsed = urlparse(cleaned)
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise URLValidationError(
            "Invalid URL scheme. Please enter a full URL starting with http:// or https://."
        )

    if not parsed.netloc or not parsed.hostname:
        raise URLValidationError("Invalid URL: missing domain/hostname.")

    # Validate port range if explicitly provided
    try:
        port = parsed.port
    except ValueError as exc:
        raise URLValidationError(f"Invalid URL port: {exc}") from exc

    if port is not None and not (1 <= port <= 65535):
        raise URLValidationError("Invalid URL port number.")

    normalized = normalize_url(cleaned)
    if not normalized:
        raise URLValidationError("Unable to normalize the provided URL.")
    return normalized


def normalize_url(url: str, base_url: Optional[str] = None) -> Optional[str]:
    """Resolve relative URLs, strip fragments, normalize trailing slashes, and sort query params.

    Returns None for non-crawlable schemes (mailto:, tel:, javascript:, etc.) or invalid links.
    """
    if not url:
        return None

    candidate = url.strip()
    if not candidate or candidate.startswith("#"):
        return None

    lowered = candidate.lower()
    if lowered.startswith(EXCLUDED_SCHEMES):
        return None

    if base_url:
        candidate = urljoin(base_url, candidate)

    parsed = urlparse(candidate)
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        return None

    hostname = parsed.hostname
    if not hostname:
        return None

    hostname = hostname.lower().rstrip(".")
    try:
        port = parsed.port
    except ValueError:
        return None

    # Strip default ports so http://example.com:80 and http://example.com match
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        port = None

    # Bracket IPv6 literals when rebuilding netloc
    host_display = f"[{hostname}]" if ":" in hostname else hostname
    netloc = f"{host_display}:{port}" if port else host_display

    # Normalize path: root stays "/", non-root drops trailing slash unless it is "/"
    path = parsed.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
        if not path:
            path = "/"

    # Sort query parameters deterministically so ?b=2&a=1 and ?a=1&b=2 are treated as the same URL
    query_pairs = parse_qsl(parsed.query, keep_blank_values=True)
    sorted_query = urlencode(sorted(query_pairs))

    # Fragment is always removed
    return urlunparse((scheme, netloc, path, "", sorted_query, ""))


def is_internal_url(url: str, root_url: str) -> bool:
    """Return True if url belongs to the same host (and port) as root_url."""
    parsed_url = urlparse(url)
    parsed_root = urlparse(root_url)
    return (
        parsed_url.scheme.lower() in ALLOWED_SCHEMES
        and parsed_url.netloc.lower() == parsed_root.netloc.lower()
    )


def _is_disallowed_ip(ip_str: str) -> bool:
    """Return True if the IP address is private, loopback, link-local, or non-public."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return True

    if isinstance(ip_obj, ipaddress.IPv4Address) and ip_obj in CGNAT_NETWORK:
        return True

    return not ip_obj.is_global


def resolve_hostname_ips(hostname: str, port: int) -> list[str]:
    """Resolve DNS addresses for a hostname. Separated for clean unit mocking."""
    addr_info = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    ips: list[str] = []
    for entry in addr_info:
        sockaddr = entry[4]
        if sockaddr and sockaddr[0]:
            # Strip IPv6 zone index if present (e.g. fe80::1%eth0)
            ip_part = sockaddr[0].split("%")[0]
            if ip_part not in ips:
                ips.append(ip_part)
    return ips


def validate_url_ssrf(url: str) -> list[str]:
    """Verify that the URL does not target localhost, private networks, or link-local IPs.

    Returns the list of validated public IP addresses resolved for the host.
    Raises SSRFSecurityError if any resolved IP or hostname is unsafe.
    """
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise SSRFSecurityError(f"Unsupported URL scheme for network request: {scheme or 'none'}")

    hostname = (parsed.hostname or "").lower().rstrip(".")
    if not hostname:
        raise SSRFSecurityError("Missing hostname in URL.")

    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".localhost") or hostname.endswith(".local"):
        raise SSRFSecurityError(f"Blocked local or reserved hostname: {hostname}")

    port = parsed.port or (443 if scheme == "https" else 80)

    # Check direct IP literals immediately
    try:
        ip_literal = ipaddress.ip_address(hostname)
    except ValueError:
        ip_literal = None

    if ip_literal is not None:
        if _is_disallowed_ip(str(ip_literal)):
            raise SSRFSecurityError(f"Blocked private or non-public IP address: {hostname}")
        return [str(ip_literal)]

    # Resolve DNS and validate every returned address
    try:
        resolved_ips = resolve_hostname_ips(hostname, port)
    except socket.gaierror as exc:
        raise SSRFSecurityError(f"DNS resolution failed for '{hostname}': {exc}") from exc

    if not resolved_ips:
        raise SSRFSecurityError(f"No IP addresses resolved for '{hostname}'.")

    for ip_addr in resolved_ips:
        if _is_disallowed_ip(ip_addr):
            raise SSRFSecurityError(
                f"Blocked SSRF target: '{hostname}' resolved to non-public IP {ip_addr}."
            )

    return resolved_ips
