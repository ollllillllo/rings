
import json
import sqlite3
from datetime import datetime
import time

# ========== НАСТРОЙКИ (ЗАМЕНИТЕ НА СВОИ) ==========
BOT_TOKEN = "8443414474:AAGdYWaDHVXncELKhngQ6cnV2YbIBb-C4-0"  # ← ТОКЕН ОТ @BotFather
OWNER_ID = 767947423  # ← ВАШ ID (узнайте у @userinfobot)
WEB_APP_URL = "https://admirable-begonia-e04995.netlify.app/"  # ← ССЫЛКА НА HTML
# =================================================

API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
last_update_id = 0

# ========== БАЗА ДАННЫХ ==========
def init_db():
    conn = sqlite3.connect("bookings.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_tg_id INTEGER,
            user_name TEXT,
            user_contact TEXT,
            event_title TEXT,
            event_date TEXT,
            spots_left INTEGER,
            booking_time TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

def save_booking(user_tg_id, user_name, user_contact, event_title, event_date, spots_left):
    conn = sqlite3.connect("bookings.db")
    c = conn.cursor()
    c.execute("""
        INSERT INTO bookings (user_tg_id, user_name, user_contact, event_title, event_date, spots_left, booking_time)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (user_tg_id, user_name, user_contact, event_title, event_date, spots_left, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

def get_user_bookings(user_tg_id):
    conn = sqlite3.connect("bookings.db")
    c = conn.cursor()
    c.execute("SELECT event_title, event_date, booking_time FROM bookings WHERE user_tg_id = ? ORDER BY id DESC LIMIT 10", (user_tg_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def get_all_bookings():
    conn = sqlite3.connect("bookings.db")
    c = conn.cursor()
    c.execute("SELECT id, user_name, user_contact, event_title, event_date, booking_time FROM bookings ORDER BY id DESC LIMIT 30")
    rows = c.fetchall()
    conn.close()
    return rows

def get_stats():
    conn = sqlite3.connect("bookings.db")
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM bookings")
    total = c.fetchone()[0]
    c.execute("SELECT COUNT(DISTINCT user_tg_id) FROM bookings")
    users = c.fetchone()[0]
    conn.close()
    return total, users

# ========== ОТПРАВКА СООБЩЕНИЙ ==========
def send_message(chat_id, text):
    url = f"{API_URL}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Ошибка: {e}")

def send_message_with_keyboard(chat_id, text, keyboard):
    url = f"{API_URL}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown", "reply_markup": json.dumps(keyboard)}
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print(f"Ошибка: {e}")

def answer_callback(callback_id, text, show_alert=False):
    url = f"{API_URL}/answerCallbackQuery"
    payload = {"callback_query_id": callback_id, "text": text, "show_alert": show_alert}
    requests.post(url, json=payload, timeout=5)

# ========== КЛАВИАТУРЫ ==========
def get_main_keyboard():
    return {
        "inline_keyboard": [
            [{"text": "🏟️ Записаться", "web_app": {"url": WEB_APP_URL}}],
            [{"text": "📋 Мои записи", "callback_data": "my_bookings"}],
            [{"text": "👑 Все заявки", "callback_data": "all_bookings"}],
            [{"text": "📊 Статистика", "callback_data": "stats"}]
        ]
    }

# ========== ОБРАБОТЧИКИ ==========
def handle_start(chat_id):
    text = """🏋️‍♂️ *СпортМатч*

👇 Нажмите *Записаться* чтобы открыть приложение"""
    send_message_with_keyboard(chat_id, text, get_main_keyboard())

def handle_webapp_data(chat_id, user_id, user_name, data):
    event_title = data.get("event", "Не указано")
    user_fullname = data.get("name", "Не указано")
    user_contact = data.get("contact", "Не указано")
    spots_left = data.get("spots_left", 0)
[29.04.2026 23:10] Тима Викторов: event_date = data.get("event_date", "Не указана")
    
    # Сохраняем в базу
    save_booking(user_id, user_fullname, user_contact, event_title, event_date, spots_left)
    
    # 1. Подтверждение пользователю
    confirm_text = f"""✅ *Вы записаны!*

🏆 {event_title}
📅 {event_date}
👤 {user_fullname}
📞 {user_contact}
🎟️ Осталось мест: {spots_left}"""
    send_message(chat_id, confirm_text)
    
    # 2. Уведомление ВАМ как владельцу
    owner_text = f"""🔔 *НОВАЯ ЗАПИСЬ*

👤 {user_name} (ID: {user_id})
🏆 {event_title}
📅 {event_date}
👤 Имя: {user_fullname}
📞 Контакт: {user_contact}
🎟️ Осталось: {spots_left}
⏰ {datetime.now().strftime('%H:%M:%S')}"""
    send_message(OWNER_ID, owner_text)

def handle_my_bookings(chat_id, user_id, callback_id):
    bookings = get_user_bookings(user_id)
    if not bookings:
        text = "📭 У вас пока нет записей"
    else:
        text = "📋 *Ваши записи:*\n\n"
        for i, (event, date, time_b) in enumerate(bookings, 1):
            text += f"{i}. 🏆 {event}\n   📅 {date}\n\n"
    send_message(chat_id, text)
    answer_callback(callback_id, "✅ Готово")

def handle_all_bookings(chat_id, user_id, callback_id):
    if user_id != OWNER_ID:
        answer_callback(callback_id, "⛔ Только для владельца", show_alert=True)
        return
    
    bookings = get_all_bookings()
    if not bookings:
        text = "📭 Записей пока нет"
    else:
        text = "👑 *Последние записи:*\n\n"
        for b in bookings:
            text += f"#{b[0]} | {b[1]} | {b[2]} | {b[3]}\n"
            if len(text) > 3500:
                text += "...\n"
                break
    send_message(chat_id, text)
    answer_callback(callback_id, "✅ Готово")

def handle_stats(chat_id, user_id, callback_id):
    if user_id != OWNER_ID:
        answer_callback(callback_id, "⛔ Только для владельца", show_alert=True)
        return
    
    total, users = get_stats()
    text = f"""📊 *Статистика*

📝 Всего записей: {total}
👥 Пользователей: {users}
🔗 {WEB_APP_URL[:40]}..."""
    send_message(chat_id, text)
    answer_callback(callback_id, "✅ Готово")

# ========== ПОЛУЧЕНИЕ ОБНОВЛЕНИЙ ==========
def get_updates():
    global last_update_id
    url = f"{API_URL}/getUpdates"
    params = {"timeout": 30, "offset": last_update_id + 1}
    try:
        response = requests.get(url, params=params, timeout=35)
        return response.json().get("result", [])
    except Exception as e:
        print(f"Ошибка: {e}")
        return []

# ========== ГЛАВНЫЙ ЦИКЛ ==========
def main():
    global last_update_id
    print("🚀 Бот запущен! Жду заявки...")
    print(f"👑 Ваши заявки будут приходить в этот чат (ID: {OWNER_ID})")
    
    while True:
        updates = get_updates()
        for update in updates:
            last_update_id = update["update_id"]
            
            # Обработка команды /start
            if "message" in update:
                msg = update["message"]
                chat_id = msg["chat"]["id"]
                text = msg.get("text", "")
                
                if text == "/start":
                    handle_start(chat_id)
                
                # Обработка данных из Web App (тут самая важная часть!)
                if "web_app_data" in msg:
                    data = json.loads(msg["web_app_data"]["data"])
                    user_id = msg["from"]["id"]
                    user_name = msg["from"].get("first_name", "") + " " + msg["from"].get("last_name", "")
                    handle_webapp_data(chat_id, user_id, user_name, data)
            
            # Обработка нажатий на кнопки
            if "callback_query" in update:
                callback = update["callback_query"]
                callback_id = callback["id"]
                chat_id = callback["message"]["chat"]["id"]
                user_id = callback["from"]["id"]
                data = callback["data"]
                
                if data == "my_bookings":
                    handle_my_bookings(chat_id, user_id, callback_id)
                elif data == "all_bookings":
[29.04.2026 23:10] Тима Викторов: handle_all_bookings(chat_id, user_id, callback_id)
                elif data == "stats":
                    handle_stats(chat_id, user_id, callback_id)
                
                # Отвечаем на callback, чтобы убрать часики
                if data not in ["my_bookings", "all_bookings", "stats"]:
                    answer_callback(callback_id, "✅")
        
        time.sleep(1)

if name == "__main__":
    main()