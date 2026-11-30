"""Notes with tags: ``Note`` and ``NoteBook``.

Owner: Participant 4 (Notes & tags).
"""

from __future__ import annotations

import re
from collections import UserDict
from datetime import datetime
from typing import Any, Iterable

from personal_assistant.exceptions import NotFoundError, ValidationError
from personal_assistant.fields import Field

TITLE_MAX_LENGTH = 100
TEXT_MAX_LENGTH = 1000
TAG_PATTERN = re.compile(r"[\w-]{1,30}")


def _clean_str(value: Any, label: str, max_length: int) -> str:
    """Return a stripped, non-empty string within ``max_length``."""
    if not isinstance(value, str):
        raise ValidationError(f"{label} must be a string.")
    cleaned = value.strip()
    if not cleaned:
        raise ValidationError(f"{label} cannot be empty.")
    if len(cleaned) > max_length:
        raise ValidationError(f"{label} is too long (max {max_length} characters).")
    return cleaned


class NoteTitle(Field):
    """Note title: non-empty string, stripped, length limit."""

    def validate(self, value: Any) -> str:
        return _clean_str(value, "Title", TITLE_MAX_LENGTH)


class NoteText(Field):
    """Note text: non-empty string, stripped, length limit."""

    def validate(self, value: Any) -> str:
        return _clean_str(value, "Text", TEXT_MAX_LENGTH)


class Tag(Field):
    """Tag: lower case, no leading ``#``, letters/digits/``_``/``-``, max 30."""

    def validate(self, value: Any) -> str:
        if not isinstance(value, str):
            raise ValidationError("Tag must be a string.")
        tag = value.strip().removeprefix("#").lower()
        if not TAG_PATTERN.fullmatch(tag):
            raise ValidationError(
                "Tag must be 1-30 letters, digits, '_' or '-' (optional leading #)."
            )
        return tag


def _normalise_tags(tags: Iterable[str] | str | None) -> set[str]:
    """Validate ``tags``; a bare string is ONE tag. Duplicates collapse."""
    if tags is None:
        return set()
    if isinstance(tags, str):
        tags = [tags]
    try:
        items = list(tags)
    except TypeError:
        raise ValidationError("Tags must be an iterable of strings.") from None
    return {Tag(item).value for item in items}


class Note:
    """One note: title, text, tags, creation and last-update time."""

    def __init__(
        self,
        title: str,
        text: str,
        tags: Iterable[str] | str | None = None,
    ) -> None:
        # Validate everything first so a failure leaves no partial state.
        title_field = NoteTitle(title)
        text_field = NoteText(text)
        tag_values = _normalise_tags(tags)
        self._title: NoteTitle = title_field
        self._text: NoteText = text_field
        self._tags: set[str] = tag_values
        self.created_at: datetime = datetime.now()
        self.updated_at: datetime = self.created_at

    @property
    def title(self) -> str:
        """Note title."""
        return self._title.value

    @property
    def text(self) -> str:
        """Note text."""
        return self._text.value

    @property
    def tags(self) -> list[str]:
        """Sorted copy of the note's tags."""
        return sorted(self._tags)

    def add_tag(self, tag: str) -> None:
        """Add a tag (normalised, no duplicates)."""
        self._tags.add(Tag(tag).value)

    def remove_tag(self, tag: str) -> None:
        """Remove a tag; raise ``NotFoundError`` if missing."""
        value = Tag(tag).value
        if value not in self._tags:
            raise NotFoundError(f"Tag '{value}' not found.")
        self._tags.remove(value)

    def edit(self, title: str | None = None, text: str | None = None) -> None:
        """Change title and/or text; invalid input keeps the old values."""
        new_title = NoteTitle(title) if title is not None else None
        new_text = NoteText(text) if text is not None else None
        if new_title is None and new_text is None:
            return
        if new_title is not None:
            self._title = new_title
        if new_text is not None:
            self._text = new_text
        self.updated_at = datetime.now()

    def __str__(self) -> str:
        line = f"{self.title}: {self.text}"
        if self._tags:
            line += " [" + " ".join(f"#{tag}" for tag in self.tags) + "]"
        return line


class NoteBook(UserDict[int, Note]):
    """Collection of notes keyed by integer id (1, 2, 3...).

    Ids are never reused after a note is deleted.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._next_id = max(self.data, default=0) + 1

    def __setstate__(self, state: dict[str, Any]) -> None:
        # Old pickles were saved without ``_next_id`` (unpickling skips __init__).
        self.__dict__.update(state)
        self.__dict__.setdefault("_next_id", max(self.data, default=0) + 1)

    def add_note(self, note: Note) -> int:
        """Store a note and return its new id."""
        next_id = self._next_id
        self.data[next_id] = note
        self._next_id = next_id + 1
        return next_id

    def get_note(self, note_id: int) -> Note:
        """Lookup by id; raise ``NotFoundError`` if missing."""
        try:
            key = int(note_id)
        except (TypeError, ValueError):
            raise ValidationError(f"Invalid note id: {note_id!r}.") from None
        try:
            return self.data[key]
        except KeyError:
            raise NotFoundError(f"Note {note_id} not found.") from None

    def search_text(self, query: str) -> list[tuple[int, Note]]:
        """Case-insensitive search in title, text and tags."""
        if not isinstance(query, str) or not query.strip():
            raise ValidationError("Search query cannot be empty.")
        needle = query.strip().lower()
        return [
            (note_id, note)
            for note_id, note in self.data.items()
            if needle in note.title.lower()
            or needle in note.text.lower()
            or any(needle in tag for tag in note.tags)
        ]

    def edit_note(
        self, note_id: int, title: str | None = None, text: str | None = None
    ) -> None:
        """Edit a note by id."""
        self.get_note(note_id).edit(title=title, text=text)

    def delete_note(self, note_id: int) -> None:
        """Delete a note by id."""
        self.get_note(note_id)
        del self.data[int(note_id)]

    def add_tag(self, note_id: int, tag: str) -> None:
        """Add a tag to a note."""
        self.get_note(note_id).add_tag(tag)

    def remove_tag(self, note_id: int, tag: str) -> None:
        """Remove a tag from a note."""
        self.get_note(note_id).remove_tag(tag)

    def search_by_tag(self, tag: str) -> list[tuple[int, Note]]:
        """Notes that have ``tag`` (``#`` and case are ignored)."""
        value = Tag(tag).value
        return [(nid, note) for nid, note in self.data.items() if value in note.tags]

    def sorted_by_tag(self) -> list[tuple[int, Note]]:
        """All notes sorted by their tags; untagged notes last."""
        return sorted(
            self.data.items(),
            key=lambda item: (not item[1].tags, item[1].tags, item[0]),
        )
