"""Сохранение записей (bookings) в SQLite."""

import sqlite3
from dataclasses import dataclass
from datetime import date, time

import aiosqlite

from bot.config import settings


@dataclass
class BookingResult:
    """Результат попытки занять слот."""

    status: str  # "created" | "taken"
    booking_id: int | None = None
    owner_telegram_id: int | None = None


@dataclass
class Booking:
    """Одна запись из таблицы bookings."""

    id: int
    telegram_id: int
    service_name: str
    slot_date: str
    slot_time: str
    created_at: str


async def create_booking(
    telegram_id: int,
    service_name: str,
    slot_date: date,
    slot_time: time,
) -> BookingResult:
    """Пытается создать запись на слот.

    В таблице bookings стоит UNIQUE (slot_date, slot_time), поэтому база сама
    не даёт двум пользователям занять один слот: при конфликте INSERT
    поднимает sqlite3.IntegrityError.
    """
    date_text = slot_date.isoformat()
    time_text = slot_time.strftime("%H:%M")

    async with aiosqlite.connect(settings.db_path) as db:
        try:
            cursor = await db.execute(
                """
                INSERT INTO bookings (telegram_id, service_name, slot_date, slot_time)
                VALUES (?, ?, ?, ?)
                """,
                (telegram_id, service_name, date_text, time_text),
            )
            await db.commit()
            return BookingResult(status="created", booking_id=cursor.lastrowid)
        except sqlite3.IntegrityError:
            # Слот уже занят — узнаём, кем.
            await db.rollback()
            cursor = await db.execute(
                """
                SELECT id, telegram_id FROM bookings
                WHERE slot_date = ? AND slot_time = ?
                """,
                (date_text, time_text),
            )
            row = await cursor.fetchone()
            await cursor.close()

            if row is None:
                return BookingResult(status="taken")
            return BookingResult(
                status="taken",
                booking_id=row[0],
                owner_telegram_id=row[1],
            )


async def get_user_bookings(telegram_id: int) -> list[Booking]:
    """Возвращает записи конкретного пользователя (по его Telegram ID)."""
    async with aiosqlite.connect(settings.db_path) as db:
        cursor = await db.execute(
            """
            SELECT id, telegram_id, service_name, slot_date, slot_time, created_at
            FROM bookings
            WHERE telegram_id = ?
            ORDER BY slot_date, slot_time
            """,
            (telegram_id,),
        )
        rows = await cursor.fetchall()
        await cursor.close()

    return [Booking(*row) for row in rows]


async def delete_booking(booking_id: int, telegram_id: int) -> str:
    """Удаляет запись, но только если она принадлежит telegram_id.

    Возвращает: "deleted" | "not_found" | "not_owner".
    Слот освобождается автоматически: строка удаляется, и пара
    (slot_date, slot_time) больше не занята в базе.
    """
    async with aiosqlite.connect(settings.db_path) as db:
        cursor = await db.execute(
            "SELECT telegram_id FROM bookings WHERE id = ?", (booking_id,)
        )
        row = await cursor.fetchone()
        await cursor.close()

        if row is None:
            return "not_found"
        if row[0] != telegram_id:
            return "not_owner"

        # Проверка telegram_id продублирована в самом DELETE — на случай,
        # если запись успела сменить владельца между SELECT и DELETE.
        await db.execute(
            "DELETE FROM bookings WHERE id = ? AND telegram_id = ?",
            (booking_id, telegram_id),
        )
        await db.commit()
        return "deleted"
