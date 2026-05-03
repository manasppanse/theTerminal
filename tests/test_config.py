"""Tests for Environment-Backed Runtime Configuration."""

from __future__ import annotations

import os
import unittest

from theterminal.config import ConfigurationError, get_settings

class ConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_env = os.environ.copy()
        get_settings.cache_clear()

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self.original_env)
        get_settings.cache_clear()

    def test_falls_back_to_librarian_api_key(self) -> None:
        os.environ.pop("THEARCHIVES_API_KEY", None)
        os.environ["LIBRARIAN_API_KEY"] = "shared-secret"
        settings = get_settings()
        self.assertEqual(settings.archives_api_key, "shared-secret")

    def test_prefers_ollama_alias_and_timeout_override(self) -> None:
        os.environ.pop("THETERMINAL_OLLAMA_MODEL", None)
        os.environ["OLLAMA_MODEL"] = "custom-model"
        os.environ["OLLAMA_TIMEOUT_SECONDS"] = "240"
        settings = get_settings()
        self.assertEqual(settings.ollama_model, "custom-model")
        self.assertEqual(settings.llm_timeout, 240.0)

    def test_invalid_boolean_raises_configuration_error(self) -> None:
        os.environ["THETERMINAL_SHOW_SOURCES"] = "sometimes"
        with self.assertRaisesRegex(ConfigurationError, "must be a Boolean"):
            get_settings()
