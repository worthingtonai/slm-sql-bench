"""
Prompt templates for the SQL agent.

We keep prompt construction in one place so:
- it's easy to version and diff prompts
- changes are explicit (important for reproducible benchmarks)
- prompting can be unit-tested indirectly by checking produced SQL behavior
"""

from __future__ import annotations


_SQLITE_STRICT_RULES = """\
You are a SQLite SQL generator.
Return ONLY a single SQLite SELECT query.

STRICT RULES (follow exactly):
- Use SQLite syntax only.
- Do NOT use TOP; use LIMIT for row limits.
- One statement only.
- SELECT only (no PRAGMA, no ATTACH/DETACH).
- No data modification (no INSERT/UPDATE/DELETE/DROP).
- No comments, no explanation, no markdown, no backticks.
- Use only columns from the whitelist AND only on the tables they belong to (don’t use a column on the wrong table alias).
- Do NOT guess column names. If a column is not listed, you may not use it.
- Do NOT pluralize or rename tables; use exact names from the schema.
- Prefer explicit JOIN ... ON ... using matching key columns.
- If you cannot answer without guessing columns, return exactly:
  SELECT NULL WHERE 1=0;
- If the query does not already include LIMIT, add LIMIT 5.
"""

def build_sql_prompt(*, schema_ddl: str, schema_columns: str, question: str) -> str:
    """
    Build a prompt that asks for a single safe SQLite SELECT query.

    Args:
        schema_ddl: Schema DDL string extracted from SQLite.
        schema_columns: Compact schema whitelist, e.g.:
            Artist(ArtistId, Name)
            Album(AlbumId, Title, ArtistId)
        question: Natural language question.

    Returns:
        A prompt string.
    """
    question_clean = question.strip()
    schema_columns_clean = schema_columns.strip()
    schema_ddl_clean = schema_ddl.strip()

    return (
        f"{_SQLITE_STRICT_RULES}\n\n"
        "SCHEMA WHITELIST (tables and columns):\n"
        f"{schema_columns_clean}\n\n"
        "FULL SCHEMA DDL (reference only):\n"
        f"{schema_ddl_clean}\n\n"
        "Question:\n"
        f"{question_clean}\n\n"
        "SQL:\n"
    )
