import asyncio
import aiohttp
import requests
import json
from config import BITRIX_WEBHOOK
from database import get_user
from pathlib import Path

async def create_lead(tg_id, message_text, assigned_id, logits):
        """
        Функция САМА идет в базу, достает данные и отправляет в Битрикс
        """
        # 1. Идем в базу данных самостоятельно
        user_data = get_user(tg_id)
        
        if not user_data:
            print(f"⚠️ Пользователь с ID {tg_id} не найден в базе!")
            return None
        # 2. Распаковываем данные (те самые: имя, фамилия, компания, uuid)
        #name, last_name, company, u_id = user_data
        u_id = user_data[0]
        name = user_data[1]
        last_name = user_data[2]
        company = user_data[3]
        email = await get_employee_email_by_id(assigned_id)
        user_id = await get_user_id_by_email(email)
        await send_notification(f"Заказ от компании {company} (представитель {last_name} {name}); \nзаказ: {message_text}", dialog_id=user_id)
        # 3. Формируем запрос в Битрикс
        params = {
            "fields": {
                "TITLE": f"Запрос: {company}",
                "NAME": name,
                "LAST_NAME": last_name,
                "COMMENTS": f"Сообщение: {message_text}\n\nВнутренний ID: {u_id}\n\nID назначенного исполнителя: {assigned_id}\nЛогиты: {logits}",
                "ASSIGNED_BY_ID": assigned_id,
                "SOURCE_ID": "TELEGRAM"
            }
        }
        return requests.post(f"{BITRIX_WEBHOOK}crm.lead.add.json", json=params).json()

async def send_notification(text, dialog_id="1"):
    """
    Асинхронно отправляет сообщение в чат Битрикс24.
    """
    url = f"{BITRIX_WEBHOOK}im.message.add.json"
    payload = {
        "DIALOG_ID": dialog_id,
        "MESSAGE": f"🤖 AI: {text}"
    }
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(url, json=payload) as resp:
                data = await resp.json()
                if "result" in data:
                    print(f"✅ Уведомление отправлено в чат {dialog_id}")
                else:
                    print(f"❌ Ошибка отправки сообщения: {data}")
        except Exception as e:
            print(f"❌ Ошибка соединения при отправке сообщения: {e}")

async def get_user_id_by_email(user_email: str) -> str | None:
    """Находит ID сотрудника в Битрикс24 по его email."""
    url = f"{BITRIX_WEBHOOK}user.get.json"
    params = {"filter": {"EMAIL": user_email}}

    # async with aiohttp.ClientSession() as session:
    #     try:
    #         async with session.post(url, json=params) as resp:
    #             data = await resp.json()
    #             # У метода user.get результат всегда в списке 'result'
    #             if data.get("result"):
    #                 # Возвращаем ID первого найденного пользователя
    #                 return str(data["result"][0]["ID"])
    #             else:
    #                 print(f"❌ Пользователь с email {user_email} не найден.")
    #                 return None
    #     except Exception as e:
    #         print(f"❌ Ошибка при поиске пользователя: {e}")
    #         return None
    return 1
        
async def get_employee_email_by_id(employee_id: str) -> str | None:
    """
    Возвращает email сотрудника из локального файла employees.json по его ID.
    """
    # Путь к файлу (можно указать абсолютный или относительно текущего файла)
    json_path = "employees.json"
    
    try:
        base_dir = Path(__file__).parent.parent   # adjust if needed
        full_path = base_dir/ "services"/ json_path
        print(full_path)
        with open(full_path, "r", encoding="utf-8") as f:
            employees = json.load(f)
    except FileNotFoundError:
        print("❌ Файл employees.json не найден.")
        return None
    except json.JSONDecodeError:
        print("❌ Ошибка парсинга employees.json.")
        return None

    # Ищем сотрудника с нужным ID
    for emp in employees:
        if str(emp.get("ID")) == str(employee_id):
            return emp.get("EMAIL")
    
    print(f"⚠️ Сотрудник с ID {employee_id} не найден.")
    return None

# async def create_or_get_chat_for_lead(lead_id: int, employee_id: int, client_telegram_id: int) -> str | None:
#     """Создаёт чат в Битрикс24 для общения по лиду."""

#     # Сначала пробуем получить уже существующий чат по ENTITY_ID
#     # (Этот шаг потребует отдельной реализации с использованием метода im.chat.get)

#     # Если чат не найден — создаём новый
#     chat_title = f"Заказ №{lead_id} (Telegram)"
#     users_list = [employee_id]  # ID сотрудника, например, 13 для Марины Бургацкой
#     entity_id_for_crm = f"LEAD|{lead_id}"

#     params = {
#         "USERS": users_list,
#         "TYPE": "CHAT",
#         "TITLE": chat_title,
#         "ENTITY_TYPE": "CRM",
#         "ENTITY_ID": entity_id_for_crm,
#         "MESSAGE": f"🚀 Создан чат для нового заказа. Клиент из Telegram (ID: {client_telegram_id})"
#     }

#     async with aiohttp.ClientSession() as session:
#         async with session.post(f"{BITRIX_WEBHOOK}im.chat.add.json", json=params) as resp:
#             data = await resp.json()
#             if "result" in data:
#                 chat_id = data["result"]  # ID нового чата
#                 print(f"✅ Создан новый чат в Битрикс24 с ID: {chat_id}")
#                 return str(chat_id)
#             else:
#                 print(f"❌ Ошибка создания чата: {data}")
#                 return None

async def find_chat_by_entity(lead_id: int) -> str | None:
    """
    Ищет чат в Битрикс24, привязанный к сущности LEAD|{lead_id}.
    Возвращает chat_id или None.
    """
    entity_id = f"LEAD|{lead_id}"
    url = f"{BITRIX_WEBHOOK}im.chat.get.json"
    params = {
        "FILTER": {
            "ENTITY_ID": entity_id,
            "ENTITY_TYPE": "CRM"
        }
    }
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(url, json=params) as resp:
                data = await resp.json()
                if "result" in data and data["result"]:
                    chat = data["result"][0]
                    chat_id = chat.get("ID")
                    if chat_id:
                        print(f"✅ Найден существующий чат: {chat_id}")
                        return str(chat_id)
                else:
                    print(f"ℹ️ Чат для лида {lead_id} не найден.")
                    return None
        except Exception as e:
            print(f"❌ Ошибка при поиске чата: {e}")
            return None

async def create_chat_for_lead(lead_id: int, employee_id: int, client_telegram_id: int) -> str | None:
    """
    Создаёт новый чат в Битрикс24 для общения по лиду.
    """
    chat_title = f"Заказ №{lead_id} (Telegram)"
    users_list = [employee_id]  # ID сотрудника (например, 13)
    entity_id_for_crm = f"LEAD|{lead_id}"

    params = {
        "USERS": users_list,
        "TYPE": "CHAT",
        "TITLE": chat_title,
        "ENTITY_TYPE": "CRM",
        "ENTITY_ID": entity_id_for_crm,
        "MESSAGE": f"🚀 Создан чат для нового заказа. Клиент из Telegram (ID: {client_telegram_id})"
    }

    url = f"{BITRIX_WEBHOOK}im.chat.add.json"
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(url, json=params) as resp:
                data = await resp.json()
                if "result" in data:
                    chat_id = data["result"]
                    print(f"✅ Создан новый чат с ID: {chat_id}")
                    return str(chat_id)
                else:
                    print(f"❌ Ошибка создания чата: {data}")
                    return None
        except Exception as e:
            print(f"❌ Ошибка соединения при создании чата: {e}")
            return None

async def create_or_get_chat_for_lead(lead_id: int, employee_id: int, client_telegram_id: int) -> str | None:
    """
    Пытается найти существующий чат по лиду, если нет — создаёт новый.
    Возвращает chat_id.
    """
    chat_id = await find_chat_by_entity(lead_id)
    if chat_id:
        return chat_id
    return await create_chat_for_lead(lead_id, employee_id, client_telegram_id)