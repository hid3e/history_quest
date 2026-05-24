from html import escape


MAIN_MENU_TEXT = (
    "📚 <b>History Quest</b>\n\n"
    "<i>Историческая викторина по России и миру XX века.</i>\n\n"
    "Выберите действие:"
)

CHOOSE_SECTION_TEXT = (
    "🧠 <b>Выберите раздел</b>\n\n"
    "<i>Можно пройти тест по конкретной теме или запустить случайный тест.</i>"
)
CHOOSE_TOPIC_TEXT = (
    "📚 <b>Выберите тему теста</b>\n\n"
    "<i>Бот выберет до 10 вопросов и постарается не повторять уже виденные.</i>"
)
TOPIC_NOT_FOUND_TEXT = "⚠️ <b>Тема не найдена.</b>"
SECTION_NOT_FOUND_TEXT = "⚠️ <b>Раздел не найден.</b>"
NO_QUESTIONS_TEXT = "📭 <b>В этой теме пока нет вопросов.</b>"
NO_RANDOM_QUESTIONS_TEXT = "📭 <b>В базе пока нет вопросов для случайного теста.</b>"
TEST_LOST_TEXT = (
    "⚠️ <b>Текущий тест не найден.</b>\n\n"
    "<i>Можно начать новый тест из меню.</i>"
)
OLD_BUTTON_TEXT = (
    "⚠️ <b>Эта кнопка уже устарела.</b>\n\n"
    "<i>Начните новый тест или продолжите текущий из меню.</i>"
)
SAVE_ERROR_TEXT = (
    "⚠️ <b>Не удалось сохранить ответ.</b>\n\n"
    "<i>Попробуйте нажать ответ еще раз чуть позже. Баллы за этот ответ не начислены.</i>"
)
FINISH_SAVE_ERROR_TEXT = (
    "⚠️ <b>Не удалось сохранить результат теста.</b>\n\n"
    "<i>Баллы не будут начислены повторно. Попробуйте пройти тест заново позже.</i>"
)

HELP_TEXT = (
    "ℹ️ <b>Помощь</b>\n\n"
    "Это бот для квизов по истории России и мира XX века.\n\n"
    "<b>/menu</b> - главное меню\n"
    "<b>/quiz</b> - пройти тест\n"
    "<b>/profile</b> - мой профиль\n"
    "<b>/rating</b> - рейтинг игроков\n\n"
    "<i>Выберите тему, отвечайте на вопросы и набирайте баллы.</i>\n\n"
    "@femerling - техподдержка"
)

def escape_html(text) -> str:
    return escape(str(text or ""), quote=False)


def format_welcome(user: dict) -> str:
    name = escape_html(user.get("first_name") or user.get("username") or "друг")
    return (
        f"👋 Привет, <b>{name}</b>!\n\n"
        "📚 <b>History Quest</b>\n\n"
        "<i>Историческая викторина по России и миру XX века.</i>\n\n"
        "Выберите действие:"
    )


def format_question(
    topic_title: str,
    current_index: int,
    total_questions: int,
    question: dict,
) -> str:
    return (
        f"🧠 <b>Вопрос {current_index} из {total_questions}</b>\n"
        f"<i>{escape_html(topic_title)}</i>\n\n"
        f"{escape_html(question['text'])}\n\n"
        "<i>Выберите один вариант ответа:</i>"
    )


def format_topics(section_title: str) -> str:
    return (
        f"📚 <b>{escape_html(section_title)}</b>\n\n"
        "<i>Выберите тему для теста.</i>"
    )


def format_answer_result(answer_result: dict, earned_points: int) -> str:
    explanation = escape_html(
        answer_result.get("explanation") or "Пояснение пока не добавлено."
    )

    if answer_result["is_correct"]:
        return (
            "✅ <b>Правильно!</b>\n"
            f"+<b>{earned_points}</b> баллов\n\n"
            f"<i>{explanation}</i>"
        )

    correct_option = escape_html(answer_result["correct_option"])
    return (
        "❌ <b>Неправильно.</b>\n"
        f"<b>Правильный ответ:</b> {correct_option}\n\n"
        f"<i>{explanation}</i>"
    )


def format_test_result(result: dict) -> str:
    return (
        "🎉 <b>Тест завершен!</b>\n\n"
        f"<b>Правильных ответов:</b> {result['correct_answers']} / {result['total_questions']}\n"
        f"<b>Точность:</b> {result['accuracy_percent']}%\n"
        f"<b>Баллы за тест:</b> {result['points_earned']}"
    )


def format_profile(profile: dict) -> str:
    return (
        "👤 <b>Ваш профиль</b>\n\n"
        f"<b>Игрок:</b> {escape_html(profile['display_name'])}\n"
        f"<b>Баллы:</b> {profile['points']}\n"
        f"<b>Пройдено тестов:</b> {profile['tests_completed']}\n"
        f"<b>Правильные ответы:</b> {profile['correct_answers']} / {profile['total_answers']}\n"
        f"<b>Точность:</b> {profile['accuracy_percent']}%"
    )


def format_rating(rating: dict) -> str:
    top_users = rating.get("top_users", [])
    if not top_users:
        return (
            "🏆 <b>Рейтинг пока пустой.</b>\n"
            "<i>Пройдите первый тест и попадите в таблицу лидеров!</i>"
        )

    lines = ["🏆 <b>Рейтинг игроков</b>", ""]
    medals = {1: "🥇", 2: "🥈", 3: "🥉"}

    for position, user in enumerate(top_users, start=1):
        name = _format_user_name(user)
        points = int(user.get("points", 0))

        if position <= 3:
            lines.append(f"{medals[position]} <b>{position}. {name}</b> - {points} баллов")
        else:
            lines.append(f"{position}. {name} - {points} баллов")

        if position == 3 and len(top_users) > 3:
            lines.append("")

    if rating.get("current_user") and not rating.get("is_current_in_top"):
        current_user = rating["current_user"]
        lines.extend(
            [
                "",
                f"<i>Ваше место: {rating['current_position']}</i>",
                f"<b>Ваши баллы:</b> {int(current_user.get('points', 0))}",
            ]
        )

    return "\n".join(lines)


def _format_user_name(user: dict) -> str:
    return escape_html(user.get("username") or user.get("first_name") or user.get("tg_id"))
