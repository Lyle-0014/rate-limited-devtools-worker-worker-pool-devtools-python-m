import os
import time
from types import SimpleNamespace
from typing import Any

import requests


BASE_URL = "https://api.infrai.cc"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class Client:
    def __init__(self, api_key: str | None = None, queue: str | None = None):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.queue = queue or os.environ["INFRAI_QUEUE"]

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        for attempt in range(4):
            response = requests.request(
                method=method,
                url=f"{BASE_URL}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30,
            )
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "REQUEST_FAILED"), error, response.status_code)
            if response.status_code >= 500:
                raise InfraiError("SERVER_ERROR", {}, response.status_code)
            return envelope.get("data") or {}
        raise InfraiError("RATE_LIMITED", {}, 429)

    def publish(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/v1/queue/publish", {"queue": self.queue, "payload": payload})

    def consume(self, max_messages: int, visibility_timeout: int) -> dict[str, Any]:
        return self._request("POST", "/v1/queue/consume", {
            "queue": self.queue,
            "max_messages": max_messages,
            "visibility_timeout": visibility_timeout,
        })

    def ack(self, message_id: str) -> dict[str, Any]:
        return self._request("POST", "/v1/queue/ack", {"queue": self.queue, "message_id": message_id})


def _publish(payload: dict[str, Any]) -> dict[str, Any]:
    return Client().publish(payload)


def _consume(max_messages: int, visibility_timeout: int) -> dict[str, Any]:
    return Client().consume(max_messages, visibility_timeout)


def _ack(message_id: str) -> dict[str, Any]:
    return Client().ack(message_id)


queue = SimpleNamespace(publish=_publish, consume=_consume, ack=_ack)
