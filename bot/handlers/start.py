from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from history_bot.bot.keyboards import main_menu_keyboard
from history_bot.data import texts
from history_bot.services import user_service
from history_bot.sheets.cache import SheetsCache
from history_bot.sheets.sheets_repo import SheetsRepo


router = Router()


@router.message(CommandStart())
async def command_start(
    message: Message,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    await state.clear()
    user = await user_service.get_or_create_user(message.from_user, repo, cache)
    await message.answer(
        texts.format_welcome(user),
        reply_markup=main_menu_keyboard(),
    )
