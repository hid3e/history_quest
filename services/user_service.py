from aiogram.types import User

from history_bot.services import points_service
from history_bot.sheets.cache import SheetsCache
from history_bot.sheets.sheets_repo import SheetsRepo
from history_bot.utils.time_utils import utc_now_iso


async def get_or_create_user(
    tg_user: User,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> dict:
    cached_user = cache.get_user(tg_user.id)
    if cached_user:
        return cached_user

    now = utc_now_iso()
    new_user = {
        "tg_id": str(tg_user.id),
        "username": tg_user.username or "",
        "first_name": tg_user.first_name or "",
        "points": 0,
        "tests_completed": 0,
        "correct_answers": 0,
        "total_answers": 0,
        "created_at": now,
        "updated_at": now,
    }

    saved_user = await repo.insert_user(new_user)
    await cache.add_user(saved_user)
    return saved_user


def get_profile(tg_id: str | int, cache: SheetsCache) -> dict:
    user = cache.get_user(tg_id)
    if user is None:
        return {
            "display_name": str(tg_id),
            "points": 0,
            "tests_completed": 0,
            "correct_answers": 0,
            "total_answers": 0,
            "accuracy_percent": 0,
        }

    total_answers = int(user.get("total_answers", 0))
    correct_answers = int(user.get("correct_answers", 0))
    accuracy_percent = round(correct_answers / total_answers * 100, 1) if total_answers else 0

    return {
        "display_name": user.get("username") or user.get("first_name") or user.get("tg_id"),
        "points": int(user.get("points", 0)),
        "tests_completed": int(user.get("tests_completed", 0)),
        "correct_answers": correct_answers,
        "total_answers": total_answers,
        "accuracy_percent": accuracy_percent,
    }


async def update_user_stats(
    tg_id: str | int,
    correct_answers: int,
    total_answers: int,
    points_earned: int,
    repo: SheetsRepo,
    cache: SheetsCache,
) -> dict:
    user = cache.get_user(tg_id)
    if user is None:
        raise RuntimeError(f"User {tg_id} not found in cache")

    updated_user = points_service.add_points_to_user(user, points_earned)
    updated_user["tests_completed"] = int(user.get("tests_completed", 0)) + 1
    updated_user["correct_answers"] = int(user.get("correct_answers", 0)) + int(correct_answers)
    updated_user["total_answers"] = int(user.get("total_answers", 0)) + int(total_answers)
    updated_user["updated_at"] = utc_now_iso()

    saved_user = await repo.update_user(updated_user)
    await cache.update_user(saved_user)
    return saved_user
