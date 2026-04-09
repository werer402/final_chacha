import sqlite3
from datetime import datetime

DB_NAME = "users.db"

def init_db():
    """Создаёт таблицу, если её нет, с полем phone (уникальный)"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER UNIQUE,      -- Telegram ID (может обновляться)
            name TEXT NOT NULL,
            last_name TEXT,
            company_title TEXT,
            date_create TEXT,
            status_id TEXT DEFAULT 'NEW',
            bitrix_chat_id TEXT
        )
    ''')
    conn.commit()
    conn.close()

def update_user_chat_id( telegram_id: int, bitrix_chat_id: str):
    """Обновляет chat_id в БД для пользователя."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET bitrix_chat_id = ? WHERE telegram_id = ?", (bitrix_chat_id, telegram_id))
    conn.commit()
    conn.close()

def add_user(user_id, name, last_name, company_title):
    """Добавляет пользователя в базу или обновляет его данные"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    date_now = datetime.now().isoformat()
    
    try:
        cursor.execute('''
            INSERT OR REPLACE INTO users (id, name, last_name, company_title, date_create)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, name, last_name, company_title, date_now))
        conn.commit()
        print(f"✅ Пользователь {name} сохранен в базу.")
    except Exception as e:
        print(f"❌ Ошибка при записи в БД: {e}")
    finally:
        conn.close()


def get_user(user_id):
    """Получает данные пользователя по его ID"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user

# models/database.py (добавить в класс UserDatabase)

def is_registered(telegram_id: int) -> bool:
    """Проверяет, зарегистрирован ли пользователь (есть имя и фамилия)"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name, last_name FROM users WHERE id = ?", (telegram_id,))
    row = cursor.fetchone()
    conn.close()
    if row and row[0] and row[1]:  # имя и фамилия не пустые
        return True
    return False

def save_registration(telegram_id: int, name: str, last_name: str, company_title: str = ""):
    """
    Сохраняет данные регистрации. Если пользователь уже существует, обновляет name, last_name, company_title.
    Если нет – создаёт новую запись с текущей датой.
    """
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    date_now = datetime.now().isoformat()

    # Проверяем, есть ли уже запись
    cursor.execute("SELECT 1 FROM users WHERE id = ?", (telegram_id,))
    exists = cursor.fetchone()

    if exists:
        # Обновляем поля
        cursor.execute("""
            UPDATE users
            SET name = ?, last_name = ?, company_title = ?
            WHERE telegram_id = ?
        """, (name, last_name, company_title, telegram_id))
    else:
        # Вставляем новую запись
        cursor.execute("""
            INSERT INTO users (id, name, last_name, company_title, date_create)
            VALUES (?, ?, ?, ?, ?)
        """, (telegram_id, name, last_name, company_title, date_now))

    conn.commit()
    conn.close()


def update_user_chat_id(self, telegram_id: int, bitrix_chat_id: str):
        """Сохраняет chat_id Битрикс24 для пользователя."""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE users SET bitrix_chat_id = ? WHERE telegram_id = ?", (bitrix_chat_id, telegram_id))
            conn.commit()
        except Exception as e:
            print(f"❌ Ошибка обновления chat_id: {e}")
        finally:
            conn.close()

def get_user_by_chat_id(self, bitrix_chat_id: str):
    """Возвращает пользователя (кортеж) по bitrix_chat_id."""
    conn = sqlite3.connect(self.db_name)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE bitrix_chat_id = ?", (bitrix_chat_id,))
    user = cursor.fetchone()
    conn.close()
    return user