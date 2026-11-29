import pytest

from personal_assistant.notes import Note, NoteBook
from personal_assistant.exceptions import NotFoundError


# =========================
# NOTE TESTS
# =========================

def test_note_creation():
    note = Note("Shopping", "Buy milk", ["personal"])

    assert note.title == "Shopping"
    assert note.text == "Buy milk"
    assert note.tags == ["personal"]


def test_note_creation_without_tags():
    note = Note("School", "Study Python")

    assert note.tags == []


def test_add_tag():
    note = Note("Test", "Testing")

    note.add_tag("Python")

    assert "python" in note.tags


def test_add_duplicate_tag():
    note = Note("Test", "Testing", ["python"])

    note.add_tag("Python")

    assert note.tags.count("python") == 1


def test_remove_tag():
    note = Note("Test", "Testing", ["python"])

    note.remove_tag("python")

    assert "python" not in note.tags


def test_remove_missing_tag():
    note = Note("Test", "Testing")

    with pytest.raises(NotFoundError):
        note.remove_tag("python")


def test_edit_note():
    note = Note("Old title", "Old text")

    note.edit(title="New title", text="New text")

    assert note.title == "New title"
    assert note.text == "New text"


def test_note_string():
    note = Note("Shopping", "Buy milk")

    assert str(note) == "Shopping: Buy milk"


# =========================
# NOTEBOOK TESTS
# =========================

def test_add_note():
    notebook = NoteBook()
    note = Note("Shopping", "Buy milk")

    note_id = notebook.add_note(note)

    assert note_id == 1
    assert notebook.get_note(note_id) is note


def test_get_note():
    notebook = NoteBook()
    note = Note("School", "Study")

    note_id = notebook.add_note(note)

    assert notebook.get_note(note_id) is note


def test_get_missing_note():
    notebook = NoteBook()

    with pytest.raises(NotFoundError):
        notebook.get_note(999)


def test_search_text():
    notebook = NoteBook()

    notebook.add_note(Note("Python", "Programming"))
    notebook.add_note(Note("Shopping", "Buy bread"))

    results = notebook.search_text("PYTHON")

    assert len(results) == 1
    assert results[0][1].title == "Python"


def test_edit_note():
    notebook = NoteBook()
    note = Note("Old", "Old text")

    note_id = notebook.add_note(note)
    notebook.edit_note(note_id, title="New")

    assert notebook.get_note(note_id).title == "New"


def test_delete_note():
    notebook = NoteBook()
    note = Note("Test", "Testing")

    note_id = notebook.add_note(note)
    notebook.delete_note(note_id)

    with pytest.raises(NotFoundError):
        notebook.get_note(note_id)


def test_add_tag_to_note():
    notebook = NoteBook()
    note = Note("Test", "Testing")

    note_id = notebook.add_note(note)
    notebook.add_tag(note_id, "Python")

    assert "python" in note.tags


def test_remove_tag_from_note():
    notebook = NoteBook()
    note = Note("Test", "Testing", ["python"])

    note_id = notebook.add_note(note)
    notebook.remove_tag(note_id, "python")

    assert "python" not in note.tags


def test_search_by_tag():
    notebook = NoteBook()

    notebook.add_note(Note("A", "Text", ["python"]))
    notebook.add_note(Note("B", "Other text", ["school"]))

    results = notebook.search_by_tag("python")

    assert len(results) == 1
    assert results[0][1].title == "A"


def test_sorted_by_tag():
    notebook = NoteBook()

    notebook.add_note(Note("A", "Text", ["zebra"]))
    notebook.add_note(Note("B", "Text", ["apple"]))

    results = notebook.sorted_by_tag()

    assert results[0][1].title == "B"
    assert results[1][1].title == "A"
