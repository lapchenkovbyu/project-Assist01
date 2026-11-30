import pickle
import time

import pytest

from personal_assistant.exceptions import NotFoundError, ValidationError
from personal_assistant.notes import Note, NoteBook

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


def test_edit_note_in_notebook():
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


# =========================
# VALIDATION / EXTRA TESTS
# =========================


@pytest.mark.parametrize("bad", ["", "   ", None, 5, ["x"]])
def test_note_invalid_title_or_text(bad):
    with pytest.raises(ValidationError):
        Note(bad, "text")
    with pytest.raises(ValidationError):
        Note("title", bad)


def test_note_too_long():
    with pytest.raises(ValidationError):
        Note("x" * 101, "text")
    with pytest.raises(ValidationError):
        Note("title", "x" * 1001)


def test_note_strips_title_and_text():
    note = Note("  A  ", "  b ")

    assert (note.title, note.text) == ("A", "b")


def test_bare_string_tag_is_one_tag():
    assert Note("A", "b", "python").tags == ["python"]


def test_tags_dedupe_hash_and_case():
    note = Note("A", "b", ["#Tag", "tag", "TAG"])

    assert note.tags == ["tag"]
    note.add_tag("#TAG")
    assert note.tags == ["tag"]


@pytest.mark.parametrize("bad", ["", "#", "a b", 7, "x" * 31])
def test_invalid_tag(bad):
    note = Note("A", "b")

    with pytest.raises(ValidationError):
        note.add_tag(bad)


def test_constructor_invalid_tag_raises():
    with pytest.raises(ValidationError):
        Note("A", "b", ["ok", "bad tag"])
    with pytest.raises(ValidationError):
        Note("A", "b", 5)


def test_cyrillic_tag():
    assert Note("A", "b", ["Навчання"]).tags == ["навчання"]


def test_remove_tag_case_insensitive():
    note = Note("A", "b", ["python"])

    note.remove_tag("#PYTHON")

    assert note.tags == []


def test_remove_missing_tag_raises():
    note = Note("A", "b", ["x"])

    with pytest.raises(NotFoundError):
        note.remove_tag("y")


def test_edit_empty_keeps_old_values():
    note = Note("Old", "Old text")

    with pytest.raises(ValidationError):
        note.edit(title="New", text="  ")

    assert (note.title, note.text) == ("Old", "Old text")


def test_updated_at_changes_on_edit():
    note = Note("A", "b")
    assert note.updated_at == note.created_at

    time.sleep(0.01)
    note.edit(text="c")

    assert note.updated_at > note.created_at


def test_updated_at_unchanged_on_failed_edit():
    note = Note("A", "b")
    before = note.updated_at

    with pytest.raises(ValidationError):
        note.edit(title="")

    assert note.updated_at == before


def test_note_string_with_tags():
    assert str(Note("T", "x", ["b", "a"])) == "T: x [#a #b]"


def test_missing_id_not_found():
    notebook = NoteBook()

    for call in (
        lambda: notebook.get_note(1),
        lambda: notebook.delete_note(1),
        lambda: notebook.edit_note(1, title="x"),
        lambda: notebook.add_tag(1, "x"),
        lambda: notebook.remove_tag(1, "x"),
    ):
        with pytest.raises(NotFoundError):
            call()


def test_non_int_id_is_error_not_crash():
    with pytest.raises(ValidationError):
        NoteBook().get_note("abc")


def test_id_not_reused_after_delete():
    notebook = NoteBook()
    notebook.add_note(Note("A", "a"))
    second = notebook.add_note(Note("B", "b"))
    notebook.delete_note(second)

    assert notebook.add_note(Note("C", "c")) == 3


def test_pickle_roundtrip_ids_continue():
    notebook = NoteBook()
    notebook.add_note(Note("A", "a", ["x"]))
    second = notebook.add_note(Note("B", "b"))
    notebook.delete_note(second)

    loaded = pickle.loads(pickle.dumps(notebook))

    assert loaded.get_note(1).tags == ["x"]
    assert loaded.add_note(Note("C", "c")) == 3


@pytest.mark.parametrize("query", ["", "   ", None])
def test_search_text_empty_raises(query):
    with pytest.raises(ValidationError):
        NoteBook().search_text(query)


def test_search_text_matches_tags_and_strips():
    notebook = NoteBook()
    notebook.add_note(Note("A", "b", ["school"]))

    assert len(notebook.search_text("  SCHOOL ")) == 1


def test_search_by_tag_with_hash_and_case():
    notebook = NoteBook()
    notebook.add_note(Note("A", "a", ["x"]))
    notebook.add_note(Note("B", "b", ["y"]))

    results = notebook.search_by_tag("#X")

    assert [note.title for _, note in results] == ["A"]


def test_sorted_by_tag_untagged_last_and_deterministic():
    notebook = NoteBook()
    notebook.add_note(Note("none1", "t"))
    notebook.add_note(Note("zebra", "t", ["zebra"]))
    notebook.add_note(Note("apple", "t", ["apple"]))
    notebook.add_note(Note("none2", "t"))

    titles = [note.title for _, note in notebook.sorted_by_tag()]

    assert titles == ["apple", "zebra", "none1", "none2"]


def test_unpickle_without_next_id_continues_ids():
    notebook = NoteBook()
    notebook.add_note(Note("A", "a"))
    notebook.add_note(Note("B", "b"))
    del notebook.__dict__["_next_id"]  # shape of a pre-fix pickle

    loaded = pickle.loads(pickle.dumps(notebook))

    assert loaded.add_note(Note("C", "c")) == 3
