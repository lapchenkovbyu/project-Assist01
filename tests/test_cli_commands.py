"""Tests for the contact and note commands, suggestions and persistence."""

from __future__ import annotations

import subprocess
import sys
from datetime import date, timedelta

import pytest

from personal_assistant import storage
from personal_assistant.cli import (
    COMMANDS,
    MUTATING,
    Context,
    dispatch,
    parse_input,
    save_all,
    suggest_command,
)


@pytest.fixture
def ctx() -> Context:
    return Context()


def run(ctx: Context, *lines: str) -> str:
    """Dispatch lines and return the last reply."""
    reply = ""
    for line in lines:
        reply = dispatch(line, ctx)
    return reply


# ---- parsing and suggestions -------------------------------------------


def test_parse_quotes_and_apostrophes():
    name, args = parse_input('Note-Add "Shop list" "don\'t forget" food')
    assert name == "note-add"
    assert args == ["Shop list", "don't forget", "food"]


def test_parse_empty():
    assert parse_input("   ") == ("", [])


def test_suggest_close_command():
    assert suggest_command("shw") == "show"
    assert suggest_command("exti") == "exit"
    assert suggest_command("zzzzzz") is None


def test_suggest_alias():
    assert suggest_command("serch") == "find"


def test_unknown_command_suggests(ctx):
    reply = run(ctx, "notes-by-tga")
    assert "Unknown command" in reply
    assert "Did you mean 'notes-by-tag'?" in reply


def test_alias_dispatch(ctx):
    run(ctx, "add Ann 0501234567")
    assert "Ann" in run(ctx, "list")
    assert "Ann" in run(ctx, "search ann")


def test_every_command_has_usage_and_help():
    help_reply = dispatch("help", Context())
    for name, (_, usage) in COMMANDS.items():
        assert usage.startswith(name)
        assert usage in help_reply


# ---- contacts: happy paths ---------------------------------------------


def test_add_and_show(ctx):
    assert "added" in run(ctx, 'add "Ann Lee" 0501234567 0507654321')
    reply = run(ctx, 'show "ann lee"')
    assert "Ann Lee" in reply and "0501234567, 0507654321" in reply


def test_phone_lifecycle(ctx):
    run(ctx, "add Ann")
    assert run(ctx, "add-phone Ann 0501234567") == "Phone added."
    assert run(ctx, "edit-phone Ann 0501234567 0509999999") == "Phone updated."
    assert "0509999999" in run(ctx, "show Ann")
    assert run(ctx, "remove-phone Ann 0509999999") == "Phone removed."
    assert "0509999999" not in run(ctx, "show Ann")


def test_email_birthday_address(ctx):
    run(ctx, "add Ann")
    assert run(ctx, "set-email Ann ann@mail.com") == "Email saved."
    assert run(ctx, "set-birthday Ann 23.01.1990") == "Birthday saved."
    assert run(ctx, "set-address Ann Kyiv, Khreshchatyk 1") == "Address saved."
    reply = run(ctx, "show Ann")
    assert "ann@mail.com" in reply
    assert "23.01.1990" in reply
    assert "Kyiv, Khreshchatyk 1" in reply


def test_clear_field(ctx):
    run(ctx, "add Ann", "set-email Ann ann@mail.com")
    assert run(ctx, "clear Ann email") == "Email removed."
    assert "ann@mail.com" not in run(ctx, "show Ann")


def test_find_by_name_phone_email(ctx):
    run(ctx, "add Ann 0501234567", "add Bob 0671112233")
    run(ctx, "set-email Bob bob@site.org")
    assert "Ann" in run(ctx, "find ann") and "Bob" not in run(ctx, "find ann")
    assert "Bob" in run(ctx, "find 067")
    assert "Bob" in run(ctx, "find site.org")
    assert run(ctx, "find nobody") == "No contacts found."


def test_delete(ctx):
    run(ctx, "add Ann")
    assert run(ctx, "delete Ann") == "Contact deleted."
    assert run(ctx, "all") == "The address book is empty."


def test_all_sorted_table(ctx):
    run(ctx, "add Zed", "add Ann")
    lines = run(ctx, "all").splitlines()
    assert lines[0].split()[0] == "Name"
    assert lines[2].startswith("Ann") and lines[3].startswith("Zed")


def test_birthdays(ctx):
    soon = date.today() + timedelta(days=3)
    far = date.today() + timedelta(days=100)
    run(ctx, "add Soon", "add Far")
    run(ctx, f"set-birthday Soon {soon.replace(year=1990):%d.%m.%Y}")
    run(ctx, f"set-birthday Far {far.replace(year=1990):%d.%m.%Y}")
    reply = run(ctx, "birthdays 7")
    assert "Soon" in reply and "Far" not in reply
    assert "Far" in run(ctx, "birthdays 365")
    assert "Soon" in run(ctx, "birthdays")  # default 7 days
    assert "No birthdays" in run(ctx, "birthdays 0")


# ---- contacts: bad input -------------------------------------------------


@pytest.mark.parametrize(
    "line",
    [
        "add",
        "add-phone",
        "add-phone Ann",
        "edit-phone Ann 0501234567",
        "remove-phone Ann",
        "set-email Ann",
        "set-birthday Ann",
        "set-address Ann",
        "clear Ann",
        "show",
        "find",
        "delete",
    ],
)
def test_missing_args_give_usage(ctx, line):
    run(ctx, "add Ann")
    assert run(ctx, line).startswith("Usage:")


@pytest.mark.parametrize(
    "line",
    [
        "add Ann 123",
        "add-phone Ann abc",
        "set-email Ann not-an-email",
        "set-birthday Ann 32.13.2000",
        "set-birthday Ann 01.01.2999",
        "set-birthday Ann yesterday",
        "clear Ann phone",
        "birthdays abc",
        "birthdays -5",
        "birthdays 1.5",
    ],
)
def test_invalid_values_do_not_crash(ctx, line):
    run(ctx, "add Ann")
    reply = run(ctx, line)
    assert reply.startswith(("Error:", "Invalid value:"))


def test_invalid_add_leaves_no_partial_contact(ctx):
    run(ctx, "add Ann 0501234567 bad")
    assert "Ann" not in ctx.book.data


def test_unknown_contact_and_duplicate(ctx):
    assert "not found" in run(ctx, "show Nobody")
    assert "not found" in run(ctx, "delete Nobody")
    run(ctx, "add Ann")
    assert "already exists" in run(ctx, "add ann")
    assert "not found" in run(ctx, "edit-phone Ann 0501234567 0509999999")


# ---- notes -----------------------------------------------------------------


def test_note_add_show_and_list(ctx):
    assert run(ctx, 'note-add "Shop list" "buy milk" food home') == "Note 1 added."
    reply = run(ctx, "notes")
    assert "Shop list" in reply and "#food #home" in reply
    full = run(ctx, "note-show 1")
    assert "buy milk" in full and "#food" in full


def test_note_find_edit_delete(ctx):
    run(ctx, 'note-add "A" "alpha text"', 'note-add "B" "beta text"')
    assert "alpha" in run(ctx, "note-find alpha")
    assert "beta" not in run(ctx, "note-find alpha")
    assert run(ctx, 'note-edit 1 text "gamma words"') == "Note updated."
    assert "gamma words" in run(ctx, "note-show 1")
    assert run(ctx, "note-edit 2 title New title") == "Note updated."
    assert "New title" in run(ctx, "notes")
    assert run(ctx, "note-delete 1") == "Note deleted."
    assert "alpha" not in run(ctx, "notes")
    assert run(ctx, "note-find alpha") == "No notes found."


def test_tags_lifecycle(ctx):
    run(ctx, 'note-add "A" "text"', 'note-add "B" "text b" work')
    assert run(ctx, "tag-add 1 #Home") == "Tag added."
    assert "#home" in run(ctx, "notes")
    assert "A" in run(ctx, "tag-find home")
    assert run(ctx, "tag-remove 1 home") == "Tag removed."
    assert run(ctx, "tag-find home") == "No notes found."


def test_notes_by_tag_sorted_untagged_last(ctx):
    run(
        ctx,
        'note-add "Untagged" "x"',
        'note-add "Zeta" "x" zebra',
        'note-add "Alpha" "x" apple',
    )
    lines = run(ctx, "notes-by-tag").splitlines()[2:]
    assert [line.split()[1] for line in lines] == ["Alpha", "Zeta", "Untagged"]


def test_empty_notes(ctx):
    assert run(ctx, "notes") == "No notes yet."
    assert run(ctx, "notes-by-tag") == "No notes yet."


@pytest.mark.parametrize(
    "line",
    [
        "note-add",
        "note-add Title",
        "note-show",
        "note-find",
        "note-edit 1",
        "note-edit 1 title",
        "note-delete",
        "tag-add 1",
        "tag-remove 1",
        "tag-find",
    ],
)
def test_note_missing_args(ctx, line):
    run(ctx, 'note-add "A" "text"')
    assert run(ctx, line).startswith("Usage:")


@pytest.mark.parametrize(
    "line",
    [
        'note-add "" "text"',
        'note-add "A" "text" "bad tag!"',
        "note-show abc",
        "note-show 99",
        "note-delete 99",
        "note-edit 1 colour red",
        'note-edit 1 title ""',
        "tag-add 1 bad/tag",
        "tag-remove 1 missing",
        "tag-add 99 x",
    ],
)
def test_note_invalid_values(ctx, line):
    run(ctx, 'note-add "A" "text"')
    reply = run(ctx, line)
    assert reply.startswith(("Error:", "Invalid value:"))


# ---- persistence ---------------------------------------------------------------


def test_mutating_commands_are_marked():
    for name in ("add", "delete", "note-add", "tag-add", "note-edit", "clear"):
        assert name in MUTATING
    for name in ("all", "find", "notes", "birthdays", "show"):
        assert name not in MUTATING


def test_persistence_round_trip(ctx):
    run(ctx, "add Ann 0501234567", "set-birthday Ann 23.01.1990")
    run(ctx, 'note-add "A" "text" work')
    save_all(ctx)
    fresh = Context(book=storage.load_address_book(), notes=storage.load_notes())
    assert "0501234567" in run(fresh, "show Ann")
    assert "23.01.1990" in run(fresh, "show Ann")
    assert "#work" in run(fresh, "notes")


# ---- whole program -----------------------------------------------------------------


def run_program(stdin: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "personal_assistant"],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_smoke_session():
    result = run_program(
        'add Ann 0501234567\nfind ann\nnote-add "Shop" "milk" food\n'
        "note-find milk\nbogus\nadd\nexit\n"
    )
    assert result.returncode == 0
    assert "Traceback" not in result.stderr + result.stdout
    assert result.stdout.count("Commands:") == 1  # menu only at start
    assert "0501234567" in result.stdout
    assert "Note 1 added." in result.stdout
    assert "Unknown command" in result.stdout
    assert "Usage: add" in result.stdout


def test_smoke_data_survives_restart_and_crash_safety(data_dir):
    run_program("add Ann 0501234567\n")  # EOF instead of exit
    result = run_program("find ann\nexit\n")
    assert "0501234567" in result.stdout


def test_saved_right_after_each_mutating_command(monkeypatch, capsys):
    """main() saves after a mutating command, not only on exit."""
    from personal_assistant import cli

    saves: list[int] = []
    lines = iter(["add Ann", "all"])

    def fake_input(prompt: str = "") -> str:
        saves.append(len(saves))  # marks each prompt
        try:
            return next(lines)
        except StopIteration:
            raise EOFError from None

    calls: list[str] = []
    monkeypatch.setattr("builtins.input", fake_input)
    monkeypatch.setattr(
        cli.storage, "save_address_book", lambda book: calls.append("book")
    )
    monkeypatch.setattr(cli.storage, "save_notes", lambda notes: None)
    cli.main()
    # prompt 1 -> "add" saves; prompt 2 -> "all" (read-only) does not;
    # prompt 3 -> EOF; the final save on exit is the second call.
    assert calls == ["book", "book"]
