"""
Configuration models for the benchmark harness.

We keep run configuration in a small Pydantic model so values are validated and
easy to serialize. This helps maintain reproducibility across benchmark runs.
"""

from __future__ import annotations
from pathlib import Path
from pydantic import BaseModel, Field

class RunConfig(BaseModel):
    """
    Configuration for a benchmark run.

    Attributes:
        max_rows: Maximum number of rows to include in the preview output.
        timeout_seconds: Maximum allowed time per case (reserved for future use).
        seed: Seed used for any randomized components (reserved for future use).
    """

    max_rows: int = Field(default=200, ge=1, le=10_000)
    timeout_seconds: float = Field(default=10.0, gt=0.1, le=600.0)
    seed: int = Field(default=1234, ge=0)

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHINOOK_DB_PATH = PROJECT_ROOT / "data" / "chinook" / "chinook.sqlite"

DEFAULT_RESULTS_PATH = PROJECT_ROOT / "results.jsonl"
