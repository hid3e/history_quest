from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🧠 Пройти тест", callback_data="menu:quiz")],
            [InlineKeyboardButton(text="👤 Мой профиль", callback_data="menu:profile")],
            [InlineKeyboardButton(text="🏆 Рейтинг", callback_data="menu:rating")],
            [InlineKeyboardButton(text="ℹ️ Помощь", callback_data="menu:help")],
        ]
    )


def sections_keyboard(sections: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for section in sections:
        builder.button(
            text=section["title"],
            callback_data=f"section:{section['key']}",
        )
    builder.button(text="🎲 Случайный тест", callback_data="quiz:random")
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:main"))
    return builder.as_markup()


def topics_keyboard(topics: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for topic in topics:
        builder.button(
            text=topic["title"],
            callback_data=f"topic:{topic['key']}",
        )
    builder.adjust(1)
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="menu:quiz"))
    return builder.as_markup()


def answer_keyboard(options: list[str]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for index, option in enumerate(options):
        builder.button(text=option, callback_data=f"answer:{index}")
    builder.adjust(1)
    return builder.as_markup()


def next_question_keyboard(is_last_question: bool) -> InlineKeyboardMarkup:
    text = "Показать результат" if is_last_question else "Следующий вопрос"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data="quiz:next")],
        ]
    )


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ В меню", callback_data="menu:main")],
        ]
    )
