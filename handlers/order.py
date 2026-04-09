from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, ReplyKeyboardRemove
from states.order import OrderForm
from services.bitrix_client import create_lead, create_or_get_chat_for_lead
from keyboards.main import main_kb
from AI import model, classing
import os
import json
from pathlib import Path
from database import update_user_chat_id

router = Router()

def init_model():
    global frouter, pdispatcher
    frouter = model.FlexRouter()
    frouter.load_base('dialogs_big_5000.json')
    
    base_dir = Path(__file__).parent.parent   # adjust if needed
    full_path = base_dir/ "AI" 
    with open(full_path/'employees.json', 'r', encoding='utf-8') as f:
        employees_data = json.load(f)

    if os.path.exists(full_path/'vacations.json'):
        with open(full_path/'vacations.json', 'r', encoding='utf-8') as f:
            vacations_data = json.load(f)

    pdispatcher = classing.ProductionDispatcher(
    employees_list=employees_data, 
    vacations_list=vacations_data
    )

@router.message(F.text == "📝 Сделать заказ")
async def start_order(message: Message, state: FSMContext):
    await state.set_state(OrderForm.waiting_for_comment)
    await message.answer(
        "📋 Опишите заказ:\n",
        reply_markup=ReplyKeyboardRemove()
    )

@router.message(OrderForm.waiting_for_comment)
async def process_order(message: Message, state: FSMContext):
    global frouter, pdispatcher
    comment = message.text
    user = message.from_user

    # Формируем название лида
    lead_name = f"{comment}"
    logits = frouter.get_logits(comment)
    assigned_id = pdispatcher.route_lead(comment, logits)["to"][0]["id"]

    # Формируем описание с деталями пользователя
    description = (
        f"{comment}"
        f"👤 Клиент: @{user.username or 'нет'} ({user.first_name} {user.last_name or ''})\n"
        f"🆔 Telegram ID: {user.id}\n\n"
        f"📝 Заказа:\n{comment}"
    )

    # Отправляем в Битрикс24
    lead_id = await create_lead(user.id, comment, assigned_id=assigned_id, logits=logits)

    if lead_id:
        await message.answer(
            f"✅ Ваш заказ принят! Номер лида в CRM: {lead_id}\n\n"
            "Наш менеджер свяжется с вами в ближайшее время.",
            reply_markup=main_kb
        )
    else:
        await message.answer(
            "❌ Произошла ошибка при отправке заказа. Пожалуйста, попробуйте позже или свяжитесь с поддержкой.",
            reply_markup=main_kb
        )

    await state.clear()
    

@router.message(OrderForm.waiting_for_comment)
async def process_order(message: Message, state: FSMContext):
    global frouter, pdispatcher
    comment = message.text
    user = message.from_user

    # Формируем название лида
    lead_name = f"{comment}"
    logits = frouter.get_logits(comment)
    assigned_id = pdispatcher.route_lead(comment, logits)["to"][0]["id"]

    # 1. Создаём лид в Битрикс24
    result = await create_lead(user.id, comment, assigned_id=assigned_id, logits="some_logits")
    print(result)
    if result and "result" in result:
        lead_id = result["result"]
        await message.answer(f"✅ Заказ принят! Номер лида: {lead_id}")

        # 2. Создаём/получаем чат для общения
        #employee_id = 13  # ID Марины Бургацкой (можно динамически выбрать из JSON)
        chat_id = await create_or_get_chat_for_lead(lead_id, assigned_id, user.id)
        if chat_id:
            update_user_chat_id(user.id, chat_id)
            await message.answer("📬 Чат с менеджером готов. Все ваши сообщения будут переданы в CRM.")
        else:
            await message.answer("⚠️ Не удалось создать чат, но заказ принят. Менеджер свяжется с вами.")
    else:
        await message.answer("❌ Ошибка при создании заказа. Попробуйте позже.")