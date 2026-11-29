"""Notes with tags: ``Note`` and ``NoteBook``.

Owner: Participant 4 (Notes & tags).
"""

from __future__ import annotations

from collections import UserDict
from datetime import datetime

from exceptions import NotFoundError

class Note:
    """One note: title, text, tags, creation time."""

    def __init__(self, title: str, text: str, tags: list[str] | None = None):
        self.title: str = title
        self.text: str = text
        self.tags: list[str] = list(tags or [])
        self.created_at: datetime = datetime.now()
        if title is None or text is None:
            raise ValueError("Expected a value but got none")

    def add_tag(self, tag: str) -> None:
        """Add a tag (no duplicates, normalised to lower case)."""
        if tag.lower() not in self.tags:
            self.tags.append(tag.lower())


    def remove_tag(self, tag: str) -> None:
        """Remove a tag; raise ``NotFoundError`` if missing."""
        if tag is None or tag not in self.tags:
            raise NotFoundError("Tag not found")
        else:
            self.tags.remove(tag)
        
    def edit(self, title: str | None = None, text: str | None = None) -> None:
        """Change title and/or text."""
        if title is not None:
            self.title = title
        if text is not None:
            self.text = text

    def __str__(self) -> str:
        return f"{self.title}: {self.text}"


class NoteBook(UserDict):
    """Collection of notes keyed by integer id (1, 2, 3...)."""

    def add_note(self, note: Note) -> int:
        """Store a note and return its new id."""
        note_id = max(self.data, default=0)
        note_id += 1
        self.data[note_id] = note
        return note_id
    
    def get_note(self, note_id: int) -> Note:
        """Lookup by id; raise ``NotFoundError`` if missing."""
        try:
            return self.data[note_id]
        except KeyError:
            raise NotFoundError("Such note doesn't exist")
        
    def search_text(self, query: str) -> list[tuple[int, Note]]:
        """Case-insensitive search in title and text."""
        results = []

        for note_id, note in self.data.items():
            if query.lower() in note.title.lower() or query.lower() in note.text.lower():
                results.append((note_id, note))

        return results

    def edit_note(
        self, note_id: int, title: str | None = None, text: str | None = None) -> None:
        """Edit a note by id."""   
        note = self.get_note(note_id)
        note.edit(title=title, text=text)

    def delete_note(self, note_id: int) -> None:
        """Delete a note by id."""
        self.get_note(note_id)
        self.data.pop(note_id)

    def add_tag(self, note_id: int, tag: str) -> None:
        """Add a tag to a note."""
        note = self.get_note(note_id)
        note.add_tag(tag)

    def remove_tag(self, note_id: int, tag: str) -> None:
        """Remove a tag from a note."""
        note = self.get_note(note_id)
        note.remove_tag(tag)

    def search_by_tag(self, tag: str) -> list[tuple[int, Note]]:
        """Notes that have ``tag``."""
        results = []
        
        for note_id, note in self.data.items():
            if tag.lower() in note.tags:
                results.append((note_id, note))

        return results

    def sorted_by_tag(self) -> list[tuple[int, Note]]:
        """All notes sorted by their tags."""
        return sorted(self.data.items(), key = lambda item: item[1].tags)
