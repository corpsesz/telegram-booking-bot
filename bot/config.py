"""Настройки приложения, читаются из переменных окружения (.env)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Корень проекта — на два уровня выше bot/config.py
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Settings:
    """Простые настройки без внешних зависимостей."""

    def __init__(self) -> None:
        self.bot_token: str = os.getenv("BOT_TOKEN", "")

        db_path = Path(os.getenv("DB_PATH", "data/bot.sqlite3"))
        self.db_path: Path = db_path if db_path.is_absolute() else BASE_DIR / db_path

    @property
    def db_path_str(self) -> str:
        return str(self.db_path)


settings = Settings()
