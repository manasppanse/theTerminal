"""Tests for theTerminal CLI Commands."""

from __future__ import annotations

import hashlib
import unittest
from unittest.mock import patch

import typer

from theterminal.api import ApiError, SearchHit
from theterminal.commands.ask import ask_command
from theterminal.commands.doctor import doctor_command
from theterminal.config import Settings
from theterminal.llm import LlmError

def make_settings(*, show_sources: bool = False) -> Settings:
    "Build Test Settings for Command Coverage."
    return Settings(
        archives_api_url = "http://127.0.0.1:8080",
        archives_api_key = "secret-key",
        ollama_model = "gemma3:1b",
        top_k = 5,
        api_timeout = 5.0,
        llm_timeout = 30.0,
        show_sources = show_sources,
    )

class FakeArchivesApi:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
    def __enter__(self) -> FakeArchivesApi:
        return self
    def __exit__(self, *_: object) -> None:
        return None
    def query_vectors(self, query: str, limit: int) -> list[SearchHit]:
        self.query = (query, limit)
        return self.hits
    def get_raw_article(self, doc_id: str) -> bytes:
        return self.documents[doc_id]
    def get_health(self) -> dict[str, object]:
        return self.health_payload

class AskCommandTests(unittest.TestCase):
    def test_happy_path_deduplicates_documents_and_shows_sources(self) -> None:
        digest_one = hashlib.sha256(b"First Verified Document").hexdigest()
        digest_two = hashlib.sha256(b"Second Verified Document").hexdigest()
        fake_api = FakeArchivesApi(make_settings(show_sources = True))
        fake_api.hits = [
            SearchHit(doc_id = digest_one, score = 0.9, payload = {}),
            SearchHit(doc_id = digest_one, score = 0.8, payload = {}),
            SearchHit(doc_id = digest_two, score = 0.7, payload = {}),
        ]
        fake_api.documents = {
            digest_one: b"First Verified Document",
            digest_two: b"Second Verified Document",
        }
        class FakeOllama:
            def __init__(self, settings: Settings) -> None:
                self.settings = settings
            def answer(self, query: str, evidence_blocks: list[str]) -> str:
                self.query = query
                self.evidence_blocks = evidence_blocks
                return "Verified answer"
        rendered: dict[str, object] = {}
        def capture_render(query: str, answer: str, sources: list[str]) -> None:
            rendered["query"] = query
            rendered["answer"] = answer
            rendered["sources"] = sources
        with (
            patch("theterminal.commands.ask.get_settings", return_value = make_settings(show_sources = True)),
            patch("theterminal.commands.ask.ArchivesApi", return_value = fake_api),
            patch("theterminal.commands.ask.OllamaService", FakeOllama),
            patch("theterminal.commands.ask.render_query_answer", side_effect = capture_render),
        ):
            ask_command("  summarize this  ")
        self.assertEqual(rendered["query"], "summarize this")
        self.assertEqual(rendered["answer"], "Verified answer")
        self.assertEqual(rendered["sources"], [digest_one, digest_two])

    def test_tamper_stops_before_llm_call(self) -> None:
        digest = hashlib.sha256(b"expected bytes").hexdigest()
        fake_api = FakeArchivesApi(make_settings())
        fake_api.hits = [SearchHit(doc_id = digest, score = 1.0, payload = {})]
        fake_api.documents = {digest: b"tampered bytes"}
        with (
            patch("theterminal.commands.ask.get_settings", return_value = make_settings()),
            patch("theterminal.commands.ask.ArchivesApi", return_value = fake_api),
            patch("theterminal.commands.ask.render_tamper_alert") as tamper_alert,
            patch("theterminal.commands.ask.OllamaService") as ollama_service,
        ):
            with self.assertRaises(typer.Exit) as exc_info:
                ask_command("detect tampering")
        self.assertEqual(exc_info.exception.exit_code, 1)
        tamper_alert.assert_called_once_with(digest)
        ollama_service.assert_not_called()

    def test_api_errors_are_rendered_as_cli_failures(self) -> None:
        fake_api = FakeArchivesApi(make_settings())
        def raise_api_error(query: str, limit: int) -> list[SearchHit]:
            raise ApiError("backend unavailable")
        fake_api.query_vectors = raise_api_error  # type: ignore[method-assign]
        with (
            patch("theterminal.commands.ask.get_settings", return_value = make_settings()),
            patch("theterminal.commands.ask.ArchivesApi", return_value = fake_api),
            patch("theterminal.commands.ask.render_error") as render_error,
        ):
            with self.assertRaises(typer.Exit) as exc_info:
                ask_command("hello")
        self.assertEqual(exc_info.exception.exit_code, 1)
        render_error.assert_called_once()

class DoctorCommandTests(unittest.TestCase):
    def test_successful_diagnostics_render_all_passes(self) -> None:
        fake_api = FakeArchivesApi(make_settings())
        fake_api.health_payload = {"status": "ok"}
        fake_api.hits = []
        class FakeOllama:
            def __init__(self, settings: Settings) -> None:
                self.settings = settings
            def list_models(self) -> list[str]:
                return ["gemma3:1b", "other-model"]
        captured: dict[str, object] = {}
        def capture_table(results: list[tuple[str, bool, str]]) -> None:
            captured["results"] = results
        with (
            patch("theterminal.commands.doctor.get_settings", return_value = make_settings()),
            patch("theterminal.commands.doctor.ArchivesApi", return_value = fake_api),
            patch("theterminal.commands.doctor.OllamaService", FakeOllama),
            patch("theterminal.commands.doctor.render_doctor_table", side_effect = capture_table),
        ):
            doctor_command()
        results = captured["results"]
        self.assertIsInstance(results, list)
        self.assertTrue(all(passed for _, passed, _ in results))

    def test_unauthorized_backend_marks_auth_failed(self) -> None:
        fake_api = FakeArchivesApi(make_settings())
        def raise_auth_error() -> dict[str, object]:
            raise ApiError("unauthorized", status_code = 401)
        fake_api.get_health = raise_auth_error  # type: ignore[method-assign]
        class FakeOllama:
            def __init__(self, settings: Settings) -> None:
                self.settings = settings
            def list_models(self) -> list[str]:
                return ["gemma3:1b"]
        captured: dict[str, object] = {}
        def capture_table(results: list[tuple[str, bool, str]]) -> None:
            captured["results"] = results
        with (
            patch("theterminal.commands.doctor.get_settings", return_value = make_settings()),
            patch("theterminal.commands.doctor.ArchivesApi", return_value = fake_api),
            patch("theterminal.commands.doctor.OllamaService", FakeOllama),
            patch("theterminal.commands.doctor.render_doctor_table", side_effect = capture_table),
        ):
            with self.assertRaises(typer.Exit) as exc_info:
                doctor_command()
        self.assertEqual(exc_info.exception.exit_code, 1)
        rows = {name: (passed, detail) for name, passed, detail in captured["results"]}
        self.assertEqual(rows["API Reachable"][0], True)
        self.assertEqual(rows["API Auth"][0], False)

    def test_ollama_failure_surfaces_in_diagnostics(self) -> None:
        fake_api = FakeArchivesApi(make_settings())
        fake_api.health_payload = {"status": "ok"}
        fake_api.hits = []
        class FakeOllama:
            def __init__(self, settings: Settings) -> None:
                self.settings = settings
            def list_models(self) -> list[str]:
                raise LlmError("daemon offline")
        captured: dict[str, object] = {}
        def capture_table(results: list[tuple[str, bool, str]]) -> None:
            captured["results"] = results
        with (
            patch("theterminal.commands.doctor.get_settings", return_value = make_settings()),
            patch("theterminal.commands.doctor.ArchivesApi", return_value = fake_api),
            patch("theterminal.commands.doctor.OllamaService", FakeOllama),
            patch("theterminal.commands.doctor.render_doctor_table", side_effect = capture_table),
        ):
            with self.assertRaises(typer.Exit):
                doctor_command()
        rows = {name: (passed, detail) for name, passed, detail in captured["results"]}
        self.assertEqual(rows["Ollama Reachable"][0], False)
        self.assertEqual(rows["Model Available"][0], False)
