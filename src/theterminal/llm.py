"Ollama Client Helpers for Verified-Answer Generation."

from __future__ import annotations

import os
from typing import Any

from ollama import Client

from theterminal.config import Settings

FORENSIC_SYSTEM_PROMPT = """
You are in FULL forensic mode. Use ONLY the supplied archive evidence. Do not use prior knowledge.
Write the answer as 1-3 short paragraphs or a very small structured brief when that is clearer.
Prefer the most important recent developments and synthesize duplicates.
Pay close attention to the subjects, timeline, and/or the tone of the user query & answer according to that only.
Do not mention internal document IDs, hashes, verification mechanics, or source lists.
Do not produce category-by-category filler, exhaustive inventories, or low-value trivia unless the question explicitly asks for it.
If the evidence is noisy or repetitive, compress it into the clearest summary you can.
If evidence is insufficient, reply exactly: Archive Empty.
"""

class LlmError(RuntimeError):
    "Raised when Ollama Cannot be Reached or Returns an Invalid Response."

def _to_mapping(value: Any) -> dict[str, Any]:
    "Convert Dict-like SDK Responses into Plain Dictionaries when Possible."
    if isinstance(value, dict):
        return value
    model_dump = getattr(value, "model_dump", None)
    if callable(model_dump):
        dumped = model_dump()
        if isinstance(dumped, dict):
            return dumped
    return {}

def _extract_model_names(response: Any) -> list[str]:
    "Extract Installed Model Names from Ollama list Responses."
    payload = _to_mapping(response)
    models = payload.get("models")
    if models is None:
        models = getattr(response, "models", None)
    if not isinstance(models, list | tuple):
        return []
    names: list[str] = []
    for item in models:
        item_payload = _to_mapping(item)
        name = item_payload.get("model") or item_payload.get("name")
        if name is None:
            name = getattr(item, "model", None) or getattr(item, "name", None)
        if isinstance(name, str) and name.strip():
            names.append(name.strip())
    return names


def _extract_chat_content(response: Any) -> str:
    "Extract Message Content from Ollama Chat Responses."
    payload = _to_mapping(response)
    message = payload.get("message")
    if isinstance(message, dict):
        content = message.get("content")
        if isinstance(content, str):
            return content
    message_obj = getattr(response, "message", None)
    content = getattr(message_obj, "content", None)
    if isinstance(content, str):
        return content
    return ""


def _build_prompt(query: str, evidence_blocks: list[str]) -> str:
    "Build the User Prompt passed to the Local Model."
    evidence = "\n\n".join(
        f"[Verified Evidence {index}]\n{block}"
        for index, block in enumerate(evidence_blocks, start = 1)
    )
    return f"Question :\n{query}\n\nVerified Archive Evidence :\n{evidence}"

class OllamaService:
    "Thin Wrapper around the Ollama Python Client."
    def __init__(self, settings: Settings) -> None:
        host = os.getenv("OLLAMA_HOST") or os.getenv("OLLAMA_BASE_URL") or None
        client_kwargs: dict[str, Any] = {}
        if settings.llm_timeout is not None:
            client_kwargs["timeout"] = settings.llm_timeout
        if host:
            client_kwargs["host"] = host
        self._client = Client(**client_kwargs)
        self._model = settings.ollama_model

    def list_models(self) -> list[str]:
        "Return Installed Local Model Names."
        try:
            response = self._client.list()
        except Exception as exc:  # Pragma: No Cover - Depends on Local Daemon State.
            raise LlmError(f"Could not reach Ollama. {exc}") from exc
        return _extract_model_names(response)

    def answer(self, query: str, evidence_blocks: list[str]) -> str:
        "Generate an Answer using Only Verified Archive Evidence."
        try:
            response = self._client.chat(
                model = self._model,
                messages = [
                    {"role": "system", "content": FORENSIC_SYSTEM_PROMPT},
                    {"role": "user", "content": _build_prompt(query, evidence_blocks)},
                ],
                options = {"temperature": 0},
            )
        except Exception as exc:  # Pragma
            raise LlmError(f"Ollama Request Failed for Model {self._model}. {exc}") from exc
        content = _extract_chat_content(response).strip()
        if not content:
            raise LlmError("Ollama Returned an Empty Response.")
        return content
