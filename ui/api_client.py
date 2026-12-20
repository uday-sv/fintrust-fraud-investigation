from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import httpx


@dataclass(frozen=True)
class ApiResult:
    status_code: int
    body: Any

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 300


class FinTrustApiClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: float = 15.0,
        transport: httpx.BaseTransport | None = None,
    ):
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={"X-API-Key": api_key},
            timeout=timeout,
            transport=transport,
        )

    def __enter__(self) -> "FinTrustApiClient":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def request(
        self,
        method: Literal["GET", "POST"],
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> ApiResult:
        try:
            kwargs = {} if timeout is None else {"timeout": timeout}
            response = self._client.request(
                method, path, json=json_body, params=params, **kwargs
            )
        except httpx.TimeoutException:
            return ApiResult(504, {"detail": "Request timed out"})
        except httpx.HTTPError:
            return ApiResult(503, {"detail": "API is unavailable"})
        try:
            body = response.json()
        except ValueError:
            body = {"detail": response.text}
        return ApiResult(response.status_code, body)

    def health(self) -> ApiResult:
        return self.request("GET", "/health")

    def create_case(self, payload: dict[str, Any]) -> ApiResult:
        return self.request("POST", "/cases", json_body=payload)

    def list_cases(self) -> ApiResult:
        return self.request("GET", "/cases")

    def get_case(self, case_id: str) -> ApiResult:
        return self.request("GET", f"/cases/{case_id}")

    def investigate(self, case_id: str, runtime: str) -> ApiResult:
        return self.request(
            "POST",
            f"/cases/{case_id}/investigate",
            params={"runtime": runtime},
            timeout=120.0,
        )

    def report(self, case_id: str) -> ApiResult:
        return self.request("GET", f"/cases/{case_id}/report")

    def case_evidence(self, case_id: str) -> ApiResult:
        return self.request("GET", f"/cases/{case_id}/evidence")

    def review_queue(self) -> ApiResult:
        return self.request("GET", "/review-queue")

    def decide(self, case_id: str, payload: dict[str, Any]) -> ApiResult:
        return self.request(
            "POST", f"/cases/{case_id}/decision", json_body=payload
        )

    def case_audit(self, case_id: str) -> ApiResult:
        return self.request("GET", f"/cases/{case_id}/audit")

    def verify_audit(self) -> ApiResult:
        return self.request("GET", "/audit/verify")
