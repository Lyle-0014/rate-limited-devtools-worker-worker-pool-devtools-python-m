"""Rate-limited developer-tools worker with a small cutover surface."""
from dataclasses import dataclass
import time
from typing import Any, Callable

import infrai


@dataclass(frozen=True)
class BuildJob:
    job_id: str
    operation: str
    repository: str
    commit: str


@dataclass(frozen=True)
class Diagnostic:
    job_id: str
    status: str
    message: str


def publish_build(job: BuildJob) -> dict[str, Any]:
    """Publish a replay-safe payload; job_id is the client correlation key."""
    return infrai.queue.publish({
        "job_id": job.job_id,
        "operation": job.operation,
        "repository": job.repository,
        "commit": job.commit,
    })


def decide(job: BuildJob, active: int, limit: int) -> Diagnostic:
    if active >= limit:
        return Diagnostic(job.job_id, "deferred", "worker limit reached; retry after capacity returns")
    return Diagnostic(job.job_id, "accepted", f"{job.operation} scheduled for {job.repository}@{job.commit}")


def run_once(handler: Callable[[BuildJob], Diagnostic], limit: int = 2) -> list[Diagnostic]:
    data = infrai.queue.consume(max_messages=limit, visibility_timeout=60)
    messages = data.get("messages") or data.get("items") or []
    results: list[Diagnostic] = []
    for message in messages:
        payload = message.get("payload") or {}
        job = BuildJob(payload["job_id"], payload["operation"], payload["repository"], payload["commit"])
        result = handler(job)
        results.append(result)
        if result.status == "accepted":
            infrai.queue.ack(message["message_id"])
    return results


def main() -> None:
    job = BuildJob("build-42", "release", "tools-api", "abc123")
    print(publish_build(job))
    print(run_once(lambda item: decide(item, active=0, limit=2)))


if __name__ == "__main__":
    main()
