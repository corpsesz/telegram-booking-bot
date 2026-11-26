"""Подключение к SQLite и начальная схема таблиц."""

from pathlib import Path

import aiosqlite

from bot.config import settings

# Схема: пользователи (пока не используются) и записи.
# UNIQUE (slot_date, slot_time) — база не даёт двум пользователям
# занять один и тот же слот.
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id INTEGER NOT NULL UNIQUE,
    username   TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS bookings (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    telegram_id  INTEGER NOT NULL,
    service_name TEXT NOT NULL,
    slot_date    TEXT NOT NULL,
    slot_time    TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (slot_date, slot_time)
);
"""


async def init_db(db_path: Path | None = None) -> None:
    """Создаёт файл базы (если нужно) и таблицы."""
    path = db_path or settings.db_path
    path.parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(path) as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def close_db(db: aiosqlite.Connection) -> None:
    """Закрывает соединение с базой."""
    await db.close()
