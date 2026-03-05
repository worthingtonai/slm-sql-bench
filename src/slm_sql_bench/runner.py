"""
Benchmark runner: prompt -> model -> validate -> execute -> record.

This module is the "control plane" of the experiment. It ensures:
- the model backend is treated as a pure function
- generated SQL is validated before execution
- results and metrics are recorded even on failures

Design goal: reproducibility over cleverness.
"""

from __future__ import annotations
import logging
from dataclasses import dataclass
from typing import Any

from slm_sql_bench.config import RunConfig
from slm_sql_bench.db import query_rows
from slm_sql_bench.metrics import collect_metrics_end, collect_metrics_start
from slm_sql_bench.models.base import ModelBackend
from slm_sql_bench.prompts import build_sql_prompt
from slm_sql_bench.sql_safety import UnsafeSqlError, validate_select_only

LOGGER = logging.getLogger(__name__)

@dataclass(frozen=True)
class Case:
    """
    One benchmark case.

    Attributes:
        case_id: Stable identifier for the benchmark case.
        question: Natural language question to be answered via SQL.
    """

    case_id: str
    question: str
    sql_candidate: str | None = None

def default_cases() -> list[Case]:
    """
    Return a small fixed workload suite.

    Keep this list stable across runs to compare performance fairly.
    """
    return [
        Case(
            case_id="genre",
            question="List 5 Genre in alphabetical order",
        ),
        Case(
            case_id="number_employees",
            question="How many employees are there",
        ),
        Case(
            case_id="customer_names",
            question="How many customers are named Mark or Luis",
        ),
        Case(
            case_id="top_customers",
            question="Top 3 customers by spending",
        ),
        Case(
            case_id="country_totals",
            question="Total invoice amount by billing country",
        ),
        Case(
            case_id="clasical_playlist",
            question="Playlist that have Clasical in their name",
        ),
        Case(
            case_id="customers_jazz_not_rock",
            question=(
                "List customers (FirstName, LastName) who purchased at least one "
                "track in the 'Jazz' genre."
            ),
        ),
        Case(
            case_id="top_tracks_by_units_sold",
            question="List the top 3 tracks by total units sold",
        ),
        Case(
            case_id="monthly_revenue",
            question=(
                "For each month (YYYY-MM) in invoices, compute total revenue "
                "and return results ordered by month ascending"
            ),
        ),
        Case(
            case_id="largest_playlists",
            question="List the top 3 playlists by number of tracks",
        ),
    ]

def run_case(  # pylint: disable=too-many-arguments
    *,
    backend: ModelBackend,
    conn,
    case: Case,
    cfg: RunConfig,
    schema_ddl: str,
    schema_columns: str,
) -> dict[str, Any]:
    """
    Run a single case and return a JSON-serializable record.
    """
    prompt = build_sql_prompt(
        schema_ddl=schema_ddl,
        schema_columns=schema_columns,
        question=case.question,
    )

    LOGGER.info("case=%s backend=%s", case.case_id, type(backend).__name__)
    LOGGER.debug("schema_ddl_len=%d schema_columns_len=%d", len(schema_ddl), len(schema_columns))
    LOGGER.debug("prompt_head=%r", prompt[:400])

    start_t, proc = collect_metrics_start()

    error: str | None = None
    sql_candidate: str | None = None
    sql: str | None = None
    rows: list[dict[str, Any]] | None = None

    try:
        sql_candidate = backend.generate_sql(prompt)
        LOGGER.debug("sql_candidate=%r", sql_candidate)

        sql = validate_select_only(sql_candidate)
        LOGGER.debug("sql_validated=%r", sql)

        rows = query_rows(conn, sql)
        if len(rows) > cfg.max_rows:
            rows = rows[: cfg.max_rows]
    except UnsafeSqlError as exc:
        error = f"{type(exc).__name__}: {exc}"
        LOGGER.warning("case=%s unsafe_sql=%s", case.case_id, error)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        error = f"{type(exc).__name__}: {exc}"
        LOGGER.exception("case=%s failed", case.case_id)

    metrics = collect_metrics_end(start_t, proc)

    return {
        "case_id": case.case_id,
        "question": case.question,
        "sql": sql,
        "sql_candidate": sql_candidate,
        "error": error,
        "row_count": 0 if rows is None else len(rows),
        "rows_preview": rows,
        "metrics": {
            "wall_ms": metrics.wall_ms,
            "rss_bytes": metrics.rss_bytes,
            "cpu_user_seconds": metrics.cpu_user_seconds,
            "cpu_system_seconds": metrics.cpu_system_seconds,
        },
    }
