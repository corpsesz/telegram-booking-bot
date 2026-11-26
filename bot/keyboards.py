"""Тексты экранов и инлайн-клавиатуры."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.catalog import SERVICES
from bot.dates import DATE_PREFIX, button_label, upcoming_dates
from bot.times import TEST_TIMES, TIME_PREFIX, format_time

START_TEXT = (
    "Привет! Это учебный booking-bot.\n"
    "Клиентская логика пока не реализована."
)

SERVICES_TEXT = "Наши услуги:\n\n" + "\n".join(
    f"• {name} — {duration} — {price}" for name, duration, price in SERVICES
)

# Префикс callback_data для кнопок выбора услуги.
SERVICE_PREFIX = "service:"

# Префикс callback_data для кнопки подтверждения записи.
CONFIRM_PREFIX = "confirm:"

# Префикс callback_data для кнопки отмены записи.
CANCEL_PREFIX = "cancel:"


def selected_text(name: str) -> str:
    """Текст экрана подтверждения выбора услуги."""
    return f"Вы выбрали: {name}"


def date_selected_text(value_label: str) -> str:
    """Текст экрана выбранной даты (перед выбором времени)."""
    return f"Вы выбрали дату: {value_label}"


def booking_summary_text(name: str, date_label: str, time_label: str) -> str:
    """Итоговый текст: услуга, дата и время (ещё без записи в базе)."""
    return (
        f"Вы выбрали: {name}\n"
        f"Дата: {date_label}\n"
        f"Время: {time_label}"
    )


def booking_confirmed_text(
    name: str, date_label: str, time_label: str, booking_id: int
) -> str:
    """Текст после успешного подтверждения записи."""
    return (
        "Запись подтверждена!\n\n"
        f"Услуга: {name}\n"
        f"Дата: {date_label}\n"
        f"Время: {time_label}\n"
        f"Номер записи: {booking_id}"
    )


def slot_taken_text(date_label: str, time_label: str) -> str:
    """Текст, если слот уже занят другим пользователем."""
    return (
        f"Слот {date_label} в {time_label} уже занят.\n"
        "Выберите другое время:"
    )


def start_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура стартового экрана."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Посмотреть услуги", callback_data="services")]
        ]
    )


def services_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура списка услуг: каждая услуга отдельной кнопкой + «Назад»."""
    rows = [
        [
            InlineKeyboardButton(
                text=f"{name} — {duration} — {price}",
                callback_data=f"{SERVICE_PREFIX}{index}",
            )
        ]
        for index, (name, duration, price) in enumerate(SERVICES)
    ]
    rows.append([InlineKeyboardButton(text="Назад", callback_data="back")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def date_choice_keyboard(service_index: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора даты: 3 ближайшие даты + «Назад» к выбору услуги.

    В callback_data кладём полную дату (ISO) и индекс услуги, чтобы после
    подтверждения можно было вернуться на нужный экран без хранения состояния.
    """
    rows = [
        [
            InlineKeyboardButton(
                text=button_label(value),
                callback_data=f"{DATE_PREFIX}{value.isoformat()}:{service_index}",
            )
        ]
        for value in upcoming_dates()
    ]
    rows.append(
        [InlineKeyboardButton(text="Назад", callback_data="back_to_services")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def time_choice_keyboard(date_iso: str, service_index: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора времени + «Назад» к выбору даты.

    Разделитель — «_», потому что само время в ISO-формате содержит «:».
    Формат: time:<ISO-дата>_<индекс услуги>_<ЧЧ:ММ:СС>
    """
    rows = [
        [
            InlineKeyboardButton(
                text=format_time(value),
                callback_data=f"{TIME_PREFIX}{date_iso}_{service_index}_{value.isoformat()}",
            )
        ]
        for value in TEST_TIMES
    ]
    rows.append(
        [InlineKeyboardButton(text="Назад", callback_data=f"back_to_dates:{service_index}")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def booking_summary_keyboard(
    date_iso: str, service_index: int, time_iso: str
) -> InlineKeyboardMarkup:
    """Итоговый экран: «Подтвердить запись» и «Назад» к выбору времени.

    Формат callback_data: confirm:<индекс услуги>_<ISO-дата>_<ЧЧ:ММ:СС>
    """
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Подтвердить запись",
                    callback_data=f"{CONFIRM_PREFIX}{service_index}_{date_iso}_{time_iso}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Назад",
                    callback_data=f"back_to_times:{date_iso}_{service_index}",
                )
            ],
        ]
    )


def confirmed_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура после успешного подтверждения: вернуться в начало."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="В начало", callback_data="back")]]
    )


def bookings_keyboard(booking_ids: list[int]) -> InlineKeyboardMarkup:
    """Кнопка «Отменить» для каждой записи в списке /my_bookings."""
    rows = [
        [InlineKeyboardButton(text="Отменить", callback_data=f"{CANCEL_PREFIX}{bid}")]
        for bid in booking_ids
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)
