"""
Utilities to summarize benchmark JSONL results.

This module reads the JSONL output produced by `slm-sql-bench run` and prints a
simple text summary suitable for quick comparisons across environments.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median
from typing import Any, Iterable


@dataclass(frozen=True)
class CaseSummary:
    """Summary stats for a single benchmark case."""

    case_id: str
    wall_seconds: float
    error: str | None


def _read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    """Yield parsed JSON objects from a JSONL file."""
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                yield json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_no} in {path}") from exc


def summarize_results(path: Path) -> tuple[dict[str, Any], list[CaseSummary]]:
    """
    Read results JSONL and compute run metadata and per-case summaries.

    Args:
        path: Path to a JSONL results file.

    Returns:
        A tuple of (run_metadata, case_summaries).
    """
    records = list(_read_jsonl(path))
    if not records:
        raise ValueError(f"No records found in {path}")

    run_meta = dict(records[0].get("run", {}))
    summaries: list[CaseSummary] = []

    for rec in records:
        metrics = rec.get("metrics", {}) or {}
        wall_ms = float(metrics.get("wall_ms", 0.0))
        summaries.append(
            CaseSummary(
                case_id=str(rec.get("case_id", "")),
                wall_seconds=wall_ms / 1000.0,
                error=rec.get("error"),
            )
        )

    return run_meta, summaries


def format_summary(run_meta: dict[str, Any], cases: list[CaseSummary]) -> str:
    """
    Render a human-readable summary.

    Args:
        run_meta: Run metadata dictionary.
        cases: List of case summaries.

    Returns:
        A formatted multi-line string.
    """
    backend = run_meta.get("backend", "unknown")
    model = run_meta.get("model", None)
    warmup_seconds = run_meta.get("warmup_seconds", None)

    lines: list[str] = []
    lines.append(f"backend: {backend}")
    if model:
        lines.append(f"model:   {model}")
    if warmup_seconds is not None:
        lines.append(f"warmup:  {float(warmup_seconds):.1f}s")
    lines.append("")

    header = f"{'case_id':30} {'sec':>8} {'status':>8}"
    lines.append(header)
    lines.append("-" * len(header))

    wall_times = [c.wall_seconds for c in cases]
    for c in cases:
        status = "OK" if c.error is None else "ERR"
        lines.append(f"{c.case_id:30} {c.wall_seconds:8.1f} {status:>8}")

    lines.append("")
    lines.append(f"cases:   {len(cases)}")
    lines.append(f"total:   {sum(wall_times):.1f}s")
    lines.append(f"mean:    {mean(wall_times):.1f}s")
    lines.append(f"median:  {median(wall_times):.1f}s")

    err_count = sum(1 for c in cases if c.error is not None)
    if err_count:
        lines.append(f"errors:  {err_count}")

    return "\n".join(lines)
