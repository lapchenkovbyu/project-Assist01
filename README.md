# Personal Assistant

Консольний персональний помічник: **книга контактів** (ім'я, адреса,
телефони, email, день народження) та **нотатки** з тегами. Навчальний
командний проєкт (Python, Neoversity/GoIT).

Дані зберігаються у `~/.personal_assistant/` і не втрачаються після
перезапуску. Змінна `PERSONAL_ASSISTANT_HOME` задає іншу теку (для тестів).
Працює лише на стандартній бібліотеці Python 3.10+.

## Встановлення

З Makefile (Linux, macOS; Windows через Git Bash або WSL):

```bash
make setup     # створює .venv і встановлює пакет з dev-залежностями
make start     # запуск
make test      # тести
make lint      # black --check + flake8
make format    # black
make doctor    # перевірка середовища
```

Без Makefile:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m personal_assistant     # або: assistant
```

Замість `pip install -e ".[dev]"` можна встановити dev-інструменти так: `pip install -r requirements.txt`.

## Використання

Меню з командами показується один раз при старті. Далі працює цикл
команд до `exit`/`close`. Помилки вводу не завершують програму.

Значення з пробілами беріть у подвійні лапки: `add "Ann Lee" 0501234567`.
Адреса в `set-address` лапок не потребує. Дані зберігаються на диск після
кожної команди, що щось змінює, і ще раз при виході. Без аргументів
команда показує підказку `Usage: ...`.

**Загальні**

| Команда | Опис | Приклад |
|---------|------|---------|
| `hello` | привітання | `hello` |
| `help` | список команд | `help` |
| `exit`, `close` | зберегти і вийти | `exit` |

**Контакти**

| Команда | Опис | Приклад |
|---------|------|---------|
| `add <ім'я> [телефон ...]` | додати контакт | `add "Ann Lee" 0501234567` |
| `add-phone <ім'я> <телефон>` | додати телефон | `add-phone Ann 0507654321` |
| `edit-phone <ім'я> <старий> <новий>` | змінити телефон | `edit-phone Ann 0501234567 0509999999` |
| `remove-phone <ім'я> <телефон>` | видалити телефон | `remove-phone Ann 0509999999` |
| `set-email <ім'я> <email>` | задати або змінити email | `set-email Ann ann@mail.com` |
| `set-birthday <ім'я> <DD.MM.YYYY>` | задати день народження | `set-birthday Ann 23.01.1990` |
| `set-address <ім'я> <адреса>` | задати адресу | `set-address Ann Kyiv, Khreshchatyk 1` |
| `clear <ім'я> email\|birthday\|address` | прибрати поле | `clear Ann email` |
| `show <ім'я>` | показати контакт | `show Ann` |
| `all` | усі контакти (таблиця) | `all` |
| `find <текст>` | пошук за ім'ям, телефоном, email | `find 050` |
| `delete <ім'я>` | видалити контакт | `delete Ann` |
| `birthdays [днів]` | дні народження протягом N днів (типово 7) | `birthdays 30` |

**Нотатки** (номер нотатки `<id>` видно у таблиці `notes`)

| Команда | Опис | Приклад |
|---------|------|---------|
| `note-add "<заголовок>" "<текст>" [тег ...]` | додати нотатку з тегами | `note-add "Shop list" "buy milk" food home` |
| `notes` | усі нотатки (таблиця) | `notes` |
| `note-show <id>` | нотатка повністю | `note-show 1` |
| `note-find <текст>` | пошук у заголовку, тексті, тегах | `note-find milk` |
| `note-edit <id> title\|text "<нове значення>"` | змінити нотатку | `note-edit 1 text "buy bread"` |
| `note-delete <id>` | видалити нотатку | `note-delete 1` |
| `tag-add <id> <тег>` | додати тег | `tag-add 1 urgent` |
| `tag-remove <id> <тег>` | прибрати тег | `tag-remove 1 urgent` |
| `tag-find <тег>` | нотатки з тегом | `tag-find food` |
| `notes-by-tag` | усі нотатки, відсортовані за тегами | `notes-by-tag` |

Невідома команда: програма пропонує найближчу (`difflib`), напр.
`shw` -> `Did you mean 'show'?`. Є синоніми: `list` (= `all`),
`search` (= `find`), `remove` (= `delete`), `quit`/`bye` (= `exit`),
`add-note`, `find-note`, `delete-note`.

### Формати полів контакту

Некоректне значення не зберігається: помічник показує повідомлення
про помилку, а попереднє значення поля залишається без змін.

| Поле | Формат | Приклади, що приймаються |
|------|--------|--------------------------|
| Ім'я | непорожнє, до 50 символів, хоча б одна літера; пробіли по краях обрізаються | `John`, `Олена` |
| Телефон | 10 цифр (тільки 0–9); пробіли, дефіси й дужки ігноруються; код `+380`/`380` замінюється на `0` | `0501234567`, `(050) 123-45-67`, `+380501234567` → `0501234567` |
| Email | `ім'я@домен.зона` латиницею; без крапок на краях і подвійних крапок; зберігається в нижньому регістрі | `john.doe@mail.com` |
| День народження | `DD.MM.YYYY`, з 1900 року і не в майбутньому | `23.01.1990` |
| Адреса | непорожня, до 200 символів | `Kyiv, Khreshchatyk 1` |

## Структура проєкту

```
personal_assistant/
  __main__.py     python -m personal_assistant
  cli.py          цикл команд, реєстр команд, input_error   (#5)
  commands_contacts.py, commands_notes.py  обробники команд   (#5)
  tables.py       вирівняні текстові таблиці                (#5)
  fields.py       Field, Name, Phone, Email, Birthday, Address (#2)
  exceptions.py   власні винятки                            (#2)
  contacts.py     Record, AddressBook                       (#3)
  notes.py        Note, NoteBook                            (#4)
  storage.py      збереження/завантаження (pickle)          (#1)
tests/            pytest; заглушки позначені skip
```

ООП: успадкування (`Field` -> `Name`, `Phone`, ...; `AddressBook` та
`NoteBook` від `UserDict`) і композиція (`Record` містить поля).

## Team & ownership

| # | Учасник | GitHub | Роль | Відповідальність |
|---|---------|--------|------|------------------|
| 1 | Богдан Лапченков | [@lapchenkovbyu](https://github.com/lapchenkovbyu) | Team Lead, Scrum Master | skeleton, `storage.py`, пакування, lint, CI, code review, stand-up |
| 2 | Сергій | [@serhii-spec](https://github.com/serhii-spec) | Developer | `fields.py`, `exceptions.py`, тести валідації |
| 3 | Едуард | [@gracefeel](https://github.com/gracefeel) | Developer | `contacts.py`: Record, AddressBook, пошук, дні народження |
| 4 | Ярослава | [@YaroslavaLevchenko](https://github.com/YaroslavaLevchenko) | Developer | `notes.py`: Note, NoteBook, теги, пошук, сортування |
| 5 | Олександр Білоконь | — | Developer | `cli.py`: команди, `input_error`, help, таблиці, підказки команд |

Місця для роботи позначені `# TODO(owner #N)`.

Задачі: Trello-дошка
[Personal Assistant](https://trello.com/b/p3YuCFwj/personal-assistant).
Картки підписані `[P<N> Ім'я]`; беріть картку, переносьте в
In Progress → Code Review → Done разом зі своїм PR.

## Git workflow

- Окрема гілка на задачу: `feature/<area>-<short>` (наприклад
  `feature/fields-phone`).
- PR у `main`, мінімум 1 review від Team Lead, без прямих push у `main`.
- Conventional commits: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
- Перед PR: `make format lint test`. Деталі: [CONTRIBUTING.md](CONTRIBUTING.md).
