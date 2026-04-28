"""HTTP Client Helpers for theArchives."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

import httpx

from theterminal.config import Settings

_DOC_ID_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")

class ApiError(RuntimeError):
    "Raised when theArchives Cannot be Reached OR Returns an Invalid Response."
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code

@dataclass(frozen = True, slots = True)
class SearchHit:
    "Normalizing Vector Search Hits."
    doc_id: str
    score: float | None
    payload: dict[str, Any]

def _extract_hits(payload: Any) -> list[dict[str, Any]]:
    "Pulling Candidate Result Items from Variant Vector-Search Response Shapes."
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []
    for key in ("hits", "results", "items", "matches", "points", "data"):
        value = payload.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    if "payload" in payload or "doc_id" in payload or "document_id" in payload:
        return [payload]
    return []

def _is_supported_search_payload(payload: Any) -> bool:
    "Return Whether the Payload lools like a Supported Vector-Search Response."
    if isinstance(payload, list):
        return True
    if not isinstance(payload, dict):
        return False
    for key in ("hits", "results", "items", "matches", "points", "data"):
        if isinstance(payload.get(key), list):
            return True
    return any(key in payload for key in ("payload", "doc_id", "document_id"))

def _extract_doc_id(item: dict[str, Any], payload: dict[str, Any]) -> str | None:
    "Finding the Doc Hash in a Search Hit without Trusting Chunk IDs."
    candidates = (
        payload.get("doc_id"),
        payload.get("document_id"),
        item.get("doc_id"),
        item.get("document_id"),
        payload.get("id"),
        item.get("id"),
    )
    for candidate in candidates:
        if isinstance(candidate, str):
            value = candidate.strip()
            if _DOC_ID_PATTERN.fullmatch(value):
                return value
            point_prefix, _, _ = value.partition("_")
            if _DOC_ID_PATTERN.fullmatch(point_prefix):
                return point_prefix
    return None

def _parse_score(value: Any) -> float | None:
    "Converting Score Values to Floats when Possible."
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def parse_search_hits(payload: Any) -> list[SearchHit]:
    "Normalizing Backend Vector-Search Responses into SearchHit Objects."

    hits: list[SearchHit] = []
    for item in _extract_hits(payload):
        nested_payload = item.get("payload")
        hit_payload = nested_payload if isinstance(nested_payload, dict) else {}
        doc_id = _extract_doc_id(item, hit_payload)
        if doc_id is None:
            continue
        hits.append(
            SearchHit(
                doc_id = doc_id,
                score = _parse_score(item.get("score")),
                payload = hit_payload,
            )
        )
    return hits

class ArchivesApi:
    "Thin Sync HTTP Client for theArchives."
    def __init__(self, settings: Settings) -> None:
        self._base_url = settings.archives_api_url.rstrip("/")
        self._client = httpx.Client(
            base_url = self._base_url,
            timeout = settings.api_timeout,
            headers = self._build_headers(settings.archives_api_key),
        )

    @staticmethod
    def _build_headers(api_key: str) -> dict[str, str]:
        "Build Request Headers, including Auth when COnfig'd."
        headers = {"Accept": "application/json"}
        if api_key:
            headers["X-Librarian-Key"] = api_key
        return headers

    @staticmethod
    def _extract_error_detail(response: httpx.Response) -> str:
        "Extracting a Short, Human-Readable Error Detail from HTTP Response."
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if isinstance(payload, dict):
            detail = payload.get("detail")
            if isinstance(detail, str) and detail.strip():
                return detail.strip()
        return response.text.strip().replace("\n", " ")

    def __enter__(self) -> "ArchivesApi":
        "Entering a Context-Managed Client Session."
        return self

    def __exit__(self, *_: object) -> None:
        "Closing Underlying HTTP Client."
        self.close()

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        "Send an HTTP Request & Translate Failures into Readable Errors."
        try:
            response = self._client.request(method, path, params = params, headers = headers)
        except httpx.RequestError as exc:
            raise ApiError(
                f"Could not reach theArchives at {self._base_url}. {exc}",
                status_code = None,
            ) from exc
        if response.is_error:
            detail = self._extract_error_detail(response)
            if len(detail) > 200:
                detail = f"{detail[:197]}..."
            if detail:
                raise ApiError(
                    f"theArchives Returned HTTP {response.status_code}: {detail}",
                    status_code = response.status_code,
                )
            raise ApiError(
                f"theArchives Returned HTTP {response.status_code}.",
                status_code = response.status_code,
            )
        return response

    def get_health(self) -> dict[str, Any]:
        "Fetching Backend /health Endpoint."
        response = self._request("GET", "/health")
        try:
            payload = response.json()
        except ValueError:
            return {"detail": response.text.strip() or "Health Endpoint Returned no JSON."}
        if isinstance(payload, dict):
            return payload
        return {"detail": str(payload)}

    def query_vectors(self, query: str, limit: int) -> list[SearchHit]:
        "Querying Vector-Search Endpoint & Result Normalization."
        response = self._request(
            "GET",
            "/vectors/query",
            params = {"q": query, "limit": limit},
        )
        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError("theArchives returned Invalid JSON for /vectors/query.") from exc
        if not _is_supported_search_payload(payload):
            raise ApiError("theArchives returned an Unsupported Response Schema for /vectors/query.")
        return parse_search_hits(payload)

    def get_raw_article(self, doc_id: str) -> bytes:
        "Fetching Raw Article Bytes for a Verified Doc ID."
        response = self._request(
            "GET",
            f"/raw/{doc_id}",
            headers = {
                "Accept": "application/octet-stream, text/plain;q=0.9, application/json;q=0.5"
            },
        )
        return response.content
