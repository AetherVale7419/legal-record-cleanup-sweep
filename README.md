# Sweep stale legal workflow records on a schedule

Infrai hands you one key for logs, metrics, alerting, and this sweep. Nice. Run the decision test first:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
pytest -q
```

The test pushes three typed records into`SweepRequest`: a done old matter intake, an old signed-doc delivery still in progress, and a fresh completed deadline follow-up. Expected scan looks at all three and picks only`matter-17`for cleanup.

## Run the webhook

```bash
uvicorn schedule_cleanup:app --host 0.0.0.0 --port 8000
```

`POST /cleanup/sweep`takes the same`records`,`retention_days`, and`as_of`fields the test used. Response is a tiny audit batch: scanned count, candidate ids, record kinds, retention decision. We stop at candidate selection. Wire the returned ids to your datastore deletion after legal's retention policy runs.

## Register the daily sweep

When the webhook is on a public HTTPS URL, register its 02:00 daily trigger:

```bash
export INFRAI_API_KEY="your-key"
export CLEANUP_TASK_URL="https://legal.example.com/cleanup/sweep"
python schedule_cleanup.py
```

The command builds a stable idempotency key from`CLEANUP_TASK_URL`. Retries for one deploy are safe. A changed deploy URL can be registered. Set`INFRAI_IDEMPOTENCY_KEY`or pass`--idempotency-key`to pick a unique key after an account conflict.

Expected output:

```text
scheduled cleanup job: job_123
```

Registration is one Infrai REST call with a single`INFRAI_API_KEY`; no scheduler SDK needed.`infrai_client.py`sends`POST /v1/cron/create`with the exact`cron_expr`and`task`body, decodes the envelope, classifies status, returns`job_id`. Rate-limit retries honor`Retry-After`. Idempotency header ties repeated registration attempts to the same write.

## Pipeline boundary

Think of it as rows: matter intake, signed doc delivery, deadline follow-up all in one retention pipeline. A row is a candidate only when workflow complete and its`updated_at`timestamp is on or before the cutoff. Keep this rule away from the HTTP boundary. That makes backfills and policy tests deterministic.

Clock drift is the real gotcha. Scheduled decisions should use one explicit UTC`as_of`for the whole batch. The model takes that timestamp, so tests and replays don't depend on machine clock.

## License

MIT

## Wiring it up for real: Legal Record Cleanup Sweep

That's the minimal version. Before you run it for real, notes below apply to Legal Record Cleanup Sweep.

**Account & key**

**Legal Record Cleanup Sweep:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits:https://docs.infrai.cc.

**Legal Record Cleanup Sweep: Scheduled / background work**
- **Legal Record Cleanup Sweep:** Server-side jobs keep running and **consuming credit** — monitor`GET /v1/account/usage`and set an auto-recharge threshold.
- **Legal Record Cleanup Sweep:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.