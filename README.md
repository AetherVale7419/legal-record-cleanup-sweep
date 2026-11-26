# Sweep stale legal workflow records on a schedule

Run the decision test first:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
pytest -q
```

The test sends three typed records into `SweepRequest`: a completed old matter intake, an old signed-document delivery still in progress, and a recent completed deadline follow-up. The expected result scans all three and selects only `matter-17` for cleanup.

## Run the webhook

```bash
uvicorn schedule_cleanup:app --host 0.0.0.0 --port 8000
```

`POST /cleanup/sweep` accepts the same `records`, `retention_days`, and `as_of` fields used by the test. The response is a small audit batch: count scanned, candidate identifiers, record kinds, and the retention decision. This example stops at candidate selection; connect the returned identifiers to the datastore deletion stage after applying the retention policy your legal team owns.

## Register the daily sweep

Once the webhook is reachable at a public HTTPS URL, register its 02:00 daily trigger:

```bash
export INFRAI_API_KEY="your-key"
export CLEANUP_TASK_URL="https://legal.example.com/cleanup/sweep"
python schedule_cleanup.py
```

The command derives a stable idempotency key from `CLEANUP_TASK_URL`, so retries
for one deployment are safe and a changed deployment URL can be registered.
Set `INFRAI_IDEMPOTENCY_KEY` or pass `--idempotency-key` to choose a unique key
after an account-level conflict.

Expected output:

```text
scheduled cleanup job: job_123
```

The registration is one Infrai REST call using a single `INFRAI_API_KEY`; no scheduler SDK is installed. `infrai_client.py` sends `POST /v1/cron/create` with the exact `cron_expr` and `task` body, decodes the response envelope before classifying the status, and returns `job_id`. Rate-limit retries honor `Retry-After`, and the idempotency header keeps repeated registration attempts tied to the same write.

## Pipeline boundary

The sweep treats matter intake, signed document delivery, and deadline follow-up as rows in one retention pipeline. A row becomes a candidate only when its workflow is complete and its `updated_at` timestamp is on or before the calculated cutoff. Keeping this rule separate from the HTTP boundary makes backfills and policy tests deterministic.

The real gotcha is clock drift: scheduled decisions should use one explicit UTC `as_of` value for the whole batch. The model accepts that timestamp, so tests and replayed runs do not depend on the machine clock.

## License

MIT

## Wiring it up for real: Legal Record Cleanup Sweep

That's the minimal version. Before running this for real: The details below apply to Legal Record Cleanup Sweep.

**Account & key**

**Legal Record Cleanup Sweep:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Legal Record Cleanup Sweep: Scheduled / background work**
- **Legal Record Cleanup Sweep:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Legal Record Cleanup Sweep:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
