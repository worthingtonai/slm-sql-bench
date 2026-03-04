"""
Resource and performance metrics collection.

This module collects lightweight, local metrics that are:
- reproducible
- container-friendly
- cheap to measure per test case

Current metrics:
- wall-clock time (ms)
- process RSS memory (bytes)
- process CPU user/system time (seconds)

GPU metrics are intentionally out-of-scope here and should be collected externally
(e.g., nvidia-smi) or added later via an optional collector.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass

import psutil


@dataclass(frozen=True)
class Metrics:
    """
    Collected metrics for a single case run.

    Attributes:
        wall_ms: Wall-clock time in milliseconds for the measured region.
        rss_bytes: Resident Set Size (RSS) of the current process.
        cpu_user_seconds: CPU user time used by the current process.
        cpu_system_seconds: CPU system time used by the current process.
    """

    wall_ms: float
    rss_bytes: int
    cpu_user_seconds: float
    cpu_system_seconds: float


def collect_metrics_start() -> tuple[float, psutil.Process]:
    """
    Start a metrics measurement.

    Returns:
        A tuple of (start_time, process_handle).
    """
    return time.perf_counter(), psutil.Process(os.getpid())


def collect_metrics_end(start_t: float, proc: psutil.Process) -> Metrics:
    """
    Finish a metrics measurement.

    Args:
        start_t: Start time returned by collect_metrics_start().
        proc: Process handle returned by collect_metrics_start().

    Returns:
        A Metrics instance.
    """
    end_t = time.perf_counter()
    mem = proc.memory_info()
    cpu = proc.cpu_times()
    return Metrics(
        wall_ms=(end_t - start_t) * 1000.0,
        rss_bytes=int(mem.rss),
        cpu_user_seconds=float(cpu.user),
        cpu_system_seconds=float(cpu.system),
    )
