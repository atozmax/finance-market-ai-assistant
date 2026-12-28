"""Register in-process cron jobs, similar to node-cron.

Run:
    uv run python src/cronjobs/register.py
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from ingestion.crawler import crawl_and_store
from utils.times import get_now_timestamp_string

TIMEZONE = "Asia/Tehran"
DEFAULT_CRAWL_CRON = "*/1 * * * *"


def crawl_job() -> None:
    print(f"{get_now_timestamp_string()} - starting crawl_sources")
    crawl_and_store()


def register_job(
    scheduler: BlockingScheduler,
    func: Callable[..., Any],
    cron_expr: str,
    job_id: str,
) -> None:
    scheduler.add_job(
        func,
        CronTrigger.from_crontab(cron_expr, timezone=TIMEZONE),
        id=job_id,
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )


def register_jobs() -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone=TIMEZONE)
    register_job(
        scheduler,
        crawl_job,
        DEFAULT_CRAWL_CRON,
        job_id="crawl_sources",
    )
    return scheduler


def main() -> None:
    scheduler = register_jobs()
    print("Registered jobs:")
    for job in scheduler.get_jobs():
        print(f"- {job.id}: {job.trigger}")
    scheduler.start()


if __name__ == "__main__":
    main()
