"""Marketplace order handoff with bounce suppression."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable


class InfraiError(RuntimeError):
    """An error returned in the service envelope."""

    def __init__(self, error: Any, status: int):
        self.error = error
        self.status = status
        super().__init__(str(error))


class InfraiClient:
    """Small standard-library client for the two calls used by this example."""

    def __init__(self, key: str | None = None, opener: Callable[..., Any] | None = None):
        self.key = key or os.environ.get("INFRAI_API_KEY")
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required")
        self.opener = opener or urllib.request.urlopen

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            "https://api.infrai.cc" + path,
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {self.key}",
                "Content-Type": "application/json",
                "Idempotency-Key": os.urandom(16).hex(),
            },
        )
        delay = 1.0
        for attempt in range(4):
            try:
                response = self.opener(request)
                status = getattr(response, "status", 200)
                raw = response.read()
                retry_after = None
                headers = getattr(response, "headers", {})
            except urllib.error.HTTPError as exc:
                status = exc.code
                raw = exc.read()
                retry_after = exc.headers.get("Retry-After")
                headers = exc.headers
            envelope = json.loads(raw.decode("utf-8"))
            if not envelope.get("ok"):
                raise InfraiError(envelope.get("error"), status)
            if status == 429 and attempt < 3:
                wait = float(retry_after) if retry_after else delay
                time.sleep(wait)
                delay *= 2
                continue
            return envelope.get("data")
        raise InfraiError({"message": "request retry limit reached"}, status)

    def suppression_check(self, email: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/email/suppression/check/{email}")

    def suppression_add(self, email: str) -> dict[str, Any]:
        return self._request("POST", "/v1/email/suppression/add", {"email": email})

    def send_email(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/email/send",
            {"to": to, "subject": subject, "body": body},
        )


class _Suppression:
    def __init__(self, client: InfraiClient):
        self.client = client

    def check(self, email: str) -> dict[str, Any]:
        return self.client.suppression_check(email)


class _Email:
    def __init__(self, client: InfraiClient):
        self.suppression = _Suppression(client)

    def send(self, to: str, subject: str, body: str) -> dict[str, Any]:
        return self.suppression.client.send_email(to, subject, body)


class _Infrai:
    def __init__(self, client: InfraiClient):
        self.email = _Email(client)


@dataclass(frozen=True)
class SellerAsset:
    seller_id: str
    title: str
    asset_url: str


@dataclass(frozen=True)
class BuyerUpdate:
    email: str
    subject: str
    body: str


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    asset: SellerAsset
    update: BuyerUpdate


@dataclass(frozen=True)
class HandoffResult:
    order_id: str
    status: str
    message_id: str | None = None


def handoff_order(order: OrderHandoff, client: InfraiClient) -> HandoffResult:
    """Apply the suppression decision before sending the buyer update."""
    infrai = _Infrai(client)
    decision = infrai.email.suppression.check(order.update.email)
    if decision.get("suppressed") is True or decision.get("data", {}).get("suppressed") is True:
        return HandoffResult(order.order_id, "buyer_update_suppressed")
    sent = infrai.email.send(order.update.email, order.update.subject, order.update.body)
    return HandoffResult(order.order_id, "buyer_update_sent", sent.get("message_id"))

