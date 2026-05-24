import asyncio
import logging

from aiogram import Bot, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from history_bot.bot.states import BroadcastStates
from history_bot.config import Config
from history_bot.sheets.cache import SheetsCache


router = Router()
BROADCAST_DELAY_SECONDS = 0.05


@router.message(Command("broadcast"))
async def command_broadcast(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    config: Config,
    cache: SheetsCache,
    bot: Bot,
) -> None:
    if not _is_admin(message, config):
        return

    if not config.admin_ids:
        await message.answer("ADMIN_IDS не настроен в .env.")
        return

    if message.reply_to_message:
        await _run_broadcast(message.reply_to_message, message, cache, bot)
        return

    text = (command.args or "").strip()
    if text:
        await _run_text_broadcast(text, message, cache, bot)
        return

    await state.set_state(BroadcastStates.waiting_message)
    await message.answer(
        "Пришлите следующим сообщением материал для рассылки.\n\n"
        "Можно отправить текст, фото, видео, GIF, стикер или другой обычный контент Telegram.\n"
        "Для отмены: /cancel_broadcast"
    )


@router.message(Command("cancel_broadcast"))
async def cancel_broadcast(
    message: Message,
    state: FSMContext,
    config: Config,
) -> None:
    if not _is_admin(message, config):
        return

    await state.clear()
    await message.answer("Рассылка отменена.")


@router.message(BroadcastStates.waiting_message)
async def handle_broadcast_message(
    message: Message,
    state: FSMContext,
    config: Config,
    cache: SheetsCache,
    bot: Bot,
) -> None:
    if not _is_admin(message, config):
        return

    await state.clear()
    await _run_broadcast(message, message, cache, bot)


async def _run_broadcast(
    source_message: Message,
    admin_message: Message,
    cache: SheetsCache,
    bot: Bot,
) -> None:
    user_ids = _get_unique_user_ids(cache)
    if not user_ids:
        await admin_message.answer("В базе пока нет пользователей для рассылки.")
        return

    status_message = await admin_message.answer(
        f"Начинаю рассылку по {len(user_ids)} пользователям..."
    )
    sent, failed = 0, 0

    for tg_id in user_ids:
        try:
            await bot.copy_message(
                chat_id=tg_id,
                from_chat_id=source_message.chat.id,
                message_id=source_message.message_id,
            )
            sent += 1
        except Exception:
            failed += 1
            logging.exception("Failed to send broadcast to %s", tg_id)
        await asyncio.sleep(BROADCAST_DELAY_SECONDS)

    await status_message.edit_text(
        "Рассылка завершена.\n\n"
        f"Отправлено: {sent}\n"
        f"Ошибок: {failed}"
    )


async def _run_text_broadcast(
    text: str,
    admin_message: Message,
    cache: SheetsCache,
    bot: Bot,
) -> None:
    user_ids = _get_unique_user_ids(cache)
    if not user_ids:
        await admin_message.answer("В базе пока нет пользователей для рассылки.")
        return

    status_message = await admin_message.answer(
        f"Начинаю текстовую рассылку по {len(user_ids)} пользователям..."
    )
    sent, failed = 0, 0

    for tg_id in user_ids:
        try:
            await bot.send_message(chat_id=tg_id, text=text, parse_mode=None)
            sent += 1
        except Exception:
            failed += 1
            logging.exception("Failed to send broadcast text to %s", tg_id)
        await asyncio.sleep(BROADCAST_DELAY_SECONDS)

    await status_message.edit_text(
        "Рассылка завершена.\n\n"
        f"Отправлено: {sent}\n"
        f"Ошибок: {failed}"
    )


def _get_unique_user_ids(cache: SheetsCache) -> list[int]:
    user_ids = []
    seen = set()
    for user in cache.get_all_users():
        tg_id = str(user.get("tg_id", "")).strip()
        if not tg_id or tg_id in seen:
            continue
        seen.add(tg_id)
        try:
            user_ids.append(int(tg_id))
        except ValueError:
            logging.warning("Invalid tg_id in users cache: %s", tg_id)
    return user_ids


def _is_admin(message: Message, config: Config) -> bool:
    return bool(message.from_user and message.from_user.id in config.admin_ids)
