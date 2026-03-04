"""
Unit tests for SQL safety validation.
"""

import pytest

from slm_sql_bench.sql_safety import UnsafeSqlError, validate_select_only


def test_allows_simple_select() -> None:
    """SELECT is allowed."""
    assert validate_select_only("SELECT 1") == "SELECT 1"


@pytest.mark.parametrize("sql", ["DROP TABLE x", "DELETE FROM t", "PRAGMA table_info(t)"])
def test_rejects_forbidden(sql: str) -> None:
    """Forbidden SQL should be rejected."""
    with pytest.raises(UnsafeSqlError):
        validate_select_only(sql)
