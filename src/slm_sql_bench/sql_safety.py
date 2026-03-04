"""
SQL safety validation.

This module ensures that generated SQL is:
- SELECT-only
- single statement
- free of destructive or schema-altering keywords

This keeps the benchmark deterministic and prevents accidental data mutation.
"""

from __future__ import annotations

import re


_SELECT_ONLY = re.compile(r"^\s*select\b", re.IGNORECASE)

_FORBIDDEN = re.compile(
    r"\b(drop|delete|update|insert|alter|create|attach|detach|pragma|vacuum|reindex)\b",
    re.IGNORECASE,
)


class UnsafeSqlError(ValueError):
    """
    Raised when SQL fails safety validation.
    """


def validate_select_only(sql: str) -> str:
    """
    Validate that SQL is a single, safe SELECT statement.

    Args:
        sql: SQL string to validate.

    Returns:
        Normalized SQL string.

    Raises:
        UnsafeSqlError: If SQL is unsafe.
    """
    normalized = sql.strip().rstrip(";").strip()

    if not normalized:
        raise UnsafeSqlError("Empty SQL.")

    if not _SELECT_ONLY.match(normalized):
        raise UnsafeSqlError("Only SELECT statements are allowed.")

    if _FORBIDDEN.search(normalized):
        raise UnsafeSqlError("Forbidden keyword detected.")

    if ";" in normalized:
        raise UnsafeSqlError("Multiple statements are not allowed.")

    return normalized
