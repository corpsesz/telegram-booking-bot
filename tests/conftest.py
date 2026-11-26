"""Общие настройки тестов: отдельная временная база вместо рабочей.

Тесты никогда не подключаются к data/bot.sqlite3: путь к базе подменяется на
временный файл в pytest-каталоге (tmp_path) на время каждого теста.
"""

import asyncio
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.config import settings
from bot.database.db import init_db

# Рабочая база — запоминаем ДО подмены пути, чтобы потом убедиться,
# что тесты её не тронули.
REAL_DB_PATH = settings.db_path


def _real_db_state() -> tuple[int, int] | None:
    """Размер и время изменения рабочей базы (None — если файла нет)."""
    if not REAL_DB_PATH.exists():
        return None
    stat = REAL_DB_PATH.stat()
    return (stat.st_size, stat.st_mtime_ns)


@pytest.fixture(autouse=True)
def temp_database(tmp_path):
    """На время теста подменяет путь к базе на временный файл."""
    db_path = tmp_path / "test.sqlite3"
    assert db_path != REAL_DB_PATH, "Тесты не должны использовать рабочую базу"

    original = settings.db_path
    settings.db_path = db_path
    asyncio.run(init_db(db_path))
    try:
        yield db_path
    finally:
        settings.db_path = original


@pytest.fixture(scope="session", autouse=True)
def real_database_untouched():
    """После сессии проверяет, что рабочая база не изменилась."""
    before = _real_db_state()
    yield
    after = _real_db_state()
    assert before == after, "Рабочая база была изменена во время тестов!"
