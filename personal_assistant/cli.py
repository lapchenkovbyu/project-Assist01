"""Command line interface: loop, dispatcher, command registry.

Owner: Participant 5 (CLI + Scrum Master). Skeleton by Team Lead.

How to add a command: write a function ``(args, ctx) -> str`` and
decorate it with ``@command("name", "usage text")``. Wrap it with
``@input_error`` so bad input returns a message instead of crashing.
"""

from __future__ import annotations

import difflib
import functools
import re
from dataclasses import dataclass, field
from typing import Callable

from personal_assistant import storage
from personal_assistant.contacts import AddressBook
from personal_assistant.exceptions import AssistantError
from personal_assistant.notes import NoteBook

PROMPT = "> "


@dataclass
class Context:
    """Shared state passed to every handler."""

    book: AddressBook = field(default_factory=AddressBook)
    notes: NoteBook = field(default_factory=NoteBook)


Handler = Callable[[list[str], Context], str]

# Tokens: "double quoted text" or a run of non-space characters.
TOKEN_PATTERN = re.compile(r'"([^"]*)"|(\S+)')

# name -> (handler, usage). Teammates register commands via @command.
COMMANDS: dict[str, tuple[Handler, str]] = {}
EXIT_COMMANDS = ("exit", "close")
# Natural-language aliases resolved before lookup.
ALIASES = {
    "quit": "exit",
    "bye": "exit",
    "list": "all",
    "search": "find",
    "remove": "delete",
    "add-contact": "add",
    "add-note": "note-add",
    "delete-note": "note-delete",
    "find-note": "note-find",
    "birthday": "birthdays",
}
# Commands that change data; the loop saves to disk after each of them.
MUTATING: set[str] = set()


class UsageError(AssistantError):
    """Missing or surplus arguments; the message is the usage line."""


def require(args: list[str], minimum: int, usage: str) -> None:
    """Raise ``UsageError`` unless at least ``minimum`` arguments are given."""
    if len(args) < minimum:
        raise UsageError(f"Usage: {usage}")


def command(
    name: str, usage: str = "", mutates: bool = False
) -> Callable[[Handler], Handler]:
    """Register a handler in ``COMMANDS``; ``mutates`` triggers a save."""

    def decorator(func: Handler) -> Handler:
        COMMANDS[name] = (func, usage or name)
        if mutates:
            MUTATING.add(name)
        return func

    return decorator


def input_error(func: Handler) -> Handler:
    """Turn expected errors into messages; the program must not crash."""

    @functools.wraps(func)
    def wrapper(args: list[str], ctx: Context) -> str:
        try:
            return func(args, ctx)
        except UsageError as err:
            return str(err)
        except AssistantError as err:
            return f"Error: {err}"
        except ValueError as err:
            return f"Invalid value: {err}"
        except IndexError:
            return "Not enough arguments. Type 'help' for usage."
        except KeyError as err:
            return f"Not found: {err}"
        except NotImplementedError:
            return "This command is not implemented yet."

    return wrapper


def parse_input(line: str) -> tuple[str, list[str]]:
    """Split a line into ``(command, args)``; command is lower case.

    Words are separated by spaces; use double quotes to keep several
    words together: ``note-add "Shopping list" "milk and eggs"``.
    """
    parts = [
        quoted if quoted or word is None else word
        for quoted, word in TOKEN_PATTERN.findall(line)
    ]
    if not parts:
        return "", []
    return parts[0].lower(), parts[1:]


def suggest_command(name: str) -> str | None:
    """Return the closest known command (or alias) or None."""
    known = [*COMMANDS, *EXIT_COMMANDS, *ALIASES]
    matches = difflib.get_close_matches(name, known, n=1, cutoff=0.6)
    if not matches:
        return None
    return ALIASES.get(matches[0], matches[0])


def help_text() -> str:
    """Command list (also printed once at startup)."""
    lines = ["Commands:"]
    for _, usage in sorted((n, u) for n, (_, u) in COMMANDS.items()):
        lines.append(f"  {usage}")
    lines.append("  exit | close - save and quit")
    lines.append('Use "double quotes" for values with spaces.')
    return "\n".join(lines)


@command("hello", "hello - greeting")
@input_error
def cmd_hello(args: list[str], ctx: Context) -> str:
    return "How can I help you?"


@command("help", "help - show commands")
@input_error
def cmd_help(args: list[str], ctx: Context) -> str:
    return help_text()


def dispatch(line: str, ctx: Context) -> str:
    """Run one input line and return the reply text."""
    name, args = parse_input(line)
    if not name:
        return ""
    name = ALIASES.get(name, name)
    entry = COMMANDS.get(name)
    if entry is None:
        hint = suggest_command(name)
        extra = f" Did you mean '{hint}'?" if hint else ""
        return f"Unknown command '{name}'.{extra} Type 'help'."
    return entry[0](args, ctx)


def save_all(ctx: Context) -> None:
    """Write contacts and notes to disk."""
    storage.save_address_book(ctx.book)
    storage.save_notes(ctx.notes)


def main() -> None:
    """Run the interactive loop until exit."""
    ctx = Context(book=storage.load_address_book(), notes=storage.load_notes())
    print("Welcome to the personal assistant!")
    print(help_text())
    try:
        while True:
            try:
                line = input(PROMPT)
            except EOFError:
                break
            name, _ = parse_input(line)
            name = ALIASES.get(name, name)
            if name in EXIT_COMMANDS:
                break
            try:
                reply = dispatch(line, ctx)
                if name in MUTATING:
                    save_all(ctx)
            except OSError as err:
                reply = f"Could not save data: {err}"
            except Exception as err:  # last resort: never crash the loop
                reply = f"Unexpected error: {err}"
            if reply:
                print(reply)
    except KeyboardInterrupt:
        print()
    finally:
        try:
            save_all(ctx)
        except OSError as err:
            print(f"Could not save data: {err}")
    print("Good bye!")


# Imported last: the modules register their handlers via @command above.
from personal_assistant import commands_contacts, commands_notes  # noqa: E402,F401
