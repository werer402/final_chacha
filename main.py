from aiohttp import web
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from database import init_db, get_user_by_chat_id
from handlers import start, order

logging.basicConfig(level=logging.INFO)

async def handle_bitrix_webhook(request):
    data = await request.json()
    if data.get('event') == 'ONIMBOTMESSAGEADD':
        msg = data['data'][0]
        chat_id = str(msg.get('chat_id'))
        user_id_bitrix = msg.get('user_id')
        text = msg.get('message')
        # Игнорируем сообщения от бота (обычно user_id=1)
        if user_id_bitrix != 1:
            user = get_user_by_chat_id(chat_id)
            if user:
                telegram_id = user[0]  # первый столбец - telegram_id
                await bot.send_message(telegram_id, f"✉️ *Менеджер:* {text}")
    return web.Response(status=200)

async def start_webhook_server():
    app = web.Application()
    app.router.add_post('/webhook/bitrix', handle_bitrix_webhook)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', 8080)
    await site.start()
    print("Webhook server started on port 8080")
    await asyncio.Event().wait()  # бесконечно ждём

async def main():
    global bot
    init_db()  # создаём таблицу пользователей
    order.init_model()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(start.router)
    dp.include_router(order.router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())