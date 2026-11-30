"""Text normalization, similarity scoring, and slugification utilities."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher


def normalize(value: str) -> str:
    """Normalize text to lowercase ASCII words for comparison and slugging.

    Args:
        value: Input string to normalize.

    Returns:
        Normalized lowercase ASCII string with collapsed whitespace.
    """
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def similarity(a: str, b: str) -> float:
    """Compute normalized `SequenceMatcher` similarity ratio between two strings.

    Args:
        a: First string.
        b: Second string.

    Returns:
        Similarity score between `0.0` and `1.0`.
    """
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


def slugify(value: str) -> str:
    """Convert text into a filesystem-safe slug, capped at 80 characters.

    Args:
        value: Input text to slugify.

    Returns:
        Hyphen-separated ASCII slug, or `"song"` if normalization yields empty text.
    """
    slug = normalize(value).replace(" ", "-")
    return slug[:80] or "song"
