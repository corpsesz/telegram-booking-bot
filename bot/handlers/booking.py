"""Подтверждение записи, список своих записей, отмена записи."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message

from bot.catalog import parse_index, service_name
from bot.database.bookings import (
    Booking,
    create_booking,
    delete_booking,
    get_user_bookings,
)
from bot.dates import full_label, parse_date
from bot.keyboards import (
    CANCEL_PREFIX,
    CONFIRM_PREFIX,
    booking_confirmed_text,
    bookings_keyboard,
    confirmed_keyboard,
    slot_taken_text,
    time_choice_keyboard,
)
from bot.times import format_time, parse_time

router = Router()

NO_BOOKINGS_TEXT = "У вас пока нет записей.\nЗаписаться можно командой /start."


def _slot_label(slot_date: str) -> str:
    """Дата из базы (ISO) → ДД.ММ.ГГГГ."""
    value = parse_date(slot_date)
    return full_label(value) if value else slot_date


@router.callback_query(F.data.startswith(CONFIRM_PREFIX))
async def confirm_booking(call: CallbackQuery) -> None:
    """Сохраняет запись в базу. Если слот уже занят — сообщаем об этом."""
    if call.message is None or call.from_user is None:
        return

    # callback_data: confirm:<индекс услуги>_<ISO-дата>_<ЧЧ:ММ:СС>
    raw = call.data[len(CONFIRM_PREFIX):]
    index_raw, _, rest = raw.partition("_")
    date_raw, _, time_raw = rest.partition("_")

    index = parse_index(index_raw)
    slot_date = parse_date(date_raw)
    slot_time = parse_time(time_raw)
    name = service_name(index) if index is not None else None

    if name is None or slot_date is None or slot_time is None:
        await call.answer("Данные брони неверны", show_alert=True)
        return

    result = await create_booking(
        telegram_id=call.from_user.id,
        service_name=name,
        slot_date=slot_date,
        slot_time=slot_time,
    )

    if result.status == "created":
        await call.message.edit_text(
            booking_confirmed_text(
                name, full_label(slot_date), format_time(slot_time), result.booking_id
            ),
            reply_markup=confirmed_keyboard(),
        )
        await call.answer("Запись подтверждена")
        return

    if result.owner_telegram_id == call.from_user.id:
        # Повторное нажатие «Подтвердить запись» — запись уже есть.
        await call.answer("Вы уже записаны на это время", show_alert=True)
        return

    # Слот занял другой пользователь — предлагаем выбрать другое время.
    await call.message.edit_text(
        slot_taken_text(full_label(slot_date), format_time(slot_time)),
        reply_markup=time_choice_keyboard(date_raw, index),
    )
    await call.answer("Слот уже занят", show_alert=True)


@router.message(Command("my_bookings"))
async def show_my_bookings(message: Message) -> None:
    """Показывает записи пользователя — только по его Telegram ID."""
    user = message.from_user
    if user is None:
        return

    bookings = await get_user_bookings(user.id)

    if not bookings:
        await message.answer(NO_BOOKINGS_TEXT)
        return

    text, keyboard = _bookings_list(bookings)
    await message.answer(text, reply_markup=keyboard)


@router.callback_query(F.data.startswith(CANCEL_PREFIX))
async def cancel_booking(call: CallbackQuery) -> None:
    """Отменяет запись. Чужие записи отменить нельзя."""
    if call.message is None or call.from_user is None:
        return

    booking_id = parse_index(call.data[len(CANCEL_PREFIX):])
    if booking_id is None:
        await call.answer("Запись не найдена", show_alert=True)
        return

    status = await delete_booking(booking_id, call.from_user.id)

    if status == "not_found":
        await call.answer("Запись уже отменена", show_alert=True)
        return

    if status == "not_owner":
        await call.answer("Это не ваша запись", show_alert=True)
        return

    # Запись удалена — обновляем список в этом же сообщении.
    bookings = await get_user_bookings(call.from_user.id)
    if not bookings:
        await call.message.edit_text(NO_BOOKINGS_TEXT)
    else:
        text, keyboard = _bookings_list(bookings)
        await call.message.edit_text(text, reply_markup=keyboard)

    await call.answer("Запись отменена")


def _bookings_list(bookings: list[Booking]) -> tuple[str, InlineKeyboardMarkup]:
    """Текст списка записей и кнопки «Отменить» для каждой."""
    lines = ["Ваши записи:", ""]
    lines.extend(_booking_line(item) for item in bookings)
    return (
        "\n".join(lines),
        bookings_keyboard([item.id for item in bookings]),
    )


def _booking_line(item: Booking) -> str:
    """Строка одной записи для списка."""
    return (
        f"• {item.service_name} — {_slot_label(item.slot_date)} "
        f"в {item.slot_time} (запись №{item.id})"
    )
