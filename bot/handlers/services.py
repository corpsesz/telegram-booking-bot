"""Экраны услуг, дат и времени: список, выбор, «Назад»."""

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.catalog import parse_index, service_name
from bot.dates import DATE_PREFIX, full_label, parse_date
from bot.keyboards import (
    SERVICES_TEXT,
    SERVICE_PREFIX,
    START_TEXT,
    booking_summary_keyboard,
    booking_summary_text,
    date_choice_keyboard,
    date_selected_text,
    selected_text,
    services_keyboard,
    start_keyboard,
    time_choice_keyboard,
)
from bot.times import TIME_PREFIX, format_time, parse_time

router = Router()


@router.callback_query(F.data == "services")
async def show_services(call: CallbackQuery) -> None:
    """Показываем список услуг вместо стартового экрана."""
    if call.message is None:
        return
    await call.message.edit_text(SERVICES_TEXT, reply_markup=services_keyboard())
    await call.answer()


@router.callback_query(F.data.startswith(SERVICE_PREFIX))
async def choose_service(call: CallbackQuery) -> None:
    """Пользователь выбрал услугу — показываем ближайшие даты."""
    if call.message is None:
        return

    index = parse_index(call.data[len(SERVICE_PREFIX):])
    if index is None:
        await call.answer("Услуга не найдена", show_alert=True)
        return

    name = service_name(index)
    if name is None:
        await call.answer("Услуга не найдена", show_alert=True)
        return

    await call.message.edit_text(
        selected_text(name), reply_markup=date_choice_keyboard(index)
    )
    await call.answer()


@router.callback_query(F.data.startswith(DATE_PREFIX))
async def choose_date(call: CallbackQuery) -> None:
    """Пользователь выбрал дату — показываем тестовые времена."""
    if call.message is None:
        return

    # callback_data: date:<ISO-дата>:<индекс услуги>
    raw = call.data[len(DATE_PREFIX):]
    date_raw, _, index_raw = raw.partition(":")
    value = parse_date(date_raw)
    if value is None:
        await call.answer("Дата не найдена", show_alert=True)
        return

    index = parse_index(index_raw)
    if index is None:
        index = 0

    await call.message.edit_text(
        date_selected_text(full_label(value)),
        reply_markup=time_choice_keyboard(date_raw, index),
    )
    await call.answer()


@router.callback_query(F.data.startswith(TIME_PREFIX))
async def choose_time(call: CallbackQuery) -> None:
    """Пользователь выбрал время — показываем итог: услуга, дата, время."""
    if call.message is None:
        return

    # callback_data: time:<ISO-дата>_<индекс услуги>_<ЧЧ:ММ:СС>
    raw = call.data[len(TIME_PREFIX):]
    date_raw, _, rest = raw.partition("_")
    index_raw, _, time_raw = rest.partition("_")

    value = parse_time(time_raw)
    day = parse_date(date_raw)
    if value is None or day is None:
        await call.answer("Время не найдено", show_alert=True)
        return

    index = parse_index(index_raw)
    if index is None:
        index = 0

    name = service_name(index)
    if name is None:
        await call.answer("Услуга не найдена", show_alert=True)
        return

    await call.message.edit_text(
        booking_summary_text(name, full_label(day), format_time(value)),
        reply_markup=booking_summary_keyboard(date_raw, index, value.isoformat()),
    )
    await call.answer()


@router.callback_query(F.data.startswith("back_to_times"))
async def back_to_times(call: CallbackQuery) -> None:
    """Возврат с итогового экрана к выбору времени."""
    if call.message is None:
        return

    rest = call.data.split(":", 1)[1] if ":" in call.data else ""
    date_raw, _, index_raw = rest.partition("_")

    day = parse_date(date_raw)
    if day is None:
        await call.answer("Дата не найдена", show_alert=True)
        return

    index = parse_index(index_raw)
    if index is None:
        index = 0

    await call.message.edit_text(
        date_selected_text(full_label(day)),
        reply_markup=time_choice_keyboard(date_raw, index),
    )
    await call.answer()


@router.callback_query(F.data.startswith("back_to_dates"))
async def back_to_dates(call: CallbackQuery) -> None:
    """Возврат с выбора времени к списку дат."""
    if call.message is None:
        return

    raw = call.data.split(":", 1)[1] if ":" in call.data else ""
    index = parse_index(raw)
    if index is None:
        index = 0

    name = service_name(index)
    if name is None:
        await call.answer("Услуга не найдена", show_alert=True)
        return

    await call.message.edit_text(
        selected_text(name), reply_markup=date_choice_keyboard(index)
    )
    await call.answer()


@router.callback_query(F.data == "back_to_services")
async def back_to_services(call: CallbackQuery) -> None:
    """Возврат с выбора даты к списку услуг."""
    if call.message is None:
        return
    await call.message.edit_text(SERVICES_TEXT, reply_markup=services_keyboard())
    await call.answer()


@router.callback_query(F.data == "back")
async def go_back(call: CallbackQuery) -> None:
    """Возврат с экрана услуг на стартовый экран."""
    if call.message is None:
        return
    await call.message.edit_text(START_TEXT, reply_markup=start_keyboard())
    await call.answer()
