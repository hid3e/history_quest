from history_bot.sheets.cache import SheetsCache


def get_top_users(cache: SheetsCache, limit: int = 10) -> list[dict]:
    return cache.get_top_users(limit=limit)


def get_rating(
    cache: SheetsCache,
    current_tg_id: str | int | None = None,
    limit: int = 10,
) -> dict:
    users = sorted(
        cache.get_all_users(),
        key=lambda user: int(user.get("points", 0)),
        reverse=True,
    )
    top_users = users[:limit]

    current_position = None
    current_user = None
    current_tg_id_str = str(current_tg_id) if current_tg_id is not None else None

    if current_tg_id_str:
        for position, user in enumerate(users, start=1):
            if str(user.get("tg_id")) == current_tg_id_str:
                current_position = position
                current_user = user
                break

    is_current_in_top = any(
        str(user.get("tg_id")) == current_tg_id_str for user in top_users
    )

    return {
        "top_users": top_users,
        "current_user": current_user,
        "current_position": current_position,
        "is_current_in_top": is_current_in_top,
    }


def get_rating_text(cache: SheetsCache, current_tg_id: str | int, limit: int = 10) -> str:
    from history_bot.data import texts

    rating = get_rating(cache, current_tg_id=current_tg_id, limit=limit)
    return texts.format_rating(rating)
