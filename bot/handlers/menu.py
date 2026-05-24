from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from history_bot.bot.keyboards import back_to_menu_keyboard, main_menu_keyboard
from history_bot.bot.message_utils import answer_and_delete_source
from history_bot.data import texts
from history_bot.services import user_service
from history_bot.sheets.cache import SheetsCache
from history_bot.sheets.sheets_repo import SheetsRepo


router = Router()


@router.message(Command("menu"))
async def command_menu(
    message: Message,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    await user_service.get_or_create_user(message.from_user, repo, cache)
    await state.clear()
    await message.answer(
        texts.MAIN_MENU_TEXT,
        reply_markup=main_menu_keyboard(),
    )


@router.message(Command("help"))
async def command_help(
    message: Message,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    await user_service.get_or_create_user(message.from_user, repo, cache)
    await message.answer(
        texts.HELP_TEXT,
        reply_markup=back_to_menu_keyboard(),
    )


@router.callback_query(F.data == "menu:main")
async def show_main_menu(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await state.clear()
    await answer_and_delete_source(
        callback.message,
        texts.MAIN_MENU_TEXT,
        reply_markup=main_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:help")
async def show_help(callback: CallbackQuery) -> None:
    await answer_and_delete_source(
        callback.message,
        texts.HELP_TEXT,
        reply_markup=back_to_menu_keyboard(),
    )
    await callback.answer()
