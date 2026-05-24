import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from history_bot.bot import keyboards
from history_bot.bot.message_utils import answer_and_delete_source
from history_bot.bot.states import QuizStates
from history_bot.data import texts
from history_bot.services import points_service, quiz_service, user_service
from history_bot.sheets.cache import SheetsCache
from history_bot.sheets.sheets_repo import SheetsRepo


router = Router()


@router.message(Command("quiz"))
async def command_quiz(
    message: Message,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    await user_service.get_or_create_user(message.from_user, repo, cache)
    await state.clear()

    await message.answer(
        texts.CHOOSE_SECTION_TEXT,
        reply_markup=keyboards.sections_keyboard(quiz_service.get_sections()),
    )


@router.callback_query(F.data == "menu:quiz")
async def show_sections(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()

    await answer_and_delete_source(
        callback.message,
        texts.CHOOSE_SECTION_TEXT,
        reply_markup=keyboards.sections_keyboard(quiz_service.get_sections()),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("section:"))
async def show_topics(callback: CallbackQuery) -> None:
    section_key = callback.data.split(":", 1)[1]
    section = quiz_service.get_section(section_key)

    if section is None:
        await answer_and_delete_source(
            callback.message,
            texts.SECTION_NOT_FOUND_TEXT,
            reply_markup=keyboards.back_to_menu_keyboard(),
        )
        await callback.answer()
        return

    topics = quiz_service.get_topics_by_section(section_key)
    await answer_and_delete_source(
        callback.message,
        texts.format_topics(section["title"]),
        reply_markup=keyboards.topics_keyboard(topics),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("topic:"))
async def start_quiz(
    callback: CallbackQuery,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    topic_key = callback.data.split(":", 1)[1]
    user = await user_service.get_or_create_user(callback.from_user, repo, cache)
    test = quiz_service.create_test_for_user(topic_key, user["tg_id"], cache)

    if not test:
        await answer_and_delete_source(
            callback.message,
            texts.TOPIC_NOT_FOUND_TEXT,
            reply_markup=keyboards.back_to_menu_keyboard(),
        )
        await callback.answer()
        return

    if not test["questions"]:
        await answer_and_delete_source(
            callback.message,
            texts.NO_QUESTIONS_TEXT,
            reply_markup=keyboards.back_to_menu_keyboard(),
        )
        await callback.answer()
        return

    await _start_test(callback, state, test)


@router.callback_query(F.data == "quiz:random")
async def start_random_quiz(
    callback: CallbackQuery,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    user = await user_service.get_or_create_user(callback.from_user, repo, cache)
    test = quiz_service.create_random_test_for_user(user["tg_id"], cache)

    if not test["questions"]:
        await answer_and_delete_source(
            callback.message,
            texts.NO_RANDOM_QUESTIONS_TEXT,
            reply_markup=keyboards.back_to_menu_keyboard(),
        )
        await callback.answer()
        return

    await _start_test(callback, state, test)


async def _start_test(
    callback: CallbackQuery,
    state: FSMContext,
    test: dict,
) -> None:
    await state.set_state(QuizStates.in_progress)
    await state.update_data(
        topic_key=test["topic_key"],
        topic_title=test["topic_title"],
        questions=test["questions"],
        current_index=0,
        correct_answers=0,
        points=0,
        awaiting_answer=True,
    )

    await _send_current_question(callback.message, state, delete_source=True)
    await callback.answer()


@router.callback_query(QuizStates.in_progress, F.data.startswith("answer:"))
async def handle_answer(
    callback: CallbackQuery,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    selected_index = int(callback.data.split(":", 1)[1])
    data = await state.get_data()

    if not data.get("awaiting_answer", False):
        await callback.answer("Эта кнопка уже устарела.", show_alert=True)
        return

    question = quiz_service.get_current_question(data)

    if question is None:
        await _show_lost_test(callback, state)
        return

    answer_result = quiz_service.check_answer(question, selected_index)
    earned_points = points_service.calculate_points(
        question,
        answer_result["is_correct"],
    )

    user = await user_service.get_or_create_user(callback.from_user, repo, cache)
    user_question = quiz_service.create_user_question_record(
        user["tg_id"],
        question,
        answer_result["is_correct"],
    )

    try:
        saved_user_question = await repo.insert_user_question(user_question)
    except Exception:
        logging.exception("Failed to save user question")
        await callback.message.answer(texts.SAVE_ERROR_TEXT)
        await callback.answer("Не удалось сохранить ответ. Попробуйте еще раз.", show_alert=True)
        return

    await cache.add_seen_question(
        saved_user_question["tg_id"],
        saved_user_question["question_id"],
        saved_user_question["topic_key"],
        saved_user_question["is_correct"],
        saved_user_question["created_at"],
    )

    correct_answers = data.get("correct_answers", 0)
    if answer_result["is_correct"]:
        correct_answers += 1

    current_index = data.get("current_index", 0) + 1
    total_questions = len(data["questions"])

    await state.update_data(
        current_index=current_index,
        correct_answers=correct_answers,
        points=data.get("points", 0) + earned_points,
        awaiting_answer=False,
    )

    await callback.message.edit_text(
        texts.format_answer_result(answer_result, earned_points),
        reply_markup=keyboards.next_question_keyboard(current_index >= total_questions),
    )
    await callback.answer()


@router.callback_query(QuizStates.in_progress, F.data == "quiz:next")
async def next_question(
    callback: CallbackQuery,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    data = await state.get_data()

    if data.get("awaiting_answer", False):
        await callback.answer("Сначала ответьте на текущий вопрос.", show_alert=True)
        return

    if data.get("current_index", 0) >= len(data.get("questions", [])):
        await _finish_quiz(callback, state, repo, cache)
        return

    await _show_current_question(callback.message, state)
    await callback.answer()


async def _show_current_question(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    question = quiz_service.get_current_question(data)

    if question is None:
        await message.edit_text(
            texts.TEST_LOST_TEXT,
            reply_markup=keyboards.back_to_menu_keyboard(),
        )
        await state.clear()
        return

    await message.edit_text(
        texts.format_question(
            topic_title=data["topic_title"],
            current_index=data["current_index"] + 1,
            total_questions=len(data["questions"]),
            question=question,
        ),
        reply_markup=keyboards.answer_keyboard(question["options"]),
    )
    await state.update_data(awaiting_answer=True)


async def _send_current_question(
    message: Message,
    state: FSMContext,
    delete_source: bool = False,
) -> None:
    data = await state.get_data()
    question = quiz_service.get_current_question(data)

    if question is None:
        if delete_source:
            await answer_and_delete_source(
                message,
                texts.TEST_LOST_TEXT,
                reply_markup=keyboards.back_to_menu_keyboard(),
            )
        else:
            await message.answer(
                texts.TEST_LOST_TEXT,
                reply_markup=keyboards.back_to_menu_keyboard(),
            )
        await state.clear()
        return

    text = texts.format_question(
        topic_title=data["topic_title"],
        current_index=data["current_index"] + 1,
        total_questions=len(data["questions"]),
        question=question,
    )
    reply_markup = keyboards.answer_keyboard(question["options"])

    if delete_source:
        await answer_and_delete_source(message, text, reply_markup=reply_markup)
    else:
        await message.answer(text, reply_markup=reply_markup)

    await state.update_data(awaiting_answer=True)


async def _finish_quiz(
    callback: CallbackQuery,
    state: FSMContext,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> None:
    data = await state.get_data()
    result = quiz_service.calculate_result(data)

    try:
        user = await user_service.get_or_create_user(callback.from_user, repo, cache)
        saved_result = await repo.insert_result(
            quiz_service.create_result_record(user["tg_id"], data["topic_key"], result)
        )
        await cache.add_result(saved_result)

        await user_service.update_user_stats(
            tg_id=user["tg_id"],
            correct_answers=result["correct_answers"],
            total_answers=result["total_questions"],
            points_earned=result["points_earned"],
            repo=repo,
            cache=cache,
        )
    except Exception:
        logging.exception("Failed to save quiz result")
        await state.clear()
        await callback.message.edit_text(
            texts.FINISH_SAVE_ERROR_TEXT,
            reply_markup=keyboards.back_to_menu_keyboard(),
        )
        await callback.answer()
        return

    await state.clear()
    await callback.message.edit_text(
        texts.format_test_result(result),
        reply_markup=keyboards.back_to_menu_keyboard(),
    )
    await callback.answer()


async def _show_lost_test(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        texts.TEST_LOST_TEXT,
        reply_markup=keyboards.back_to_menu_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("answer:"))
async def handle_old_answer_button(callback: CallbackQuery) -> None:
    await callback.answer(
        "Тест уже завершен или кнопка устарела. Начните новый тест.",
        show_alert=True,
    )


@router.callback_query(F.data == "quiz:next")
async def handle_old_next_button(callback: CallbackQuery) -> None:
    await callback.answer(
        "Тест уже завершен или кнопка устарела. Начните новый тест.",
        show_alert=True,
    )
