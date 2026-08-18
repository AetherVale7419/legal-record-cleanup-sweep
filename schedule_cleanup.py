"""Webhook service and registration command for the legal-record sweep."""

from __future__ import annotations

import argparse
import hashlib
import os

from fastapi import FastAPI, HTTPException

from infrai_client import InfraiClient, InfraiError
from legal_sweep import SweepRequest, SweepResult, select_cleanup_candidates


app = FastAPI(title="Legal record cleanup sweep")


@app.post("/cleanup/sweep", response_model=SweepResult)
def run_sweep(request: SweepRequest) -> SweepResult:
    return select_cleanup_candidates(request)


def default_idempotency_key(task_url: str) -> str:
    task_digest = hashlib.sha256(task_url.encode("utf-8")).hexdigest()[:16]
    return f"legal-record-cleanup-daily-v1-{task_digest}"


def register_schedule(task_url: str, idempotency_key: str | None = None) -> str:
    client = InfraiClient()
    return client.create_cron(
        cron_expr="0 2 * * *",
        task=task_url,
        idempotency_key=idempotency_key or default_idempotency_key(task_url),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Register the daily legal cleanup sweep")
    parser.add_argument(
        "--task-url",
        default=os.environ.get("CLEANUP_TASK_URL"),
        help="Public URL of the /cleanup/sweep webhook",
    )
    parser.add_argument(
        "--idempotency-key",
        default=os.environ.get("INFRAI_IDEMPOTENCY_KEY"),
        help="Override the URL-derived idempotency key",
    )
    args = parser.parse_args()
    if not args.task_url:
        parser.error("set CLEANUP_TASK_URL or pass --task-url")
    try:
        job_id = register_schedule(args.task_url, args.idempotency_key)
    except InfraiError as error:
        client_status = error.status_code if 400 <= error.status_code < 500 else 502
        raise HTTPException(status_code=client_status, detail=error.detail) from error
    print(f"scheduled cleanup job: {job_id}")


if __name__ == "__main__":
    main()
