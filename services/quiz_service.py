import random
from uuid import uuid4

from history_bot.data.questions import SECTIONS, TOPICS
from history_bot.utils.time_utils import utc_now_iso


QUESTIONS_PER_TEST = 10
RANDOM_TOPIC_KEY = "random"
RANDOM_TOPIC_TITLE = "Случайный тест"


def validate_questions() -> None:
    errors = []
    question_ids = set()

    for topic_key, topic in TOPICS.items():
        section_key = topic.get("section")
        if not section_key:
            errors.append(f"{topic_key}: у темы нет поля section")
        elif section_key not in SECTIONS:
            errors.append(f"{topic_key}: section '{section_key}' отсутствует в SECTIONS")

        questions = topic.get("questions", [])
        if not isinstance(questions, list):
            errors.append(f"{topic_key}: questions должен быть списком")
            continue

        for index, question in enumerate(questions, start=1):
            path = f"{topic_key}.questions[{index}]"
            question_id = question.get("id")

            if not question_id:
                errors.append(f"{path}: нет id")
            elif question_id in question_ids:
                errors.append(f"{path}: id '{question_id}' повторяется")
            else:
                question_ids.add(question_id)

            if not question.get("text"):
                errors.append(f"{path}: нет text")

            options = question.get("options")
            if not isinstance(options, list) or len(options) != 4:
                errors.append(f"{path}: options должен содержать ровно 4 варианта")

            correct = question.get("correct")
            if not isinstance(correct, int) or isinstance(correct, bool):
                errors.append(f"{path}: correct должен быть числом от 0 до 3")
            elif correct < 0 or correct > 3:
                errors.append(f"{path}: correct должен быть в диапазоне от 0 до 3")

            for field in ("explanation", "points", "difficulty"):
                if field not in question:
                    errors.append(f"{path}: нет {field}")

    if errors:
        raise ValueError("Ошибки в data/questions.py:\n" + "\n".join(errors))


def get_sections() -> list[dict]:
    return [
        {
            "key": key,
            "title": section["title"],
            "description": section.get("description", ""),
        }
        for key, section in SECTIONS.items()
    ]


def get_section(section_key: str) -> dict | None:
    return SECTIONS.get(section_key)


def get_topics(section_key: str | None = None) -> list[dict]:
    topics = []
    for key, topic in TOPICS.items():
        if section_key and topic.get("section") != section_key:
            continue
        topics.append(
            {
                "key": key,
                "section": topic["section"],
                "title": topic["title"],
                "description": topic.get("description", ""),
                "questions_count": len(topic.get("questions", [])),
            }
        )
    return topics


def get_topics_by_section(section_key: str) -> list[dict]:
    return get_topics(section_key=section_key)


def get_topic(topic_key: str) -> dict | None:
    return TOPICS.get(topic_key)


def create_test_for_user(topic_key: str, tg_id: str | int, cache, limit: int = QUESTIONS_PER_TEST) -> dict | None:
    seen_ids = cache.get_seen_question_ids(tg_id, topic_key)
    return create_test(topic_key, seen_ids=seen_ids, limit=limit)


def create_test(topic_key: str, seen_ids: set[str] | None = None, limit: int = QUESTIONS_PER_TEST) -> dict | None:
    topic = get_topic(topic_key)
    if topic is None:
        return None

    questions = [
        _annotate_question(question, topic_key, topic["title"])
        for question in topic.get("questions", [])
    ]

    return {
        "topic_key": topic_key,
        "topic_title": topic["title"],
        "topic": topic,
        "questions": _select_questions(questions, seen_ids or set(), limit),
    }


def create_random_test_for_user(tg_id: str | int, cache, limit: int = QUESTIONS_PER_TEST) -> dict:
    questions = []
    seen_ids = set()

    for topic_key, topic in TOPICS.items():
        seen_ids.update(cache.get_seen_question_ids(tg_id, topic_key))
        questions.extend(
            _annotate_question(question, topic_key, topic["title"])
            for question in topic.get("questions", [])
        )

    return {
        "topic_key": RANDOM_TOPIC_KEY,
        "topic_title": RANDOM_TOPIC_TITLE,
        "topic": {
            "title": RANDOM_TOPIC_TITLE,
            "description": "Случайные вопросы из всех разделов.",
        },
        "questions": _select_questions(questions, seen_ids, limit),
    }


def get_current_question(test_data: dict) -> dict | None:
    questions = test_data.get("questions", [])
    current_index = test_data.get("current_index", 0)

    if current_index < 0 or current_index >= len(questions):
        return None
    return questions[current_index]


def check_answer(question: dict, selected_index: int) -> dict:
    correct_index = int(question["correct"])
    options = question["options"]

    return {
        "is_correct": selected_index == correct_index,
        "selected_index": selected_index,
        "correct_index": correct_index,
        "correct_option": options[correct_index],
        "explanation": question.get("explanation", ""),
    }


def calculate_result(test_data: dict) -> dict:
    total_questions = len(test_data.get("questions", []))
    correct_answers = int(test_data.get("correct_answers", 0))
    points_earned = int(test_data.get("points", 0))
    accuracy_percent = round(correct_answers / total_questions * 100, 1) if total_questions else 0

    return {
        "topic_key": test_data["topic_key"],
        "topic_title": test_data["topic_title"],
        "total_questions": total_questions,
        "correct_answers": correct_answers,
        "points_earned": points_earned,
        "accuracy_percent": accuracy_percent,
    }


def create_result_record(tg_id: str, topic_key: str, result: dict) -> dict:
    return {
        "id": uuid4().hex,
        "tg_id": str(tg_id),
        "topic_key": topic_key,
        "topic_title": result["topic_title"],
        "total_questions": result["total_questions"],
        "correct_answers": result["correct_answers"],
        "points_earned": result["points_earned"],
        "created_at": utc_now_iso(),
    }


def create_user_question_record(tg_id: str | int, question: dict, is_correct: bool) -> dict:
    return {
        "tg_id": str(tg_id),
        "question_id": question["id"],
        "topic_key": question["_topic_key"],
        "is_correct": bool(is_correct),
        "created_at": utc_now_iso(),
    }


def _select_questions(
    questions: list[dict],
    seen_ids: set[str],
    limit: int = QUESTIONS_PER_TEST,
) -> list[dict]:
    count = min(limit, len(questions))
    if count == 0:
        return []

    unseen_questions = [question for question in questions if question["id"] not in seen_ids]
    seen_questions = [question for question in questions if question["id"] in seen_ids]

    if len(unseen_questions) >= count:
        selected = random.sample(unseen_questions, count)
    else:
        selected = list(unseen_questions)
        need = count - len(selected)
        selected.extend(random.sample(seen_questions, min(need, len(seen_questions))))

    random.shuffle(selected)
    return selected


def _annotate_question(question: dict, topic_key: str, topic_title: str) -> dict:
    annotated_question = question.copy()
    annotated_question["_topic_key"] = topic_key
    annotated_question["_topic_title"] = topic_title
    return annotated_question
