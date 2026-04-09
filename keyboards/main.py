from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

main_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="📝 Сделать заказ")]],
    resize_keyboard=True
)

remove_kb = ReplyKeyboardRemove()