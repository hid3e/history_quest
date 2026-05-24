from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from history_bot.bot.keyboards import back_to_menu_keyboard
from history_bot.bot.message_utils import answer_and_delete_source
from history_bot.data import texts
from history_bot.services import user_service
from history_bot.sheets.cache import SheetsCache
from history_bot.sheets.sheets_repo import SheetsRepo


router = Router()


@router.message(Command("profile"))
async def command_profile(
    message: Message,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    user = await user_service.get_or_create_user(message.from_user, repo, cache)
    profile = user_service.get_profile(user["tg_id"], cache)

    await message.answer(
        texts.format_profile(profile),
        reply_markup=back_to_menu_keyboard(),
    )


@router.callback_query(F.data == "menu:profile")
async def show_profile(
    callback: CallbackQuery,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    user = await user_service.get_or_create_user(callback.from_user, repo, cache)
    profile = user_service.get_profile(user["tg_id"], cache)

    await answer_and_delete_source(
        callback.message,
        texts.format_profile(profile),
        reply_markup=back_to_menu_keyboard(),
    )
    await callback.answer()
