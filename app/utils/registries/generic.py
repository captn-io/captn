#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import re
from datetime import timedelta
from typing import Optional

from packaging.version import Version
from ..common import normalize_version, parse_timestamp

logger = logging.getLogger(__name__)

_last_discovery_error: Optional[str] = None

# Registries rebuild several maintained tags in one batch; a newer tag pushed a few minutes before the running one must not count as older.
OLDER_TAG_TOLERANCE = timedelta(days=1)


def set_last_discovery_error(message: Optional[str]) -> None:
    """Store the most recent tag-discovery failure cause for callers/reports."""
    global _last_discovery_error
    _last_discovery_error = message


def get_last_discovery_error() -> Optional[str]:
    """Return the most recent tag-discovery failure cause, if any."""
    return _last_discovery_error


def clear_last_discovery_error() -> None:
    """Clear any stored tag-discovery failure cause."""
    global _last_discovery_error
    _last_discovery_error = None


def extract_tag_name(tag):
    """
    Extract tag name from a string or dict.

    This function extracts the tag name from various tag representations,
    handling both string and dictionary formats.

    Parameters:
        tag: Tag object (string or dict with 'name' field)

    Returns:
        str: Extracted tag name
    """
    if isinstance(tag, dict):
        return tag.get("name", "")
    return tag


def generate_tag_regex(template):
    """
    Generate a regex pattern from a tag template.

    This function creates a regular expression pattern that matches tags
    following the same format as the template tag, with digits being
    treated as variable parts.

    Parameters:
        template (str): Tag template to generate regex from

    Returns:
        re.Pattern: Compiled regex pattern for matching similar tags
    """
    regex = ""
    last_char_type = None

    logger.debug(f"Generating tag regex for {template}", extra={"indent": 2})

    for i, char in enumerate(template):
        if char.isdigit():
            if last_char_type != "digit":
                regex += r"[0-9]+"
                last_char_type = "digit"
        else:
            regex += re.escape(char)
            last_char_type = "alpha"

    logger.debug(f"-> tag_regex: ^{regex}$", extra={"indent": 2})

    return re.compile(f"^{regex}$")


def filter_image_tags(tags, imageTag):
    """
    Filter image tags based on a template pattern.

    This function filters a list of tags to only include those that match
    the pattern of the provided image tag template.

    Parameters:
        tags (list): List of tag objects to filter
        imageTag (str): Template tag to match against

    Returns:
        list: Filtered list of tags matching the template pattern
    """
    pattern = generate_tag_regex(imageTag)
    logger.debug("Filtering retrieved tags", extra={"indent": 2})
    return [tag for tag in tags if pattern.match(extract_tag_name(tag))]


def sort_tags(tags):
    """
    Sort a list of tags in descending order using normalized version comparison.

    This function sorts tags by first attempting to normalize them as version strings
    using the normalize_version() function from common.py. Tags that can be normalized
    as versions are sorted by their version tuple (major, minor, patch, build).
    Non-version tags fall back to string comparison.

    Parameters:
        tags (list): List of tag objects (dicts with 'name' field) or tag strings

    Returns:
        list: Sorted list of tags in descending order (newest versions first)
    """
    def sort_key(tag):
        tag = extract_tag_name(tag)

        # Use normalize_version to normalize the version string
        normalized_version = normalize_version(tag)

        # If normalize_version returns valid version tuple, use it for sorting
        if normalized_version != (-1, -1, -1, -1):
            return (0, normalized_version)

        # Fallback: string comparison for non-version tags
        return (1, tag.lower())

    return sorted(tags, key=sort_key, reverse=True)  # reverse=True for descending order


def filter_older_tags(tags, imageTag, fallback_created=None):
    """
    Drop tags whose image is older than the running image.

    Parameters:
        tags (list): Tag dicts with 'name' and 'last_updated', newest version first
        imageTag (str): Running tag
        fallback_created (str, optional): Creation timestamp of the running image

    Returns:
        list: Tags without those older than the running image
    """
    reference = None
    for tag in tags:
        if isinstance(tag, dict) and tag.get("name") == imageTag:
            reference = parse_timestamp(tag.get("last_updated"))
            break
    if reference is None:
        reference = parse_timestamp(fallback_created)
    if reference is None:
        logger.debug("No creation date for the running image - tags are ordered by version only", extra={"indent": 2})
        return tags

    cutoff = reference - OLDER_TAG_TOLERANCE
    kept = []
    for tag in tags:
        name = extract_tag_name(tag)
        created = parse_timestamp(tag.get("last_updated")) if isinstance(tag, dict) else None
        if name != imageTag and created is not None and created < cutoff:
            logger.debug(
                f"Ignoring tag '{name}' - image from {created.isoformat()} is older than the running image ({reference.isoformat()})",
                extra={"indent": 2},
            )
            continue
        kept.append(tag)
    return kept


def truncate_tags(tags, imageTag):
    """
    Truncate the list of sorted tags to only include tags from (and including) the given imageTag upward.

    This function filters the tag list to only include tags that are at or above
    the specified image tag in the version hierarchy. Assumes tags are already
    sorted in descending order.

    If the current imageTag is not found in the list, an empty list is returned to
    prevent updates based on an incomplete tag list (e.g. caused by a pagination error).

    Parameters:
        tags (list): List of sorted tags in descending order
        imageTag (str): Tag to truncate from (inclusive)

    Returns:
        list: Truncated list of tags from the specified tag upward, or empty list if imageTag is not found in tags.
    """
    truncated = []
    for tag in tags:
        truncated.append(tag)
        if extract_tag_name(tag) == imageTag:
            return truncated
    logger.warning(
        f"Current tag '{imageTag}' not found in fetched tag list - "
        f"returning empty list to prevent updates based on incomplete data",
        extra={"indent": 2},
    )
    return []
