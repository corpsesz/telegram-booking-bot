"""Точка входа: python -m bot"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher

from bot.config import settings
from bot.database.db import init_db
from bot.handlers.booking import router as booking_router
from bot.handlers.services import router as services_router
from bot.handlers.start import router as start_router


async def main() -> None:
    if not settings.bot_token:
        print(
            "BOT_TOKEN не задан. Скопируй .env.example в .env и вставь токен от @BotFather.",
            file=sys.stderr,
        )
        sys.exit(1)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s %(name)s: %(message)s",
    )

    await init_db()

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()
    dp.include_router(start_router)
    dp.include_router(services_router)
    dp.include_router(booking_router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
