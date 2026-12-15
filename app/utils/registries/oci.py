#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import logging
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import requests

from ..config import config
from ..interrupt import check_interrupted
from . import generic
from .auth import obtain_oci_auth_headers
from .generic import set_last_discovery_error

logger = logging.getLogger(__name__)

# These registries list tags in push order (oldest first) and only accept an existing tag as `last`. Others are expected to follow the OCI spec (lexical order).
PUSH_ORDER_REGISTRIES = {"ghcr.io", "lscr.io"}
RATE_LIMIT_MAX_WAIT_S = 60
MANIFEST_ACCEPT = (
    "application/vnd.oci.image.index.v1+json,"
    "application/vnd.oci.image.manifest.v1+json,"
    "application/vnd.docker.distribution.manifest.list.v2+json,"
    "application/vnd.docker.distribution.manifest.v2+json"
)


def update_url_with_page_size(url: str, page_size: int = config.ghcr.pageSize) -> str:
    parts = urlparse(url)
    query = parse_qs(parts.query)
    query["n"] = [str(page_size)]
    new_query = urlencode(query, doseq=True)
    return urlunparse(parts._replace(query=new_query))


def _parse_next_url(link_header: str, page_size: int, registry_api_url: str) -> Optional[str]:
    if not link_header:
        return None
    match = re.search(r'<([^>]+)>;\s*rel="next"', link_header)
    if not match:
        return None
    next_url = match.group(1)
    if not next_url.startswith("http"):
        registry_root = registry_api_url.removesuffix("/v2")
        next_url = f"{registry_root}{next_url}"
    return update_url_with_page_size(next_url, page_size)


def _pick_platform_manifest(manifests: List[Dict]) -> Optional[Dict]:
    """Pick a child manifest of an index for the creation date (linux/amd64 preferred, attestations skipped)."""
    candidates = [
        m for m in manifests
        if (m.get("platform") or {}).get("os") not in (None, "unknown")
    ] or manifests
    for m in candidates:
        platform = m.get("platform") or {}
        if platform.get("os") == "linux" and platform.get("architecture") == "amd64":
            return m
    return candidates[0] if candidates else None


def _resolve_created(imageUrl: str, manifest: Dict, headers: Dict[str, str], manifest_headers: Dict[str, str], depth: int = 0) -> Optional[str]:
    """Creation timestamp from annotations, the image config blob or v1 history (follows one index level)."""
    created = (manifest.get("annotations") or {}).get("org.opencontainers.image.created") or manifest.get("created")
    if created:
        return created

    if manifest.get("manifests") and depth == 0:
        child = _pick_platform_manifest(manifest["manifests"])
        if child and child.get("digest"):
            response = requests.get(f"{imageUrl}/manifests/{child['digest']}", headers=manifest_headers, timeout=30)
            if response.ok:
                return _resolve_created(imageUrl, response.json(), headers, manifest_headers, depth + 1)
        return None

    config_digest = (manifest.get("config") or {}).get("digest")
    if config_digest:
        config_response = requests.get(f"{imageUrl}/blobs/{config_digest}", headers=headers, timeout=30)
        if config_response.ok:
            try:
                created = config_response.json().get("created")
            except ValueError:
                created = None
            if created:
                return created

    for entry in manifest.get("history", []):
        try:
            v1 = json.loads(entry.get("v1Compatibility", "{}"))
        except (TypeError, json.JSONDecodeError):
            continue
        if v1.get("created"):
            return v1["created"]
    return None


def fetch_tag_details(imageUrl: str, tags: List[str], headers: Dict[str, str]) -> List[Dict]:
    manifest_headers = {**headers, "Accept": MANIFEST_ACCEPT}

    detailed_tags = []

    for tag in tags:
        url = f"{imageUrl}/manifests/{tag}"

        try:
            response = requests.get(url, headers=manifest_headers, timeout=30)
            response.raise_for_status()
            manifest = response.json()
            media_type = manifest.get("mediaType")
            header_digest = response.headers.get("Docker-Content-Digest")
            created = _resolve_created(imageUrl, manifest, headers, manifest_headers)

            tag_info = {
                "name": tag,
                "last_updated": created,
                "digest": header_digest,
                "media_type": media_type,
            }
        except requests.RequestException as e:
            logger.warning(f"Failed to fetch manifest for tag {tag}: {e}", extra={"indent": 4})
            tag_info = {"name": tag, "last_updated": None, "digest": None}

        detailed_tags.append(tag_info)

    return detailed_tags


class _CrawlError(Exception):
    def __init__(self, cause: str):
        super().__init__(cause)
        self.cause = cause


def _is_enabled(value) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "1")
    return bool(value)


def _registry_host(registry_api_url: str) -> str:
    return urlparse(registry_api_url).netloc.lower()


def _with_last(url: str, last: str) -> str:
    parts = urlparse(url)
    query = parse_qs(parts.query)
    query["last"] = [last]
    return urlunparse(parts._replace(query=urlencode(query, doseq=True)))


def _retry_after_seconds(value: Optional[str], attempt: int) -> float:
    """Wait time for a 429: Retry-After (seconds or HTTP date), else exponential backoff."""
    wait = None
    if value:
        value = value.strip()
        if value.isdigit():
            wait = int(value)
        else:
            try:
                wait = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError):
                wait = None
    if wait is None:
        wait = 5 * (2 ** attempt)
    return max(1.0, min(float(wait), RATE_LIMIT_MAX_WAIT_S))


def _tag_prefix(tag: str) -> Optional[str]:
    """Literal part before the first digit (`v3.1.0` -> `v`), or None for tags without digits."""
    match = re.match(r"^([^0-9]*)[0-9]", tag)
    return match.group(1) if match else None


class _TagCrawler:
    """Paginates an OCI tags/list endpoint with 429 retries and a page budget."""

    def __init__(self, headers: Dict[str, str], page_size: int, registry_api_url: str, max_pages: int):
        self.headers = headers
        self.page_size = page_size
        self.registry_api_url = registry_api_url
        self.max_pages = max_pages
        self.retries = int(config.ghcr.rateLimitRetries or 0)

    def limit_cause(self) -> str:
        return (
            f"Tag crawl incomplete: pageCrawlLimit ({self.max_pages} pages) reached "
            f"before the end of the tag list on {self.registry_api_url}"
        )

    def _get(self, url: str) -> requests.Response:
        attempt = 0
        while True:
            check_interrupted()
            logger.debug(f"Making request to: {url}", extra={"indent": 2})
            try:
                response = requests.get(url, headers=self.headers, timeout=30)
            except requests.RequestException as e:
                raise _CrawlError(f"Error fetching tags from {url}: {e}")

            if response.status_code == 429 and attempt < self.retries:
                wait = _retry_after_seconds(response.headers.get("Retry-After"), attempt)
                attempt += 1
                logger.warning(
                    f"Registry rate limit (HTTP 429) - retry {attempt}/{self.retries} in {wait:.0f}s",
                    extra={"indent": 2},
                )
                time.sleep(wait)
                continue
            if response.status_code == 429:
                raise _CrawlError(f"Registry rate limit exceeded (HTTP 429) while fetching tags from {url}")
            try:
                response.raise_for_status()
            except requests.RequestException as e:
                raise _CrawlError(f"Error fetching tags from {url}: {e}")
            return response

    def crawl(self, url: str, require_sorted: bool = False, stop_after: Optional[str] = None):
        """
        Collect tags starting at url.

        require_sorted: abort with status "unsorted" as soon as the listing is not in
            ascending lexical order (seek and early stop would be unsafe).
        stop_after: with require_sorted, stop once a page ends beyond this bound.

        Returns:
            (tags, status) with status "complete", "limit" or "unsorted"
        """
        tags: List[str] = []
        next_url = url
        pages = 0
        while next_url:
            if pages >= self.max_pages:
                return tags, "limit"
            response = self._get(next_url)
            pages += 1
            try:
                page = response.json().get("tags") or []
            except (ValueError, AttributeError) as e:
                raise _CrawlError(f"Invalid tag list response from {next_url}: {e}")
            if require_sorted and page:
                if page != sorted(page) or (tags and page[0] <= tags[-1]):
                    logger.debug("Tag list is not in lexical order - seek disabled", extra={"indent": 2})
                    return tags, "unsorted"
            tags.extend(page)
            if require_sorted and stop_after is not None and page and page[-1] > stop_after:
                logger.debug(f"Passed '{stop_after}' after {pages} page(s) - stopping crawl early", extra={"indent": 2})
                return tags, "complete"
            next_url = _parse_next_url(response.headers.get("Link", ""), self.page_size, self.registry_api_url)
        return tags, "complete"


def _tag_exists(imageUrl: str, tag: str, headers: Dict[str, str]) -> bool:
    try:
        response = requests.head(
            f"{imageUrl}/manifests/{tag}",
            headers={**headers, "Accept": MANIFEST_ACCEPT},
            timeout=30,
        )
    except requests.RequestException:
        return False
    return response.status_code == 200


def _crawl_push_order(crawler: _TagCrawler, start_url: str, imageUrl: str, imageTag: str) -> Optional[List[str]]:
    """
    Crawl only the tags pushed after the running tag (GHCR-style listings).

    Returns None when the seek is not usable, so the caller falls back to a full crawl.
    """
    tags, status = crawler.crawl(_with_last(start_url, imageTag))
    if status == "limit":
        raise _CrawlError(crawler.limit_cause())
    if not tags and not _tag_exists(imageUrl, imageTag, crawler.headers):
        logger.debug(f"Seek to '{imageTag}' returned nothing and the tag does not exist - full crawl", extra={"indent": 2})
        return None
    logger.debug(f"Seek to '{imageTag}': {len(tags)} newer tag(s) in push order", extra={"indent": 2})
    return [imageTag] + tags


def _crawl_lexical(crawler: _TagCrawler, start_url: str, imageTag: str) -> Optional[List[str]]:
    """
    Crawl only the lexical range that can match the running tag's pattern.

    Matching tags start with the running tag's literal prefix followed by a digit, so
    they sort between prefix + "/" and prefix + ":" (the characters around 0-9).
    Returns None when the registry does not list lexically or the seek missed the
    running tag, so the caller falls back to a full crawl.
    """
    prefix = _tag_prefix(imageTag)
    if prefix is None:
        return None
    tags, status = crawler.crawl(_with_last(start_url, f"{prefix}/"), require_sorted=True, stop_after=f"{prefix}:")
    if status == "limit":
        raise _CrawlError(crawler.limit_cause())
    if status == "unsorted" or imageTag not in tags:
        logger.debug(f"Lexical seek for prefix '{prefix}' not usable - full crawl", extra={"indent": 2})
        return None
    return tags


def get_image_tags(
    imageName: str,
    imageUrl: str,
    imageTagsUrl: str,
    imageTag: str,
    registry_api_url: str,
    max_pages=config.ghcr.pageCrawlLimit,
) -> Optional[List[Any]]:
    """
    Retrieve and process image tags from an OCI Distribution v2 compatible registry.

    Authentication uses the standard Bearer challenge flow (shared for GHCR, GitLab,
    Harbor, ...). See :func:`obtain_oci_auth_headers`.

    Returns:
        list | None: Filtered tag metadata, ``[]`` when discovery completed with no
        relevant tags, or ``None`` when auth/tag fetch aborted (incomplete).
    """
    page_size = int(config.ghcr.pageSize)
    start_url = update_url_with_page_size(imageTagsUrl, page_size)

    headers = obtain_oci_auth_headers(
        registry_api_url=registry_api_url,
        repository_name=imageName,
        probe_url=start_url,
    )
    if headers is None:
        cause = generic.get_last_discovery_error() or (
            f"Failed to authenticate against OCI registry {registry_api_url} "
            f"for repository '{imageName}'"
        )
        logger.error(cause, extra={"indent": 2})
        set_last_discovery_error(cause)
        return None

    if headers:
        logger.debug(f"Using OCI Bearer authentication for {registry_api_url}", extra={"indent": 2})
    else:
        logger.debug(f"Using anonymous access for OCI registry {registry_api_url}", extra={"indent": 2})

    crawler = _TagCrawler(headers, page_size, registry_api_url, int(max_pages))
    try:
        tags = None
        if _is_enabled(config.ghcr.tagSeek) and imageTag:
            if _registry_host(registry_api_url) in PUSH_ORDER_REGISTRIES:
                tags = _crawl_push_order(crawler, start_url, imageUrl, imageTag)
            else:
                tags = _crawl_lexical(crawler, start_url, imageTag)
        if tags is None:
            tags, status = crawler.crawl(start_url)
            if status == "limit":
                raise _CrawlError(crawler.limit_cause())
    except _CrawlError as e:
        logger.error(e.cause, extra={"indent": 2})
        set_last_discovery_error(e.cause)
        return None

    logger.debug(f"tags:\n{json.dumps(tags, indent=4)}", extra={"indent": 2})
    filtered_tags = generic.filter_image_tags(tags, imageTag)
    logger.debug(f"filtered_tags:\n{json.dumps(filtered_tags, indent=4)}", extra={"indent": 2})
    sorted_tags = generic.sort_tags(filtered_tags)
    logger.debug(f"sorted_filtered_tags:\n{json.dumps(sorted_tags, indent=4)}", extra={"indent": 2})
    truncated_tags = generic.truncate_tags(sorted_tags, imageTag)
    logger.debug(f"truncated_tags:\n{json.dumps(truncated_tags, indent=4)}", extra={"indent": 2})
    return fetch_tag_details(imageUrl, truncated_tags, headers)
