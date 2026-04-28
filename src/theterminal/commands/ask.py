"""Implementation of the `theterminal ask` Command."""

from __future__ import annotations

import typer

from theterminal.api import ApiError, ArchivesApi
from theterminal.config import ConfigurationError, get_settings
from theterminal.llm import LlmError, OllamaService
from theterminal.render import (
    render_archive_empty,
    render_error,
    render_query_answer,
    render_tamper_alert,
)
from theterminal.verify import verify_document

def ask_command(
    query: str = typer.Argument(..., help = "Query Text to Send to theArchives."),
) -> None:
    "Query the Archive. Verify Evidence & Generate Answer from Verified Content Only."
    normalized_query = query.strip()
    if not normalized_query:
        render_error("Query Text Cannot be Empty.", title = "Input Error")
        raise typer.Exit(code = 1)
    try:
        settings = get_settings()
    except ConfigurationError as exc:
        render_error(str(exc), title = "Configuration Error")
        raise typer.Exit(code = 1) from exc
    verified_blocks: list[str] = []
    verified_doc_ids: list[str] = []
    try:
        with ArchivesApi(settings) as archives:
            hits = archives.query_vectors(normalized_query, settings.top_k)
            unique_doc_ids: list[str] = []
            seen_doc_ids: set[str] = set()
            for hit in hits:
                if hit.doc_id not in seen_doc_ids:
                    seen_doc_ids.add(hit.doc_id)
                    unique_doc_ids.append(hit.doc_id)
            if not unique_doc_ids:
                render_archive_empty()
                return
            for doc_id in unique_doc_ids:
                raw_bytes = archives.get_raw_article(doc_id)
                if not verify_document(doc_id, raw_bytes):
                    render_tamper_alert(doc_id)
                    raise typer.Exit(code = 1)
                verified_text = raw_bytes.decode("utf-8", errors = "replace").strip()
                verified_blocks.append(verified_text)
                verified_doc_ids.append(doc_id)
    except ApiError as exc:
        render_error(str(exc), title = "API Error")
        raise typer.Exit(code = 1) from exc
    if not any(block.split("\n", 1)[-1].strip() for block in verified_blocks):
        render_archive_empty()
        return
    ollama = OllamaService(settings)
    try:
        answer = ollama.answer(normalized_query, verified_blocks)
    except LlmError as exc:
        render_error(str(exc), title = "LLM Error")
        raise typer.Exit(code = 1) from exc
    render_query_answer(
        normalized_query,
        answer,
        verified_doc_ids if settings.show_sources else [],
    )
