"""Обработчик команды /start — стартовый экран с кнопкой «Посмотреть услуги»."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.keyboards import START_TEXT, start_keyboard

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    await message.answer(START_TEXT, reply_markup=start_keyboard())
