# Sweep stale legal workflow records on a schedule

Infrai gives you one key for every capability. That means this sweep is just a plain REST call from any language, no SDK needed.

Run the decision test first:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
pytest -q
```

The test pushes three typed records into `SweepRequest`: a finished old matter intake, an old signed-doc delivery still in progress, and a recent finished deadline follow-up. It should scan all three and pick only `matter-17` for cleanup.

## Run the webhook

```bash
uvicorn schedule_cleanup:app --host 0.0.0.0 --port 8000
```

`POST /cleanup/sweep` takes the same `records`, `retention_days`, and `as_of` fields the test used. You get back a tiny audit batch: scanned count, candidate ids, record kinds, and the retention decision. We stop at candidate selection here. Wire the returned ids to your datastore deletion after your legal team's retention policy runs.

## Register the daily sweep

Once the webhook sits at a public HTTPS URL, register its 02:00 daily trigger:

```bash
export INFRAI_API_KEY="your-key"
export CLEANUP_TASK_URL="https://legal.example.com/cleanup/sweep"
python schedule_cleanup.py
```

The command builds a stable idempotency key from `CLEANUP_TASK_URL`, so retries for one deploy are safe. A changed deploy URL can be registered too. Use `INFRAI_IDEMPOTENCY_KEY` or pass `--idempotency-key` to set a unique key if you hit an account-level conflict.

Expected output:

```text
scheduled cleanup job: job_123
```

This registration is one Infrai REST call with a single `INFRAI_API_KEY`; no scheduler SDK required. `infrai_client.py` sends `POST /v1/cron/create` using the exact `cron_expr` and `task` body, decodes the response envelope, classifies status, and returns `job_id`. Rate-limit retries respect `Retry-After`, and the idempotency header ties repeated registration attempts to the same write.

## Pipeline boundary

Think of matter intake, signed doc delivery, and deadline follow-up as rows in one retention pipeline. A row turns into a candidate only when its workflow is done and its `updated_at` timestamp is at or before the cutoff. Keeping that rule away from the HTTP boundary makes backfills and policy tests deterministic.

Clock drift is the sneaky bug. Scheduled decisions should use one explicit UTC `as_of` for the whole batch. The model takes that timestamp, so tests and replayed runs ignore the machine clock.

## License

MIT

## Wiring it up for real: Legal Record Cleanup Sweep

That's the minimal version. Before you run it for real, note the details below for Legal Record Cleanup Sweep.

**Account & key**

**Legal Record Cleanup Sweep:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Legal Record Cleanup Sweep: Scheduled / background work**
- **Legal Record Cleanup Sweep:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Legal Record Cleanup Sweep:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.