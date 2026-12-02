"""Privacy filters for common credential-shaped strings.

Detection is heuristic and cannot guarantee that all sensitive information is caught.
"""

from __future__ import annotations

import re

_SECRET_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"(?:api[_-]?key|password|secret|access[_-]?token|refresh[_-]?token)\s*[:=]\s*\S+",
        r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b",
        r"\bAKIA[0-9A-Z]{16}\b",
        r"\bsk-[A-Za-z0-9]{20,}\b",
        r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b",
    )
)


def contains_possible_secret(value: str) -> bool:
    """Return true when text matches a common credential pattern."""
    return any(pattern.search(value) for pattern in _SECRET_PATTERNS)


def reject_possible_secret(value: str, *, field: str = "content") -> None:
    """Reject likely credential-shaped content without echoing the matched text."""
    if contains_possible_secret(value):
        raise ValueError(f"Possible credential pattern detected in {field}; not stored.")
