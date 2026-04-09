from aiogram.fsm.state import State, StatesGroup

class OrderForm(StatesGroup):
    waiting_for_comment = State()   # ожидаем комментарий от пользователя