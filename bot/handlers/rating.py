from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from history_bot.bot.keyboards import back_to_menu_keyboard
from history_bot.bot.message_utils import answer_and_delete_source
from history_bot.services import rating_service, user_service
from history_bot.sheets.cache import SheetsCache
from history_bot.sheets.sheets_repo import SheetsRepo


router = Router()


@router.message(Command("rating"))
async def command_rating(
    message: Message,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    user = await user_service.get_or_create_user(message.from_user, repo, cache)
    rating_text = rating_service.get_rating_text(
        cache,
        current_tg_id=user["tg_id"],
        limit=10,
    )

    await message.answer(
        rating_text,
        reply_markup=back_to_menu_keyboard(),
    )


@router.callback_query(F.data == "menu:rating")
async def show_rating(
    callback: CallbackQuery,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    user = await user_service.get_or_create_user(callback.from_user, repo, cache)
    rating_text = rating_service.get_rating_text(
        cache,
        current_tg_id=user["tg_id"],
        limit=10,
    )

    await answer_and_delete_source(
        callback.message,
        rating_text,
        reply_markup=back_to_menu_keyboard(),
    )
    await callback.answer()
