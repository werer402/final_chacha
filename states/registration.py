from aiogram.fsm.state import State, StatesGroup

class RegistrationForm(StatesGroup):
    waiting_for_name = State()
    waiting_for_lastname = State()
    waiting_for_company = State()