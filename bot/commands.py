from aiogram import Bot
from aiogram.types import BotCommand


async def set_bot_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Запустить бота"),
            BotCommand(command="menu", description="Главное меню"),
            BotCommand(command="quiz", description="Пройти тест"),
            BotCommand(command="profile", description="Мой профиль"),
            BotCommand(command="rating", description="Рейтинг игроков"),
            BotCommand(command="help", description="Помощь"),
        ]
    )
