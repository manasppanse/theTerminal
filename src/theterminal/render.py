"Rich Rendering Helpers for CLI Output."

from __future__ import annotations

from collections.abc import Sequence
import sys

from rich.console import Console
from rich.table import Table

console = Console()
error_console = Console(file = sys.stderr)

def shorten_hash(doc_id: str) -> str:
    "Shorten a Document Hash for Source Display."
    value = doc_id.strip()
    if len(value) <= 8:
        return value
    return f"{value[:4]}...{value[-4:]}"

def render_doctor_table(results: Sequence[tuple[str, bool, str]]) -> None:
    "Render Diagnostics as a Rich Table."
    table = Table(title = "theTerminal Diagnostics", header_style = "bold cyan")
    table.add_column("Check", style = "bold")
    table.add_column("Status", justify = "center", no_wrap = True)
    table.add_column("Detail")
    for check, passed, detail in results:
        status = "[bold green]PASS[/bold green]" if passed else "[bold red]FAIL[/bold red]"
        table.add_row(check, status, detail)
    console.print(table)

def render_query_answer(query: str, answer: str, sources: Sequence[str]) -> None:
    "Render the Ask Command Output Sections."
    console.rule("[bold cyan]Query[/bold cyan]")
    console.print(query)
    console.print()
    console.rule("[bold cyan]Answer[/bold cyan]")
    console.print(answer)
    console.print()
    if sources:
        console.rule("[bold cyan]Sources[/bold cyan]")
        for index, doc_id in enumerate(sources, start = 1):
            console.print(f"{index}. {shorten_hash(doc_id)}")
        console.rule(style = "cyan")

def render_archive_empty() -> None:
    console.print("Archive Empty.")

def render_error(message: str, *, title: str = "Error") -> None:
    "Render a Readable Error Message without a Traceback."
    error_console.print(f"[bold red]{title}[/bold red]")
    error_console.print(message)

def render_tamper_alert(doc_id: str) -> None:
    "Render the Security Tamper Warning for Hash Mismatches."
    error_console.print("[bold red]SECURITY TAMPER ALERT[/bold red]")
    error_console.print(f"Hash Mismatch for Verified Source Candidate {shorten_hash(doc_id)}.")
