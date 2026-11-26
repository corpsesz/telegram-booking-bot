"""Работа с датами: ближайшие дни и разбор callback_data."""

from datetime import date, timedelta

DATE_PREFIX = "date:"


def upcoming_dates(count: int = 3) -> list[date]:
    """Ближайшие даты, начиная с завтрашнего дня."""
    tomorrow = date.today() + timedelta(days=1)
    return [tomorrow + timedelta(days=offset) for offset in range(count)]


def button_label(value: date) -> str:
    """Подпись кнопки: ДД.ММ."""
    return value.strftime("%d.%m")


def full_label(value: date) -> str:
    """Полная дата для текста: ДД.ММ.ГГГГ."""
    return value.strftime("%d.%m.%Y")


def parse_date(raw: str) -> date | None:
    """Разбирает дату из callback_data. None — если формат неверный."""
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None
