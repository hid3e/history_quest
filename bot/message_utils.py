import logging

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message


async def answer_and_delete_source(
    message: Message | None,
    text: str,
    reply_markup=None,
) -> Message | None:
    if message is None:
        return None

    new_message = await message.answer(text, reply_markup=reply_markup)

    try:
        await message.delete()
    except TelegramBadRequest:
        logging.debug("Could not delete old bot message", exc_info=True)
    except Exception:
        logging.debug("Unexpected error while deleting old bot message", exc_info=True)

    return new_message
