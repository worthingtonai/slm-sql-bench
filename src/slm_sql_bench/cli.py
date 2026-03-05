"""
Command-line interface for slm-sql-bench.

This module defines the CLI entrypoint used by the installed console script `slm-sql-bench`.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any
import hashlib
import typer

from slm_sql_bench.config import CHINOOK_DB_PATH, DEFAULT_RESULTS_PATH, RunConfig
from slm_sql_bench.db import connect, exec_script, get_schema_columns, get_schema_ddl
from slm_sql_bench.models.stub import StubBackend
from slm_sql_bench.prompts import build_sql_prompt
from slm_sql_bench.runner import default_cases, run_case
from slm_sql_bench.summarize import format_summary, summarize_results

app = typer.Typer(add_completion=False)


def _select_backend(backend_name: str, model: str):
    """Create and return the requested backend instance."""
    if backend_name.lower() == "ollama":
        # Lazy import keeps the CLI usable even when Ollama deps aren't installed.
        # pylint: disable=import-outside-toplevel
        from slm_sql_bench.models.ollama_backend import OllamaBackend

        return OllamaBackend(model=model)

    return StubBackend()


def _maybe_warmup_backend(
    backend,
    backend_name: str,
    warmup: bool,
    schema_ddl: str,
    schema_columns: str,
) -> float:
    """Warm up the backend (if applicable) and return warmup seconds."""
    if not (backend_name.lower() == "ollama" and warmup):
        return 0.0

    warmup_prompt = build_sql_prompt(
        schema_ddl=schema_ddl,
        schema_columns=schema_columns,
        question="Return SELECT 1 AS ok.",
    )

    t0 = time.perf_counter()
    _ = backend.generate_sql(warmup_prompt)
    warmup_seconds = time.perf_counter() - t0
    return warmup_seconds

def _run_cases(
    *,
    backend,
    conn,
    cfg: RunConfig,
    out: Path,
    run_metadata: dict[str, Any],
    schema_ddl: str,
    schema_columns: str,
) -> None:
    """Execute benchmark cases and write JSONL results."""
    cases = default_cases()
    total_cases = len(cases)

    with out.open("w", encoding="utf-8") as file_handle:
        for idx, case in enumerate(cases, start=1):
            case_start = time.perf_counter()

            record = run_case(
                backend=backend,
                conn=conn,
                case=case,
                cfg=cfg,
                schema_ddl=schema_ddl,
                schema_columns=schema_columns,
            )

            record["run"] = run_metadata
            case_duration = time.perf_counter() - case_start

            file_handle.write(json.dumps(record, ensure_ascii=False) + "\n")

            typer.echo(
                f"[{idx}/{total_cases}] "
                f"{case.case_id}: "
                f"{'OK' if record['error'] is None else 'ERR'} "
                f"({case_duration:.1f}s)"
            )


@app.command()
def init_db(db: Path = typer.Option(..., help="Path to SQLite database file")) -> None:
    """
    Initialize the SQLite database from the seed script.

    Args:
        db: Path to the SQLite database file to create/overwrite.
    """
    db.parent.mkdir(parents=True, exist_ok=True)

    conn = connect(db)
    try:
        seed_path = Path("data") / "seed.sql"
        exec_script(conn, seed_path)
    finally:
        conn.close()

    typer.echo(f"Initialized DB at {db}")


@app.command()
def summarize(
    inp: Path = typer.Option(..., exists=True, dir_okay=False, help="Path to results JSONL file."),
) -> None:
    """
    Summarize a benchmark JSONL results file.

    Args:
        inp: Path to a JSONL results file produced by `slm-sql-bench run`.
    """
    run_meta, cases = summarize_results(inp)
    typer.echo(format_summary(run_meta, cases))


@app.command()
# pylint: disable=too-many-arguments,too-many-positional-arguments
def run(
    db: Path = typer.Option(
        CHINOOK_DB_PATH,
        help="Path to SQLite database file.",
    ),
    out: Path = typer.Option(
        DEFAULT_RESULTS_PATH,
        help="Output JSONL file.",
    ),
    max_rows: int = typer.Option(
        200,
        help="Maximum rows to include in preview output.",
    ),
    backend_name: str = typer.Option(
        "stub",
        help="Backend to use: 'stub' or 'ollama'.",
    ),
    model: str = typer.Option(
        "qwen2.5:3b-instruct",
        help="Ollama model name (used when backend is 'ollama').",
    ),
    log_level: str = typer.Option(
        "INFO",
        help="Logging level (DEBUG, INFO, WARNING, ERROR).",
    ),
    warmup: bool = typer.Option(
        True,
        help="Warm up the model before running benchmark cases.",
    ),
) -> None:
    """
    Run the benchmark suite and write JSONL output.

    Args:
        db: Path to the SQLite database file.
        out: Path to the JSONL output file.
        max_rows: Maximum rows included in output preview per case.
        backend_name: Backend identifier ('stub' or 'ollama').
        model: Ollama model name when using the 'ollama' backend.
        log_level: Logging verbosity level.
        warmup: Whether to warm up the model before benchmarking.
    """
    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    cfg = RunConfig(max_rows=max_rows)
    backend = _select_backend(backend_name=backend_name, model=model)

    conn = connect(db)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)

        schema_ddl = get_schema_ddl(conn)
        schema_columns = get_schema_columns(conn)

        warmup_seconds = _maybe_warmup_backend(
            backend=backend,
            backend_name=backend_name,
            warmup=warmup,
            schema_ddl=schema_ddl,
            schema_columns=schema_columns,
        )

        if warmup_seconds > 0.0:
            typer.echo(f"Warmup completed in {warmup_seconds:.1f}s")

        overall_start = time.perf_counter()

        run_metadata: dict[str, Any] = {
            "backend": backend_name,
            "model": model if backend_name.lower() == "ollama" else None,
            "warmup_seconds": warmup_seconds,
            "max_rows": max_rows,
            "schema_ddl_sha256": hashlib.sha256(schema_ddl.encode("utf-8")).hexdigest(),
            "schema_columns_sha256": hashlib.sha256(schema_columns.encode("utf-8")).hexdigest(),
        }

        _run_cases(
            backend=backend,
            conn=conn,
            cfg=cfg,
            out=out,
            run_metadata=run_metadata,
            schema_ddl=schema_ddl,
            schema_columns=schema_columns,
        )

        overall_duration = time.perf_counter() - overall_start
        typer.echo(f"Total run time: {overall_duration:.1f}s")
    finally:
        conn.close()

    typer.echo(f"Wrote results to {out}")
    