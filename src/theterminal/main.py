"CLI Entrypoint for theTerminal."

from __future__ import annotations

import typer

from theterminal.commands.ask import ask_command
from theterminal.commands.doctor import doctor_command

app = typer.Typer(
    name = "theterminal",
    help = "A Stateless, Security-Focused Analyst CLI.",
    add_completion = False,
    no_args_is_help = True,
)

app.command("doctor")(doctor_command)
app.command("ask")(ask_command)

def main() -> None:
    app()

if __name__ == "__main__":
    main()
