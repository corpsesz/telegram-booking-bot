"""Тесты логики бронирования: запись, занятый слот, отмена, освобождение слота.

База — временная (см. tests/conftest.py), рабочая data/bot.sqlite3 не
затрагивается.
"""

import asyncio
import sqlite3
from datetime import date, time

from bot.database.bookings import create_booking, delete_booking, get_user_bookings

USER_A = 111111
USER_B = 222222

SLOT_DATE = date(2026, 11, 27)
SLOT_TIME = time(13, 0)
OTHER_TIME = time(16, 0)


def run(coro):
    """Запускает асинхронный вызов (pytest-asyncio не требуется)."""
    return asyncio.run(coro)


def read_rows(db_path) -> list[tuple]:
    """Читает все записи из базы напрямую (без кода бота)."""
    db = sqlite3.connect(db_path)
    try:
        rows = db.execute(
            """
            SELECT id, telegram_id, service_name, slot_date, slot_time, created_at
            FROM bookings
            ORDER BY id
            """
        ).fetchall()
    finally:
        db.close()
    return rows


def test_booking_is_saved_to_database(temp_database):
    """Запись сохраняется: telegram_id, услуга, дата, время и время создания."""
    result = run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))

    assert result.status == "created"
    assert result.booking_id is not None

    rows = read_rows(temp_database)
    assert len(rows) == 1

    row = rows[0]
    assert row[0] == result.booking_id
    assert row[1] == USER_A
    assert row[2] == "Консультация"
    assert row[3] == "2026-11-27"
    assert row[4] == "13:00"
    assert row[5], "created_at не должен быть пустым"


def test_occupied_slot_is_rejected(temp_database):
    """Второй пользователь не может занять уже занятый слот."""
    first = run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))
    second = run(create_booking(USER_B, "Окрашивание", SLOT_DATE, SLOT_TIME))

    assert first.status == "created"
    assert second.status == "taken"
    assert second.owner_telegram_id == USER_A
    assert len(read_rows(temp_database)) == 1, "В базе должна остаться одна запись"


def test_same_user_cannot_book_occupied_slot(temp_database):
    """Повторная запись того же пользователя на тот же слот тоже отклоняется."""
    run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))
    repeat = run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))

    assert repeat.status == "taken"
    assert repeat.owner_telegram_id == USER_A
    assert len(read_rows(temp_database)) == 1


def test_other_slot_on_same_day_stays_available(temp_database):
    """Занятый слот не блокирует другие слоты той же даты."""
    run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))
    other = run(create_booking(USER_B, "Консультация", SLOT_DATE, OTHER_TIME))

    assert other.status == "created"
    assert len(read_rows(temp_database)) == 2


def test_user_can_cancel_own_booking(temp_database):
    """Свою запись отменить можно — запись удаляется из базы."""
    created = run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))

    status = run(delete_booking(created.booking_id, USER_A))

    assert status == "deleted"
    assert read_rows(temp_database) == []


def test_cannot_cancel_foreign_booking(temp_database):
    """Чужую запись отменить нельзя: Telegram ID не совпадает."""
    created = run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))

    status = run(delete_booking(created.booking_id, USER_B))

    assert status == "not_owner"

    rows = read_rows(temp_database)
    assert len(rows) == 1
    assert rows[0][1] == USER_A, "Чужая запись должна остаться на месте"


def test_cancelling_unknown_booking(temp_database):
    """Отмена несуществующей записи не проходит и ничего не удаляет."""
    status = run(delete_booking(9999, USER_A))

    assert status == "not_found"
    assert read_rows(temp_database) == []


def test_slot_is_free_again_after_cancellation(temp_database):
    """После отмены слот снова свободен — его может занять другой пользователь."""
    created = run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))
    run(delete_booking(created.booking_id, USER_A))

    again = run(create_booking(USER_B, "Окрашивание", SLOT_DATE, SLOT_TIME))

    assert again.status == "created"

    rows = read_rows(temp_database)
    assert len(rows) == 1
    assert rows[0][1] == USER_B
    assert rows[0][3] == "2026-11-27"
    assert rows[0][4] == "13:00"


def test_user_bookings_contain_only_own_records(temp_database):
    """Запрос записей пользователя не возвращает чужие записи."""
    run(create_booking(USER_A, "Консультация", SLOT_DATE, SLOT_TIME))
    run(create_booking(USER_A, "Окрашивание", SLOT_DATE, OTHER_TIME))
    run(create_booking(USER_B, "Базовая стрижка", SLOT_DATE, time(10, 0)))

    own = run(get_user_bookings(USER_A))
    foreign = run(get_user_bookings(USER_B))

    assert len(own) == 2
    assert all(item.telegram_id == USER_A for item in own)
    assert {item.service_name for item in own} == {"Консультация", "Окрашивание"}

    assert len(foreign) == 1
    assert foreign[0].telegram_id == USER_B
    assert foreign[0].service_name == "Базовая стрижка"
