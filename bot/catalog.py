"""Каталог услуг и работа с его индексами."""

# Вымышленные услуги: название, длительность, цена.
SERVICES = [
    ("Консультация", "30 мин", "500 ₽"),
    ("Базовая стрижка", "60 мин", "1500 ₽"),
    ("Окрашивание", "120 мин", "3500 ₽"),
]


def parse_index(raw: str) -> int | None:
    """Безопасно разбирает целое число (индекс услуги или id записи)."""
    try:
        return int(raw)
    except ValueError:
        return None


def service_name(index: int) -> str | None:
    """Возвращает название услуги по индексу."""
    if 0 <= index < len(SERVICES):
        return SERVICES[index][0]
    return None
