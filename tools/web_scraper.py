"""
web_scraper.py — Token-efficient web scraper using the local Pinchtab server.

Architecture:
  - All requests go ONLY to localhost:9867 — never directly to the open internet.
  - URL validation blocks private/internal network targets (SSRF prevention).
  - Requests have a strict timeout to prevent blocking the agent.
  - Response size is capped to prevent memory exhaustion.

Usage:
  python web_scraper.py <url>
"""

import argparse
import ipaddress
import sys
import urllib.parse
from typing import Optional

import requests
from requests.exceptions import RequestException

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PINCHTAB_URL: str = "http://127.0.0.1:9867/text"
REQUEST_TIMEOUT_SECONDS: int = 20
MAX_RESPONSE_BYTES: int = 500_000   # 500 KB cap
BLOCKED_SCHEMES: frozenset[str] = frozenset({"file", "ftp", "javascript", "data"})


# ---------------------------------------------------------------------------
# Security guards
# ---------------------------------------------------------------------------

def _assert_url_is_safe(url: str) -> None:
    """
    Validate that the target URL is safe to pass to Pinchtab.

    Blocks:
      - Dangerous schemes (file://, javascript://, etc.)
      - RFC 1918 / loopback / link-local private IP targets (SSRF prevention)
        Note: Pinchtab itself runs on loopback, but the *target* URL must be public.
    """
    parsed = urllib.parse.urlparse(url)

    if parsed.scheme.lower() in BLOCKED_SCHEMES:
        raise ValueError(f"[SECURITY] Scheme '{parsed.scheme}' is not permitted.")

    if not parsed.scheme:
        raise ValueError("[SECURITY] URL must include a scheme (https:// or http://).")

    hostname = parsed.hostname
    if hostname is None:
        raise ValueError("[SECURITY] Could not determine hostname from URL.")

    # Try to resolve hostname to an IP for SSRF check
    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError(
                f"[SECURITY] Target '{hostname}' resolves to a private/internal address. "
                "SSRF blocked."
            )
    except ValueError as exc:
        # If it's not a bare IP, that's fine — we just can't check further without DNS
        if "[SECURITY]" in str(exc):
            raise
        # Non-IP hostnames are allowed (DNS resolution happens inside Pinchtab)


def _format_output(text: str) -> str:
    """Trim response to cap and strip excessive whitespace."""
    if len(text.encode()) > MAX_RESPONSE_BYTES:
        text = text.encode()[:MAX_RESPONSE_BYTES].decode(errors="ignore")
        text += "\n\n[TRUNCATED — response exceeded 500 KB limit]"
    return text.strip()


# ---------------------------------------------------------------------------
# Core scraping
# ---------------------------------------------------------------------------

def scrape_url(url: str) -> Optional[str]:
    """
    Send the target URL to the local Pinchtab server and return the text content.

    Returns the page text, or None on failure (error is printed to stderr).
    """
    _assert_url_is_safe(url)

    try:
        response = requests.get(
            PINCHTAB_URL,
            params={"url": url},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return _format_output(response.text)

    except RequestException as exc:
        print(f"[ERROR] Pinchtab request failed: {exc}", file=sys.stderr)
        return None


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        description="Scrape a public URL via the local Pinchtab server.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )


def main() -> None:
    parser = _build_parser()
    parser.add_argument("url", help="Target URL to scrape (must be a public https:// or http:// URL)")
    args = parser.parse_args()

    try:
        content = scrape_url(args.url)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(2)

    if content is None:
        sys.exit(1)

    print(content)


if __name__ == "__main__":
    main()
