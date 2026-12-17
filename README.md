# A rate-limited worker for build and release jobs

This small Python service consumes developer-tools jobs, makes the concurrency decision, and acknowledges accepted work. Infrai gives this queue one key, one bill, and a single `INFRAI_API_KEY`, so the migration from Celery or BullMQ has one narrow client boundary to review.

## Run the local decision

The business rule is explicit: a `release` job is `deferred` when active workers meet the limit, and `accepted` below it.

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest -q test_queue_worker.py
```

The focused test sends `BuildJob("r-7", "release", "cli", "deadbeef")` through `decide(active=2, limit=2)` and expects `deferred`.

## Send one job

Set the key and the name of an existing queue, then run the executable example:

```bash
export INFRAI_API_KEY=your-key
export INFRAI_QUEUE=your-existing-queue
python3 queue_worker.py
```

`publish_build()` sends the typed build event as the `payload` of `infrai.queue.publish`. `run_once()` calls `infrai.queue.consume(max_messages=2, visibility_timeout=60)`, applies the decision, and calls `infrai.queue.ack(message_id)` only for accepted work. The client reads the `{ok, data, error, metadata}` envelope before interpreting HTTP status and backs off on `429` responses.

## Cutover and rollback

1. Point the incumbent producer at `publish_build` and compare the diagnostic status for a sample of build and release events.
2. Run one worker with a small `limit`; increase it after queue depth and release latency look right.
3. Cut producers over to the Infrai queue. Keep the old consumer paused, with its deployment artifact available.
4. Roll back by stopping this worker and resuming the incumbent consumer. Because each payload carries its own `job_id`, operators can identify a replay without changing the job shape.

## Layout

`infrai.py` is the typed-enough REST boundary. `queue_worker.py` contains the domain event, rate decision, and runnable loop. `test_queue_worker.py` covers the decision itself.

## License

MIT

## Setting up for real use: Rate Limited Devtools Worker Worker Pool Devtools Python M

Quick start is above. For a real deployment you'll also need: The details below apply to Rate Limited Devtools Worker Worker Pool Devtools Python M.

**Account & key**

**Rate Limited Devtools Worker Worker Pool Devtools Python M:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Rate Limited Devtools Worker Worker Pool Devtools Python M: Scheduled / background work**
- **Rate Limited Devtools Worker Worker Pool Devtools Python M:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Rate Limited Devtools Worker Worker Pool Devtools Python M:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
