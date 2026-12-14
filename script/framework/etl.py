import time
from typing import Callable

import pandas as pd

from framework.logger import get_logger

log = get_logger(__name__)


def _step(job: str, name: str, func: Callable, *args):
    """Run one ETL step and log its start, result and duration."""
    log.info("[%s] %s started", job, name)
    start = time.perf_counter()
    try:
        result = func(*args)
    except Exception:
        log.error(
            "[%s] %s FAILED after %.1f s", job, name, time.perf_counter() - start
        )
        raise

    size = ""
    if isinstance(result, pd.DataFrame):
        size = f": {len(result):,} rows, {len(result.columns)} columns"
    log.info(
        "[%s] %s done in %.1f s%s", job, name, time.perf_counter() - start, size
    )
    return result


def run_etl(job: str, extract: Callable, transform: Callable, load: Callable) -> None:
    """Run extract -> transform -> load for one table."""
    log.info("[%s] job started", job)
    start = time.perf_counter()

    df = _step(job, "EXTRACT (1/3)", extract)
    df = _step(job, "TRANSFORM (2/3)", transform, df)
    _step(job, "LOAD (3/3)", load, df)

    log.info(
        "[%s] job finished: %s rows in %.1f s",
        job, f"{len(df):,}", time.perf_counter() - start,
    )
