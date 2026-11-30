import pickle
from datetime import date

import pytest

from personal_assistant.contacts import AddressBook, Record
from personal_assistant.exceptions import (
    DuplicateError,
    NotFoundError,
    ValidationError,
)


def make_record(name, phone=None, birthday=None, email=None):
    record = Record(name)
    if phone:
        record.add_phone(phone)
    if birthday:
        record.set_birthday(birthday)
    if email:
        record.set_email(email)
    return record


@pytest.fixture
def book():
    book = AddressBook()
    book.add_record(make_record("Alice", "0501234567", email="a@example.com"))
    book.add_record(make_record("Bob", "0671112233"))
    return book


def test_add_and_get(book):
    assert book.get_record("Alice").name.value == "Alice"
    assert len(book) == 2


def test_add_duplicate_name(book):
    with pytest.raises(DuplicateError):
        book.add_record(Record("Alice"))


def test_add_duplicate_name_case_insensitive(book):
    with pytest.raises(DuplicateError):
        book.add_record(Record("ALICE"))


def test_delete(book):
    book.delete("alice")
    assert "Alice" not in book
    with pytest.raises(NotFoundError):
        book.delete("Alice")


def test_get_missing(book):
    with pytest.raises(NotFoundError):
        book.get_record("Nobody")


def test_get_record_case_insensitive_and_stripped(book):
    assert book.get_record("  aLiCe ").name.value == "Alice"


def test_find_by_name_case_insensitive(book):
    assert [r.name.value for r in book.find("ALI")] == ["Alice"]


def test_find_by_email_and_empty(book):
    assert [r.name.value for r in book.find("a@example")] == ["Alice"]
    assert book.find("   ") == []


def test_find_by_formatted_phone(book):
    assert [r.name.value for r in book.find("050-123-45-67")] == ["Alice"]
    assert [r.name.value for r in book.find("+380501234567")] == ["Alice"]
    assert [r.name.value for r in book.find("+38050")] == ["Alice"]
    assert [r.name.value for r in book.find("(067) 111")] == ["Bob"]


def test_find_no_match(book):
    assert book.find("zzz") == []


def test_add_duplicate_phone():
    record = make_record("Carl", "0501234567")
    with pytest.raises(DuplicateError):
        record.add_phone("+380501234567")


def test_edit_and_remove_missing_phone():
    record = make_record("Carl", "0501234567")
    with pytest.raises(NotFoundError):
        record.edit_phone("0990000000", "0991111111")
    with pytest.raises(NotFoundError):
        record.remove_phone("0990000000")


def test_edit_and_remove_phone():
    record = make_record("Carl", "0501234567")
    record.edit_phone("0501234567", "0991111111")
    assert [p.value for p in record.phones] == ["0991111111"]
    record.remove_phone("0991111111")
    assert record.phones == []


def test_days_to_birthday_none_without_birthday():
    assert Record("Dan").days_to_birthday() is None


def test_upcoming_today_with_days_zero():
    book = AddressBook()
    book.add_record(make_record("Eve", birthday="15.06.1990"))
    book.add_record(make_record("Fay", birthday="16.06.1990"))
    result = book.upcoming_birthdays(0, today=date(2025, 6, 15))
    assert [r.name.value for r in result] == ["Eve"]


def test_upcoming_wraps_december_to_january():
    book = AddressBook()
    book.add_record(make_record("Gus", birthday="02.01.1990"))
    book.add_record(make_record("Hal", birthday="30.12.1990"))
    result = book.upcoming_birthdays(7, today=date(2025, 12, 29))
    assert [r.name.value for r in result] == ["Hal", "Gus"]


def test_feb_29_in_non_leap_year():
    record = make_record("Ivy", birthday="29.02.2000")
    assert record.days_to_birthday(today=date(2025, 2, 27)) == 1
    assert record.days_to_birthday(today=date(2025, 2, 28)) == 0
    assert record.days_to_birthday(today=date(2024, 2, 29)) == 0


@pytest.mark.parametrize("bad", ["5", None, -1, True, 3.5])
def test_upcoming_bad_days(bad):
    with pytest.raises(ValidationError):
        AddressBook().upcoming_birthdays(bad)


def test_pickle_round_trip(book):
    restored = pickle.loads(pickle.dumps(book))
    assert isinstance(restored, AddressBook)
    assert restored.get_record("alice").phones == book.get_record("Alice").phones
    assert set(restored) == set(book)
