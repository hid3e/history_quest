from aiogram.fsm.state import State, StatesGroup


class QuizStates(StatesGroup):
    in_progress = State()


class BroadcastStates(StatesGroup):
    waiting_message = State()
