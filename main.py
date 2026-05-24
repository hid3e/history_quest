import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError
from aiogram.fsm.storage.memory import MemoryStorage

from history_bot.bot.commands import set_bot_commands
from history_bot.bot.handlers import admin, menu, profile, quiz, rating, start
from history_bot.config import get_config
from history_bot.services import quiz_service
from history_bot.sheets.cache import SheetsCache
from history_bot.sheets.sheets_client import get_spreadsheet
from history_bot.sheets.sheets_repo import SheetsRepo


async def main() -> None:
    logging.basicConfig(level=logging.INFO)

    try:
        quiz_service.validate_questions()
    except ValueError as exc:
        logging.error("%s", exc)
        raise RuntimeError("Questions validation failed. Fix history_bot/data/questions.py.") from exc

    config = get_config()
    spreadsheet = get_spreadsheet(config)

    repo = SheetsRepo(spreadsheet)
    cache = SheetsCache(repo)
    await cache.load_all()

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    dp["config"] = config
    dp["repo"] = repo
    dp["cache"] = cache

    dp.include_router(start.router)
    dp.include_router(admin.router)
    dp.include_router(menu.router)
    dp.include_router(quiz.router)
    dp.include_router(profile.router)
    dp.include_router(rating.router)

    try:
        await set_bot_commands(bot)
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    except TelegramNetworkError as exc:
        raise RuntimeError(
            "Could not connect to Telegram API. Check internet access to "
            "https://api.telegram.org."
        ) from exc
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
