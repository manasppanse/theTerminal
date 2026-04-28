"Config Loading for theTerminal."

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os

from dotenv import load_dotenv

load_dotenv()
DEFAULT_OLLAMA_MODEL = "gemma3:1b"

class ConfigurationError(ValueError):
    "Raised when Env Config is Invalid."

@dataclass(frozen = True, slots = True)
class Settings:
    "App Settings Loaded from Env Variables."
    archives_api_url: str
    archives_api_key: str
    ollama_model: str
    top_k: int
    api_timeout: float
    llm_timeout: float | None
    show_sources: bool

def _read_text(name: str, default: str = "") -> str:
    "Read a String Env Variable & Trim Whitespace."
    return os.getenv(name, default).strip()

def _read_first_text(*names: str, default: str = "") -> str:
    "Read First Non-Empty Str Env Variable."
    for name in names:
        value = os.getenv(name)
        if value is not None and value.strip():
            return value.strip()
    return default.strip()

def _read_int(name: str, default: int) -> int:
    "Reading +ve Int Env Variable."
    raw_value = os.getenv(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be an Integer.") from exc
    if value < 1:
        raise ConfigurationError(f"{name} must be Greater than Zero.")
    return value

def _read_float(name: str, default: float) -> float:
    "Reading +ve Numeric Timeout Env Variable."
    raw_value = os.getenv(name)
    if raw_value is None or not raw_value.strip():
        return default
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ConfigurationError(f"{name} must be a Number.") from exc
    if value <= 0:
        raise ConfigurationError(f"{name} must be Greater than Zero.")
    return value

def _read_optional_float(default: float | None, *names: str) -> float | None:
    """
    Reading an Optional Numeric Timeout from 1st Populated Variable.
    Values of 0, "none", "off", OR "disable" remove Timeout Entirely.
    """
    for name in names:
        raw_value = os.getenv(name)
        if raw_value is None or not raw_value.strip():
            continue
        normalized = raw_value.strip().lower()
        if normalized in {"0", "none", "off", "disable", "disabled", "no-limit", "unlimited"}:
            return None
        try:
            value = float(raw_value)
        except ValueError as exc:
            raise ConfigurationError(f"{name} must be a Number or 0/none/off.") from exc
        if value <= 0:
            raise ConfigurationError(f"{name} must be Greater than Zero, or 0 to Disable.")
        return value
    return default


def _read_bool(name: str, default: bool) -> bool:
    "Reading Bool Env Variable."
    raw_value = os.getenv(name)
    if raw_value is None or not raw_value.strip():
        return default
    normalized = raw_value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ConfigurationError(f"{name} must be a Boolean.")

@lru_cache(maxsize = 1)
def get_settings() -> Settings:
    "Loading & Caching Runtime Settings."
    archives_api_url = _read_text("THEARCHIVES_API_URL", "http://127.0.0.1:8080")
    if not archives_api_url:
        raise ConfigurationError("THEARCHIVES_API_URL Cannot be Empty.")
    ollama_model = _read_first_text("OLLAMA_MODEL", "THETERMINAL_OLLAMA_MODEL", default = DEFAULT_OLLAMA_MODEL)
    if not ollama_model:
        raise ConfigurationError("THETERMINAL_OLLAMA_MODEL Cannot be Empty.")
    return Settings(
        archives_api_url = archives_api_url,
        archives_api_key = _read_first_text("THEARCHIVES_API_KEY", "LIBRARIAN_API_KEY"),
        ollama_model = ollama_model,
        top_k = _read_int("THETERMINAL_TOP_K", 25),
        api_timeout = _read_float("THETERMINAL_API_TIMEOUT", 5.0),
        llm_timeout = _read_optional_float(180.0, "OLLAMA_TIMEOUT_SECONDS", "THETERMINAL_LLM_TIMEOUT"),
        show_sources = _read_bool("THETERMINAL_SHOW_SOURCES", False),
    )
