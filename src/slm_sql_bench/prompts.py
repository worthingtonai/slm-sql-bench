"""
Prompt templates for the SQL agent.

We keep prompt construction in one place so:
- it's easy to version and diff prompts
- changes are explicit (important for reproducible benchmarks)
- prompting can be unit-tested indirectly by checking produced SQL behavior
"""

from __future__ import annotations

import re
from functools import lru_cache


# Regex to extract table names from SQLite CREATE TABLE statements.
#
# Matches patterns like:
#   CREATE TABLE Artist (...)
#   CREATE TABLE "Artist" (...)
#   CREATE TABLE IF NOT EXISTS Album (...)
#
# Explanation:
#   CREATE\s+TABLE            -> literal "CREATE TABLE" with flexible spacing
#   (?:IF\s+NOT\s+EXISTS\s+)? -> optional "IF NOT EXISTS" clause (non-capturing)
#   ("?)                      -> optional opening double quote (captured as group 1)
#   (\w+)                     -> table name (alphanumeric + underscore)
#   \1                        -> matching closing quote if one was opened
#
# Assumptions:
# - Table names consist of word characters only (\w+).
# - Only double quotes are considered for quoted identifiers.
# - This is sufficient for standard SQLite DDL as returned by
#   `sqlite_master` and avoids full SQL parsing for simplicity.
_TABLE_RE = re.compile(
    r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?("?)(\w+)\1',
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _extract_table_names(schema_ddl: str) -> tuple[str, ...]:
    """
    Extract table names from SQLite DDL.

    This function is cached because the schema does not change during
    a benchmark run. Repeated calls with the same schema string will
    return instantly.

    Args:
        schema_ddl: Schema DDL string extracted from SQLite.

    Returns:
        Sorted tuple of unique table names.
    """
    names = {match.group(2) for match in _TABLE_RE.finditer(schema_ddl)}
    return tuple(sorted(names))


def build_sql_prompt(schema_ddl: str, question: str) -> str:
    """
    Build a prompt that asks for a single safe SQLite SELECT query.

    Args:
        schema_ddl: Schema DDL string extracted from SQLite.
        question: Natural language question.

    Returns:
        A prompt string.
    """
    tables = _extract_table_names(schema_ddl)
    allowed_tables = ", ".join(tables) if tables else "(unknown)"

    return (
        "You are a SQL assistant.\n"
        "Return ONLY a single SQLite SELECT query.\n"
        "Rules:\n"
        "- One statement only\n"
        "- SELECT only (no PRAGMA, no ATTACH/DETACH)\n"
        "- No data modification (no INSERT/UPDATE/DELETE/DROP)\n"
        "- No comments, no explanation\n"
        "- Use ONLY table/column names that appear in the schema\n"
        "- Do NOT pluralize or rename tables; use exact names from the schema\n\n"
        f"Allowed tables (exact names): {allowed_tables}\n\n"
        "Database schema:\n"
        f"{schema_ddl}\n\n"
        "Question:\n"
        f"{question}\n\n"
        "SQL:"
    )
