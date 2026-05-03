"""Tests for theArchives API helpers."""

from __future__ import annotations

import unittest

from theterminal.api import ApiError, ArchivesApi, SearchHit, parse_search_hits
from theterminal.config import Settings

def make_settings() -> Settings:
    "Build Test Settings for API Coverage."
    return Settings(
        archives_api_url = "http://127.0.0.1:8080",
        archives_api_key = "secret-key",
        ollama_model = "gemma3:1b",
        top_k = 3,
        api_timeout = 5.0,
        llm_timeout = 30.0,
        show_sources = False,
    )

class ParseSearchHitsTests(unittest.TestCase):
    def test_accepts_nested_hits_with_chunk_prefixed_ids(self) -> None:
        digest = "a" * 64
        payload = {
            "hits": [
                {
                    "id": f"{digest}_p0003",
                    "score": "0.75",
                    "payload": {"headline": "Example"},
                }
            ]
        }
        hits = parse_search_hits(payload)
        self.assertEqual(
            hits,
            [SearchHit(doc_id = digest, score = 0.75, payload = {"headline": "Example"})],
        )

    def test_skips_items_without_valid_document_ids(self) -> None:
        payload = {
            "matches": [
                {"id": "chunk_1", "payload": {"doc_id": "not-a-sha"}},
                {"id": "chunk_2", "payload": {}},
            ]
        }
        self.assertEqual(parse_search_hits(payload), [])

class ArchivesApiTests(unittest.TestCase):
    def test_query_vectors_rejects_invalid_json(self) -> None:
        api = ArchivesApi(make_settings())
        class FakeResponse:
            def json(self) -> object:
                raise ValueError("bad json")
        api._request = lambda *args, **kwargs: FakeResponse()  # type: ignore[method-assign]
        with self.assertRaisesRegex(ApiError, "Invalid JSON"):
            api.query_vectors("probe", 1)
        api.close()

    def test_query_vectors_rejects_unsupported_schema(self) -> None:
        api = ArchivesApi(make_settings())
        class FakeResponse:
            def json(self) -> object:
                return {"unexpected": "shape"}
        api._request = lambda *args, **kwargs: FakeResponse()  # type: ignore[method-assign]
        with self.assertRaisesRegex(ApiError, "Unsupported Response Schema"):
            api.query_vectors("probe", 1)
        api.close()
