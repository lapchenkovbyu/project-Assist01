"""Contact commands: add, edit, delete, search, birthdays, listing."""

from __future__ import annotations

from personal_assistant.cli import Context, command, input_error, require
from personal_assistant.contacts import Record
from personal_assistant.exceptions import ValidationError
from personal_assistant.tables import format_table

DEFAULT_BIRTHDAY_DAYS = 7
CLEARABLE = ("email", "birthday", "address")


def contacts_table(records: list[Record]) -> str:
    """Render contacts as an aligned table (or a hint when empty)."""
    if not records:
        return "No contacts found."
    rows = [
        [
            str(record.name),
            ", ".join(str(phone) for phone in record.phones) or "-",
            str(record.email or "-"),
            str(record.birthday or "-"),
            str(record.address or "-"),
        ]
        for record in records
    ]
    return format_table(["Name", "Phones", "Email", "Birthday", "Address"], rows)


@command("add", 'add <name> [phone ...] - add a contact (quote names: "Ann Lee")', True)
@input_error
def cmd_add(args: list[str], ctx: Context) -> str:
    require(args, 1, "add <name> [phone ...]  e.g. add John 0501234567")
    record = Record(args[0])
    for phone in args[1:]:
        record.add_phone(phone)
    ctx.book.add_record(record)
    return f"Contact '{record.name}' added."


@command("add-phone", "add-phone <name> <phone> - add a phone", True)
@input_error
def cmd_add_phone(args: list[str], ctx: Context) -> str:
    require(args, 2, "add-phone <name> <phone>")
    ctx.book.get_record(args[0]).add_phone(args[1])
    return "Phone added."


@command("edit-phone", "edit-phone <name> <old> <new> - change a phone", True)
@input_error
def cmd_edit_phone(args: list[str], ctx: Context) -> str:
    require(args, 3, "edit-phone <name> <old phone> <new phone>")
    ctx.book.get_record(args[0]).edit_phone(args[1], args[2])
    return "Phone updated."


@command("remove-phone", "remove-phone <name> <phone> - remove a phone", True)
@input_error
def cmd_remove_phone(args: list[str], ctx: Context) -> str:
    require(args, 2, "remove-phone <name> <phone>")
    ctx.book.get_record(args[0]).remove_phone(args[1])
    return "Phone removed."


@command("set-email", "set-email <name> <email> - set or change the email", True)
@input_error
def cmd_set_email(args: list[str], ctx: Context) -> str:
    require(args, 2, "set-email <name> <email>")
    ctx.book.get_record(args[0]).set_email(args[1])
    return "Email saved."


@command("set-birthday", "set-birthday <name> <DD.MM.YYYY> - set the birthday", True)
@input_error
def cmd_set_birthday(args: list[str], ctx: Context) -> str:
    require(args, 2, "set-birthday <name> <DD.MM.YYYY>")
    ctx.book.get_record(args[0]).set_birthday(args[1])
    return "Birthday saved."


@command("set-address", "set-address <name> <address...> - set the address", True)
@input_error
def cmd_set_address(args: list[str], ctx: Context) -> str:
    require(args, 2, "set-address <name> <address>  e.g. set-address John Kyiv, Main 1")
    ctx.book.get_record(args[0]).set_address(" ".join(args[1:]))
    return "Address saved."


@command("clear", "clear <name> email|birthday|address - remove that field", True)
@input_error
def cmd_clear(args: list[str], ctx: Context) -> str:
    require(args, 2, "clear <name> email|birthday|address")
    field = args[1].lower()
    if field not in CLEARABLE:
        raise ValidationError(f"Field must be one of: {', '.join(CLEARABLE)}.")
    record = ctx.book.get_record(args[0])
    getattr(record, f"remove_{field}")()
    return f"{field.capitalize()} removed."


@command("show", "show <name> - show one contact")
@input_error
def cmd_show(args: list[str], ctx: Context) -> str:
    require(args, 1, "show <name>")
    return contacts_table([ctx.book.get_record(args[0])])


@command("all", "all - show all contacts")
@input_error
def cmd_all(args: list[str], ctx: Context) -> str:
    if not ctx.book.data:
        return "The address book is empty."
    return contacts_table(sorted(ctx.book.values(), key=lambda r: str(r.name).lower()))


@command("find", "find <text> - search contacts by name, phone or email")
@input_error
def cmd_find(args: list[str], ctx: Context) -> str:
    require(args, 1, "find <text>")
    return contacts_table(ctx.book.find(" ".join(args)))


@command("delete", "delete <name> - delete a contact", True)
@input_error
def cmd_delete(args: list[str], ctx: Context) -> str:
    require(args, 1, "delete <name>")
    ctx.book.delete(args[0])
    return "Contact deleted."


@command(
    "birthdays",
    f"birthdays [days] - birthdays within N days (default {DEFAULT_BIRTHDAY_DAYS})",
)
@input_error
def cmd_birthdays(args: list[str], ctx: Context) -> str:
    raw = args[0] if args else str(DEFAULT_BIRTHDAY_DAYS)
    try:
        days = int(raw)
    except ValueError:
        raise ValidationError("Days must be a whole number.") from None
    records = ctx.book.upcoming_birthdays(days)
    if not records:
        return f"No birthdays in the next {days} days."
    rows = [[str(r.name), str(r.birthday), str(r.days_to_birthday())] for r in records]
    return format_table(["Name", "Birthday", "Days left"], rows)
