def calculate_points(question: dict, is_correct: bool) -> int:
    if not is_correct:
        return 0
    return int(question.get("points", 0))


def add_points_to_user(user: dict, points: int) -> dict:
    updated_user = user.copy()
    updated_user["points"] = int(updated_user.get("points", 0)) + int(points)
    return updated_user
