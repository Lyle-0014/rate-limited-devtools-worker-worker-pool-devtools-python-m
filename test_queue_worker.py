from queue_worker import BuildJob, decide


def test_release_is_deferred_when_worker_limit_is_full():
    job = BuildJob("r-7", "release", "cli", "deadbeef")
    result = decide(job, active=2, limit=2)
    assert result.status == "deferred"
    assert "capacity" in result.message



def test_client_sends_configured_queue_for_all_operations(monkeypatch):
    from infrai import Client

    calls = []
    client = Client(api_key="test-key", queue="builds")
    monkeypatch.setattr(client, "_request", lambda method, path, payload: calls.append((method, path, payload)) or {})
    client.publish({"job_id": "r-7"})
    client.consume(max_messages=2, visibility_timeout=60)
    client.ack("message-7")
    assert calls == [
        ("POST", "/v1/queue/publish", {"queue": "builds", "payload": {"job_id": "r-7"}}),
        ("POST", "/v1/queue/consume", {"queue": "builds", "max_messages": 2, "visibility_timeout": 60}),
        ("POST", "/v1/queue/ack", {"queue": "builds", "message_id": "message-7"}),
    ]
    monkeypatch.setenv("INFRAI_QUEUE", "configured-builds")
    assert Client(api_key="test-key").queue == "configured-builds"
