import asyncio


USER_HEADERS = [
    "tg_id",
    "username",
    "first_name",
    "points",
    "tests_completed",
    "correct_answers",
    "total_answers",
    "created_at",
    "updated_at",
]

RESULT_HEADERS = [
    "id",
    "tg_id",
    "topic_key",
    "topic_title",
    "total_questions",
    "correct_answers",
    "points_earned",
    "created_at",
]

USER_QUESTION_HEADERS = [
    "tg_id",
    "question_id",
    "topic_key",
    "is_correct",
    "created_at",
]


class SheetsRepo:
    def __init__(self, spreadsheet) -> None:
        self.users_ws = spreadsheet.worksheet("users")
        self.results_ws = spreadsheet.worksheet("test_results")
        self.user_questions_ws = spreadsheet.worksheet("user_questions")
        self.users_lock = asyncio.Lock()
        self.results_lock = asyncio.Lock()
        self.user_questions_lock = asyncio.Lock()

    async def read_users(self) -> list[dict]:
        values = await asyncio.to_thread(self.users_ws.get_all_values)
        users = []

        for row_number, row in enumerate(values[1:], start=2):
            if not row or not str(row[0]).strip():
                continue
            users.append(_parse_user_row(row, row_number))

        return users

    async def read_results(self) -> list[dict]:
        values = await asyncio.to_thread(self.results_ws.get_all_values)
        results = []

        for row_number, row in enumerate(values[1:], start=2):
            if not row or not str(row[0]).strip():
                continue
            results.append(_parse_result_row(row, row_number))

        return results

    async def read_user_questions(self) -> list[dict]:
        values = await asyncio.to_thread(self.user_questions_ws.get_all_values)
        user_questions = []

        for row_number, row in enumerate(values[1:], start=2):
            if not row or not str(row[0]).strip():
                continue
            user_questions.append(_parse_user_question_row(row, row_number))

        return user_questions

    async def insert_user(self, user: dict) -> dict:
        async with self.users_lock:
            existing_row = await self._find_row_by_value(self.users_ws, 1, str(user["tg_id"]))
            if existing_row:
                row_values = await asyncio.to_thread(self.users_ws.row_values, existing_row)
                return _parse_user_row(row_values, existing_row)

            row_number = await self._find_first_empty_row(self.users_ws)
            saved_user = user.copy()
            saved_user["_row"] = row_number

            await self._update_row(
                self.users_ws,
                row_number,
                _user_to_row(saved_user),
                len(USER_HEADERS),
            )
            return saved_user

    async def update_user(self, user: dict) -> dict:
        async with self.users_lock:
            row_number = user.get("_row")
            if not row_number:
                row_number = await self._find_row_by_value(self.users_ws, 1, str(user["tg_id"]))
            if not row_number:
                row_number = await self._find_first_empty_row(self.users_ws)

            saved_user = user.copy()
            saved_user["_row"] = row_number

            await self._update_row(
                self.users_ws,
                row_number,
                _user_to_row(saved_user),
                len(USER_HEADERS),
            )
            return saved_user

    async def insert_result(self, result: dict) -> dict:
        async with self.results_lock:
            row_number = await self._find_first_empty_row(self.results_ws)
            saved_result = result.copy()
            saved_result["_row"] = row_number

            await self._update_row(
                self.results_ws,
                row_number,
                _result_to_row(saved_result),
                len(RESULT_HEADERS),
            )
            return saved_result

    async def insert_user_question(self, user_question: dict) -> dict:
        async with self.user_questions_lock:
            row_number = await self._find_first_empty_row(self.user_questions_ws)
            saved_user_question = user_question.copy()
            saved_user_question["_row"] = row_number

            await self._update_row(
                self.user_questions_ws,
                row_number,
                _user_question_to_row(saved_user_question),
                len(USER_QUESTION_HEADERS),
            )
            return saved_user_question

    async def _find_first_empty_row(self, worksheet) -> int:
        first_column = await asyncio.to_thread(worksheet.col_values, 1)

        for row_number, value in enumerate(first_column[1:], start=2):
            if not str(value).strip():
                return row_number

        return max(len(first_column) + 1, 2)

    async def _find_row_by_value(self, worksheet, column_number: int, value: str) -> int | None:
        column_values = await asyncio.to_thread(worksheet.col_values, column_number)
        target = str(value).strip()

        for row_number, cell_value in enumerate(column_values[1:], start=2):
            if str(cell_value).strip() == target:
                return row_number

        return None

    async def _update_row(
        self,
        worksheet,
        row_number: int,
        row_values: list,
        columns_count: int,
    ) -> None:
        end_column = _column_letter(columns_count)
        range_name = f"A{row_number}:{end_column}{row_number}"
        await asyncio.to_thread(
            worksheet.update,
            [row_values],
            range_name=range_name,
            value_input_option="RAW",
        )


def _parse_user_row(row: list, row_number: int) -> dict:
    values = _row_to_dict(USER_HEADERS, row)
    return {
        "tg_id": str(values.get("tg_id", "")).strip(),
        "username": values.get("username", ""),
        "first_name": values.get("first_name", ""),
        "points": _to_int(values.get("points")),
        "tests_completed": _to_int(values.get("tests_completed")),
        "correct_answers": _to_int(values.get("correct_answers")),
        "total_answers": _to_int(values.get("total_answers")),
        "created_at": values.get("created_at", ""),
        "updated_at": values.get("updated_at", ""),
        "_row": row_number,
    }


def _parse_result_row(row: list, row_number: int) -> dict:
    values = _row_to_dict(RESULT_HEADERS, row)
    return {
        "id": values.get("id", ""),
        "tg_id": str(values.get("tg_id", "")).strip(),
        "topic_key": values.get("topic_key", ""),
        "topic_title": values.get("topic_title", ""),
        "total_questions": _to_int(values.get("total_questions")),
        "correct_answers": _to_int(values.get("correct_answers")),
        "points_earned": _to_int(values.get("points_earned")),
        "created_at": values.get("created_at", ""),
        "_row": row_number,
    }


def _parse_user_question_row(row: list, row_number: int) -> dict:
    values = _row_to_dict(USER_QUESTION_HEADERS, row)
    return {
        "tg_id": str(values.get("tg_id", "")).strip(),
        "question_id": values.get("question_id", ""),
        "topic_key": values.get("topic_key", ""),
        "is_correct": _to_bool(values.get("is_correct")),
        "created_at": values.get("created_at", ""),
        "_row": row_number,
    }


def _row_to_dict(headers: list[str], row: list) -> dict:
    normalized_row = row + [""] * (len(headers) - len(row))
    return dict(zip(headers, normalized_row))


def _user_to_row(user: dict) -> list:
    return [
        str(user.get("tg_id", "")),
        user.get("username", ""),
        user.get("first_name", ""),
        int(user.get("points", 0)),
        int(user.get("tests_completed", 0)),
        int(user.get("correct_answers", 0)),
        int(user.get("total_answers", 0)),
        user.get("created_at", ""),
        user.get("updated_at", ""),
    ]


def _result_to_row(result: dict) -> list:
    return [
        result.get("id", ""),
        str(result.get("tg_id", "")),
        result.get("topic_key", ""),
        result.get("topic_title", ""),
        int(result.get("total_questions", 0)),
        int(result.get("correct_answers", 0)),
        int(result.get("points_earned", 0)),
        result.get("created_at", ""),
    ]


def _user_question_to_row(user_question: dict) -> list:
    return [
        str(user_question.get("tg_id", "")),
        user_question.get("question_id", ""),
        user_question.get("topic_key", ""),
        "TRUE" if user_question.get("is_correct") else "FALSE",
        user_question.get("created_at", ""),
    ]


def _to_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _to_bool(value) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes", "да"}


def _column_letter(column_number: int) -> str:
    letters = ""
    while column_number:
        column_number, remainder = divmod(column_number - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters
