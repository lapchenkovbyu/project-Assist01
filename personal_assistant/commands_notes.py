"""Note commands: add, search, edit, delete, tags, listing."""

from __future__ import annotations

from personal_assistant.cli import Context, command, input_error, require
from personal_assistant.exceptions import ValidationError
from personal_assistant.notes import Note
from personal_assistant.tables import format_table, shorten

TEXT_WIDTH = 40
EDITABLE = ("title", "text")


def notes_table(items: list[tuple[int, Note]]) -> str:
    """Render ``(id, note)`` pairs as an aligned table."""
    if not items:
        return "No notes found."
    rows = [
        [
            str(note_id),
            shorten(note.title, 25),
            shorten(note.text, TEXT_WIDTH),
            " ".join(f"#{tag}" for tag in note.tags) or "-",
        ]
        for note_id, note in items
    ]
    return format_table(["ID", "Title", "Text", "Tags"], rows)


@command(
    "note-add",
    'note-add "<title>" "<text>" [tag ...] - add a note (quote title and text)',
    True,
)
@input_error
def cmd_note_add(args: list[str], ctx: Context) -> str:
    require(args, 2, 'note-add "<title>" "<text>" [tag ...]')
    note_id = ctx.notes.add_note(Note(args[0], args[1], args[2:]))
    return f"Note {note_id} added."


@command("notes", "notes - show all notes")
@input_error
def cmd_notes(args: list[str], ctx: Context) -> str:
    if not ctx.notes.data:
        return "No notes yet."
    return notes_table(sorted(ctx.notes.items()))


@command("note-show", "note-show <id> - show the full note")
@input_error
def cmd_note_show(args: list[str], ctx: Context) -> str:
    require(args, 1, "note-show <id>")
    note = ctx.notes.get_note(args[0])
    tags = " ".join(f"#{tag}" for tag in note.tags) or "-"
    return f"{note.title}\n{note.text}\nTags: {tags}"


@command("note-find", "note-find <text> - search title, text and tags")
@input_error
def cmd_note_find(args: list[str], ctx: Context) -> str:
    require(args, 1, "note-find <text>")
    return notes_table(ctx.notes.search_text(" ".join(args)))


@command(
    "note-edit",
    'note-edit <id> title|text "<new value>" - change a note',
    True,
)
@input_error
def cmd_note_edit(args: list[str], ctx: Context) -> str:
    require(args, 3, 'note-edit <id> title|text "<new value>"')
    part = args[1].lower()
    if part not in EDITABLE:
        raise ValidationError("Edit 'title' or 'text'.")
    ctx.notes.edit_note(args[0], **{part: " ".join(args[2:])})
    return "Note updated."


@command("note-delete", "note-delete <id> - delete a note", True)
@input_error
def cmd_note_delete(args: list[str], ctx: Context) -> str:
    require(args, 1, "note-delete <id>")
    ctx.notes.delete_note(args[0])
    return "Note deleted."


@command("tag-add", "tag-add <id> <tag> - add a tag to a note", True)
@input_error
def cmd_tag_add(args: list[str], ctx: Context) -> str:
    require(args, 2, "tag-add <id> <tag>")
    ctx.notes.add_tag(args[0], args[1])
    return "Tag added."


@command("tag-remove", "tag-remove <id> <tag> - remove a tag from a note", True)
@input_error
def cmd_tag_remove(args: list[str], ctx: Context) -> str:
    require(args, 2, "tag-remove <id> <tag>")
    ctx.notes.remove_tag(args[0], args[1])
    return "Tag removed."


@command("tag-find", "tag-find <tag> - notes with this tag")
@input_error
def cmd_tag_find(args: list[str], ctx: Context) -> str:
    require(args, 1, "tag-find <tag>")
    return notes_table(ctx.notes.search_by_tag(args[0]))


@command("notes-by-tag", "notes-by-tag - all notes sorted by tags")
@input_error
def cmd_notes_by_tag(args: list[str], ctx: Context) -> str:
    if not ctx.notes.data:
        return "No notes yet."
    return notes_table(ctx.notes.sorted_by_tag())
