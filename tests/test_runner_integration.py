"""
Integration test for runner with stub backend and seeded DB.
"""

from pathlib import Path

from slm_sql_bench.config import RunConfig
from slm_sql_bench.db import connect, exec_script
from slm_sql_bench.models.stub import StubBackend
from slm_sql_bench.runner import Case, run_case


def test_run_case_ok(tmp_path: Path) -> None:
    """Runner should execute a stubbed query successfully."""
    db_path = tmp_path / "bench.db"
    conn = connect(db_path)
    try:
        exec_script(conn, Path("data") / "seed.sql")
        cfg = RunConfig(max_rows=50)
        backend = StubBackend()
        case = Case(case_id="country_totals", question="Total orders by country")
        record = run_case(backend=backend, conn=conn, case=case, cfg=cfg)

        assert record["error"] is None
        assert record["row_count"] >= 1
        assert "metrics" in record
        assert record["metrics"]["wall_ms"] >= 0.0
    finally:
        conn.close()
