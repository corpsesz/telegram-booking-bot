"""Тестовые времена слотов и разбор callback_data."""

from datetime import time

TIME_PREFIX = "time:"

# Пока это вымышленные слоты — реальное расписание появится позже.
TEST_TIMES = [
    time(10, 0),
    time(13, 0),
    time(16, 0),
]


def format_time(value: time) -> str:
    """ЧЧ:ММ."""
    return value.strftime("%H:%M")


def parse_time(raw: str) -> time | None:
    """Разбирает время из callback_data. None — если формат неверный."""
    try:
        return time.fromisoformat(raw)
    except ValueError:
        return None
