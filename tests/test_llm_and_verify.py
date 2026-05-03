"""Tests for Ollama Helpers & SHA-256 Verification."""

from __future__ import annotations

import hashlib
import unittest
from unittest.mock import patch

from theterminal.config import Settings
from theterminal.llm import LlmError, OllamaService
from theterminal.verify import sha256_hex, verify_document

def make_settings() -> Settings:
    "Build Test Settings for LLM Coverage."
    return Settings(
        archives_api_url = "http://127.0.0.1:8080",
        archives_api_key = "",
        ollama_model = "gemma3:1b",
        top_k = 5,
        api_timeout = 5.0,
        llm_timeout = 30.0,
        show_sources = False,
    )

class VerifyTests(unittest.TestCase):
    def test_sha256_hex_matches_known_digest(self) -> None:
        self.assertEqual(
            sha256_hex(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_verify_document_allows_case_and_whitespace_variation(self) -> None:
        digest = hashlib.sha256(b"verified evidence").hexdigest().upper()
        self.assertTrue(verify_document(f"  {digest}  ", b"verified evidence"))
        self.assertFalse(verify_document(digest, b"changed evidence"))

class LlmTests(unittest.TestCase):
    def test_answer_raises_when_model_returns_empty_content(self) -> None:
        class FakeClient:
            def __init__(self, **kwargs: object) -> None:
                self.kwargs = kwargs
            def chat(self, **kwargs: object) -> dict[str, object]:
                return {"message": {"content": "   "}}
        with patch("theterminal.llm.Client", FakeClient):
            service = OllamaService(make_settings())
            with self.assertRaisesRegex(LlmError, "Empty Response"):
                service.answer("question", ["evidence"])

    def test_list_models_reads_name_variants(self) -> None:
        class FakeClient:
            def __init__(self, **kwargs: object) -> None:
                self.kwargs = kwargs
            def list(self) -> dict[str, object]:
                return {"models": [{"model": "gemma3:1b"}, {"name": "qwen2.5:3b"}]}
        with patch("theterminal.llm.Client", FakeClient):
            service = OllamaService(make_settings())
            self.assertEqual(service.list_models(), ["gemma3:1b", "qwen2.5:3b"])
