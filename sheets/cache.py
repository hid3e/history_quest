from history_bot.sheets.sheets_repo import SheetsRepo


class SheetsCache:
    def __init__(self, repo: SheetsRepo) -> None:
        self.repo = repo
        self.users_by_tg_id: dict[str, dict] = {}
        self.results: list[dict] = []
        self.user_questions: list[dict] = []
        self.seen_questions_by_tg_id_and_topic: dict[str, dict[str, set[str]]] = {}

    async def load_all(self) -> None:
        users = await self.repo.read_users()
        results = await self.repo.read_results()
        user_questions = await self.repo.read_user_questions()

        self.users_by_tg_id = {str(user["tg_id"]): user for user in users}
        self.results = results
        self.load_user_questions(user_questions)

    async def reload_all(self) -> None:
        await self.load_all()

    def get_user(self, tg_id: str | int) -> dict | None:
        user = self.users_by_tg_id.get(str(tg_id))
        return user.copy() if user else None

    async def add_user(self, user: dict) -> None:
        self.users_by_tg_id[str(user["tg_id"])] = user.copy()

    async def update_user(self, user: dict) -> None:
        self.users_by_tg_id[str(user["tg_id"])] = user.copy()

    async def add_result(self, result: dict) -> None:
        self.results.append(result.copy())

    def load_user_questions(self, user_questions: list[dict]) -> None:
        self.user_questions = [user_question.copy() for user_question in user_questions]
        self.seen_questions_by_tg_id_and_topic = {}

        for user_question in self.user_questions:
            self._mark_question_as_seen(
                user_question["tg_id"],
                user_question["topic_key"],
                user_question["question_id"],
            )

    def get_seen_question_ids(self, tg_id: str | int, topic_key: str) -> set[str]:
        return set(
            self.seen_questions_by_tg_id_and_topic
            .get(str(tg_id), {})
            .get(topic_key, set())
        )

    async def add_seen_question(
        self,
        tg_id: str | int,
        question_id: str,
        topic_key: str,
        is_correct: bool,
        created_at: str,
    ) -> None:
        user_question = {
            "tg_id": str(tg_id),
            "question_id": question_id,
            "topic_key": topic_key,
            "is_correct": bool(is_correct),
            "created_at": created_at,
        }
        self.user_questions.append(user_question)
        self._mark_question_as_seen(tg_id, topic_key, question_id)

    def get_results_for_user(self, tg_id: str | int) -> list[dict]:
        return [result.copy() for result in self.results if str(result.get("tg_id")) == str(tg_id)]

    def get_all_users(self) -> list[dict]:
        return [user.copy() for user in self.users_by_tg_id.values()]

    def get_top_users(self, limit: int = 10) -> list[dict]:
        users = sorted(
            self.users_by_tg_id.values(),
            key=lambda user: int(user.get("points", 0)),
            reverse=True,
        )
        return [user.copy() for user in users[:limit]]

    def _mark_question_as_seen(
        self,
        tg_id: str | int,
        topic_key: str,
        question_id: str,
    ) -> None:
        self.seen_questions_by_tg_id_and_topic.setdefault(str(tg_id), {}).setdefault(
            topic_key,
            set(),
        ).add(question_id)
