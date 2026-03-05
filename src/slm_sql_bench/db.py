"""
SQLite database helpers.

This module contains small, focused helpers for:
- connecting to a SQLite DB with safe defaults
- initializing the DB from a seed SQL script
- querying rows in a predictable structure (list[dict])
- extracting schema DDL for prompting (tables/views/indexes)

Design notes:
- SQLite is ideal for reproducible benchmarks: single-file, portable, and fast.
- The "schema DDL" output is used for prompting, not for executing migrations.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable


def connect(db_path: Path) -> sqlite3.Connection:
    """
    Create a SQLite connection with sensible defaults.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        A configured sqlite3.Connection.
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def exec_script(conn: sqlite3.Connection, sql_path: Path) -> None:
    """
    Execute a SQL script file against the provided connection.

    Args:
        conn: SQLite connection.
        sql_path: Path to a .sql file to execute.

    Raises:
        FileNotFoundError: If the seed SQL file does not exist.
    """
    script = sql_path.read_text(encoding="utf-8")
    conn.executescript(script)
    conn.commit()


def query_rows(
    conn: sqlite3.Connection,
    sql: str,
    params: Iterable[Any] | None = None,
) -> list[dict[str, Any]]:
    """
    Execute a SELECT query and return rows as a list of dictionaries.

    Args:
        conn: SQLite connection.
        sql: A SELECT statement.
        params: Optional query parameters.

    Returns:
        A list of rows as dictionaries keyed by column name.
    """
    cursor = conn.cursor()
    cursor.execute(sql, tuple(params) if params else ())
    rows = cursor.fetchall()
    return [dict(row) for row in rows]


def get_schema_ddl(conn: sqlite3.Connection) -> str:
    """
    Return a stable-ish schema description used for prompting.

    This pulls DDL from sqlite_master and orders by object name to keep output
    deterministic across runs.

    Args:
        conn: SQLite connection.

    Returns:
        A string containing DDL statements annotated with object names.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT name, sql
        FROM sqlite_master
        WHERE type IN ('table', 'index', 'view')
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name;
        """
    )
    parts: list[str] = []
    for name, ddl in cursor.fetchall():
        if ddl:
            parts.append(f"-- {name}\n{ddl.strip()};")
    return "\n\n".join(parts).strip()


def get_table_names(conn: sqlite3.Connection) -> tuple[str, ...]:
    """
    Return all user table names (excluding SQLite internal tables).

    Args:
        conn: SQLite connection.

    Returns:
        Sorted tuple of table names.
    """
    rows = conn.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
        "ORDER BY name"
    ).fetchall()
    return tuple(row[0] for row in rows)


def get_schema_columns(conn: sqlite3.Connection) -> str:
    """
    Return an LLM-friendly schema whitelist: Table(col1, col2, ...)

    Uses PRAGMA table_info so we don't try to parse DDL.

    Args:
        conn: SQLite connection.

    Returns:
        Multiline string of table(column, ...) entries.
    """
    tables = get_table_names(conn)
    lines: list[str] = []

    for table_name in tables:
        # PRAGMA does not support parameter binding for identifiers.
        safe_table = table_name.replace("'", "''")
        cols = conn.execute(f"PRAGMA table_info('{safe_table}')").fetchall()
        col_names = [col[1] for col in cols]  # (cid, name, type, notnull, dflt_value, pk)
        lines.append(f"{table_name}({', '.join(col_names)})")

    return "\n".join(lines)
