from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove
from database import *
from states.registration import RegistrationForm
from keyboards.main import main_kb

router = Router()
#db = UserDatabase()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    user_id = message.from_user.id

    # Проверяем, зарегистрирован ли уже пользователь
    if is_registered(user_id):
        await message.answer(
            f"С возвращением, {message.from_user.first_name}! 👋\n"
            "Вы можете оформить заказ, нажав на кнопку ниже.",
            reply_markup=main_kb
        )
        return

    # Если не зарегистрирован – начинаем опрос
    await state.set_state(RegistrationForm.waiting_for_name)
    await message.answer(
        "Давайте познакомимся!\n\n"
        "Как вас зовут? (Ваше имя)",
        reply_markup=ReplyKeyboardRemove()
    )

@router.message(RegistrationForm.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if not name:
        await message.answer("Имя не может быть пустым. Пожалуйста, напишите ваше имя.")
        return
    await state.update_data(name=name)
    await state.set_state(RegistrationForm.waiting_for_lastname)
    await message.answer("Теперь укажите вашу фамилию:")

@router.message(RegistrationForm.waiting_for_lastname)
async def process_lastname(message: Message, state: FSMContext):
    lastname = message.text.strip()
    if not lastname:
        await message.answer("Фамилия не может быть пустой. Пожалуйста, напишите вашу фамилию.")
        return
    await state.update_data(lastname=lastname)
    await state.set_state(RegistrationForm.waiting_for_company)
    await message.answer(
        "Укажите название вашей компании (если нет, отправьте прочерк '-' или нажмите /skip)",
        reply_markup=None
    )

@router.message(RegistrationForm.waiting_for_company)
async def process_company(message: Message, state: FSMContext):
    company = message.text.strip()
    if company == "/skip" or company == "-":
        company = ""

    data = await state.get_data()
    user_id = message.from_user.id

    # Сохраняем в базу
    save_registration(
        telegram_id=user_id,
        name=data["name"],
        last_name=data["lastname"],
        company_title=company
    )

    await message.answer(
        f"✅ Отлично, {data['name']}! Регистрация завершена.\n\n"
        "Теперь вы можете оформлять заказы.",
        reply_markup=main_kb
    )
    await state.clear()