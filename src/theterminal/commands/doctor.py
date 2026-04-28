"""Implementation of the `theterminal doctor` Command."""

from __future__ import annotations

import typer

from theterminal.api import ApiError, ArchivesApi
from theterminal.config import ConfigurationError, get_settings
from theterminal.llm import LlmError, OllamaService
from theterminal.render import render_doctor_table, render_error

def doctor_command() -> None:
    "Perform Local Diagnostics for API <> LLM Dependencies."
    try:
        settings = get_settings()
    except ConfigurationError as exc:
        render_error(str(exc), title = "Configuration Error")
        raise typer.Exit(code = 1) from exc
    results: list[tuple[str, bool, str]] = []
    health_payload: dict[str, object] | None = None
    try:
        with ArchivesApi(settings) as archives:
            health_payload = archives.get_health()
            archives.query_vectors("doctor probe", 1)
        results.append(
            (
                "API Reachable",
                True,
                f"theArchives Responded at {settings.archives_api_url.rstrip('/')}/health.",
            )
        )
        results.append(
            (
                "API Auth",
                True,
                "Authenticated Successfully with the Configured API Key.",
            )
        )
        status_ok = isinstance(health_payload, dict) and health_payload.get("status") == "ok"
        results.append(
            (
                "Health Schema",
                status_ok,
                (
                    "Health Endpoint returned the Expected {'status': 'ok'} Payload."
                    if status_ok
                    else f"Unexpected /health response payload: {health_payload!r}"
                ),
            )
        )
        results.append(
            (
                "Search Endpoint",
                True,
                "Vector Query Endpoint Accepted a Probe Request and Returned a Supported Response Shape.",
            )
        )
    except ApiError as exc:
        if exc.status_code == 401:
            results.append(
                (
                    "API Reachable",
                    True,
                    f"theArchives Responded at {settings.archives_api_url.rstrip('/')}, but Rejected Authentication.",
                )
            )
            results.append(
                (
                    "API Auth",
                    False,
                    (
                        f"{exc} Set THEARCHIVES_API_KEY or LIBRARIAN_API_KEY to Match "
                        "the Configured API key."
                    ),
                )
            )
        else:
            results.append(
                (
                    "API Reachable",
                    False,
                    f"{exc} Check THEARCHIVES_API_URL and Confirm theArchives is Running.",
                )
            )
            results.append(
                (
                    "API Auth",
                    False,
                    "Could Not Verify Authentication because the API Health Check is Still Incomplete.",
                )
            )
        results.append(
            (
                "Health Schema",
                False,
                "Could Not Verify the /health Response Schema.",
            )
        )
        results.append(
            (
                "Search Endpoint",
                False,
                "Could Not Verify /vectors/query because the API Probe Did Not Complete Successfully.",
            )
        )
    api_key_present = bool(settings.archives_api_key)
    results.append(
        (
            "API Key Present",
            api_key_present,
            (
                "Loaded an API key from THEARCHIVES_API_KEY."
                if api_key_present
                else "Set THEARCHIVES_API_KEY before running theTerminal."
            ),
        )
    )
    ollama = OllamaService(settings)
    try:
        installed_models = ollama.list_models()
        results.append(("Ollama Reachable", True, "Local Ollama Daemon Responded."))
        model_available = settings.ollama_model in installed_models
        results.append(
            (
                "Model Available",
                model_available,
                (
                    f"Model {settings.ollama_model} is Installed Locally."
                    if model_available
                    else f"Expected Model {settings.ollama_model} is Not Installed Locally."
                ),
            )
        )
    except LlmError as exc:
        results.append(
            (
                "Ollama Reachable",
                False,
                f"{exc} Start Ollama and Ensure the Local Daemon is Listening.",
            )
        )
        results.append(
            (
                "Model Available",
                False,
                f"Expected Model {settings.ollama_model} Could Not be Checked.",
            )
        )
    render_doctor_table(results)
    if any(not passed for _, passed, _ in results):
        raise typer.Exit(code = 1)
