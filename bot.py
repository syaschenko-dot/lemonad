# bot.py
import telebot
import sqlite3
import os
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton

# ⚙️ Настройки
TOKEN = '8320597947:AAEf3ZK6KC_qEqDqrZkxGDP8qSMOb0pfWvI'  # ← Замени на токен от @BotFather
ADMIN_CHAT_ID = 6519427179  # ← Замени на свой Telegram ID
DB_PATH = 'db/datapack.db'

# Проверка и создание папок
os.makedirs('db', exist_ok=True)
os.makedirs('images', exist_ok=True)

# Инициализация бота
bot = telebot.TeleBot(TOKEN)
os.makedirs('db', exist_ok=True)

conn = sqlite3.connect('db/datapack.db')
cursor = conn.cursor()

cursor.execute('''
    CREATE TABLE IF NOT EXISTS lemonades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        username TEXT,
        flavor TEXT,
        quantity INTEGER,
        phone TEXT,
        latitude REAL,
        longitude REAL,
        address_text TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')

conn.commit()
conn.close()
print("✅ База данных и таблица 'lemonades' созданы.")

# Вкусы лимонада
FLAVORS = ["Классический", "Малина-Мята", "Лимон-Имбирь", "Грейпфрут-Розмарин", "Тропик"]

# 🖼️ Изображения для вкусов
FLAVOR_IMAGES = {
    "Классический": "images/classic.png",
    "Малина-Мята": "images/malina.png",
    "Лимон-Имбирь": "images/imbire.png",
    "Грейпфрут-Розмарин": "images/greyfrut.png",
    "Тропик": "images/Tropik.png"
}

# 📝 Описания вкусов
FLAVOR_DESCRIPTIONS = {
    "Классический": "Чистый вкус спелого лимона с цедрой и медом. Классика, которая никогда не подводит.",
    "Малина-Мята": "Свежая малина в сочетании с прохладной мятой. Идеально для жаркого дня.",
    "Лимон-Имбирь": "Бодрящий имбирь и кислинка лимона — заряд энергии и иммунитета!",
    "Грейпфрут-Розмарин": "Горьковатый грейпфрут и аромат розмарина — изысканный гурманский вкус.",
    "Тропик": "Ананас, маракуйя и манго — настоящий тропический коктейль в бутылке!"
}

# Состояния
USER_STATE = {}
STATE_WAITING_FLAVOR = 'flavor'
STATE_WAITING_QUANTITY = 'quantity'
STATE_WAITING_PHONE = 'phone'
STATE_WAITING_LOCATION = 'location'
STATE_WAITING_ADDRESS_TEXT = 'address_text'

# Геокодер
geolocator = Nominatim(user_agent="lemonade_bot")


# --- Клавиатуры ---
def main_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton("Заказать лимонад 🍋"))
    markup.add(KeyboardButton("Вкусы лимонада 🍹"))
    return markup


def flavors_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    for f in FLAVORS:
        markup.add(KeyboardButton(f))
    markup.add(KeyboardButton("Отмена ❌"))
    return markup


def quantity_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(*[KeyboardButton(str(i)) for i in range(1, 6)])
    markup.add(KeyboardButton("Отмена ❌"))
    return markup


def phone_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(KeyboardButton("📞 Отправить телефон", request_contact=True))
    markup.add(KeyboardButton("Отмена ❌"))
    return markup


def location_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=False)
    markup.add(KeyboardButton("📍 Отправить местоположение", request_location=True))
    markup.add(KeyboardButton("✍️ Ввести адрес вручную"))
    markup.add(KeyboardButton("Отмена ❌"))
    return markup


# --- АДМИНКА ---
def admin_menu():
    markup = ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(KeyboardButton("📋 Все заказы"))
    markup.add(KeyboardButton("📊 Статистика"))
    markup.add(KeyboardButton("⬅️ Назад"))
    return markup


def get_all_orders(limit=10, offset=0):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, user_id, username, flavor, quantity, phone, address_text, latitude, longitude, created_at
        FROM lemonades
        ORDER BY created_at DESC
        LIMIT ? OFFSET ?
    ''', (limit, offset))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_total_orders_count():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM lemonades')
    count = cursor.fetchone()[0]
    conn.close()
    return count


@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.chat.id != ADMIN_CHAT_ID:
        bot.send_message(message.chat.id, "⛔ У вас нет доступа к админке.")
        return

    bot.send_message(
        message.chat.id,
        "🔐 Добро пожаловать в админ-панель!",
        reply_markup=admin_menu()
    )


@bot.message_handler(func=lambda m: m.chat.id == ADMIN_CHAT_ID and m.text == "📋 Все заказы")
def show_all_orders(message):
    orders = get_all_orders(limit=5, offset=0)
    total = get_total_orders_count()

    if not orders:
        bot.send_message(message.chat.id, "📦 Нет ни одного заказа.", reply_markup=admin_menu())
        return

    text = "📋 *Все заказы* (показаны первые 5 из {}):\n\n".format(total)
    for order in orders:
        id_, user_id, username, flavor, qty, phone, addr, lat, lon, dt = order
        dt_str = dt.split('.')[0] if dt else "Неизвестно"
        username_str = f"@{username}" if username else f"ID{user_id}"
        location_str = f"[Карта](https://maps.google.com/?q={lat},{lon})" if lat and lon else addr
        text += (
            f"🔹 *Заказ #{id_}* от {username_str}\n"
            f"🍋 {flavor} × {qty}\n"
            f"📞 {phone}\n"
            f"🏠 {location_str}\n"
            f"🕒 {dt}\n\n"
        )

    # Пагинация
    markup = InlineKeyboardMarkup()
    if total > 5:
        markup.add(InlineKeyboardButton("➡️ Следующие 5", callback_data="page:1"))

    markup.add(InlineKeyboardButton("🔄 Обновить", callback_data="refresh_orders"))
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=markup)


@bot.callback_query_handler(func=lambda call: call.data.startswith("page:"))
def paginate_orders(call):
    page = int(call.data.split(":")[1])
    offset = page * 5
    limit = 5

    orders = get_all_orders(limit=limit, offset=offset)
    total = get_total_orders_count()

    if not orders:
        bot.answer_callback_query(call.id, "Заказы закончились.")
        return

    text = f"📋 *Заказы — Страница {page + 1}*\n\n"
    for order in orders:
        id_, user_id, username, flavor, qty, phone, addr, lat, lon, dt = order
        dt_str = dt.split('.')[0] if dt else "Неизвестно"
        username_str = f"@{username}" if username else f"ID{user_id}"
        location_str = f"[Карта](https://maps.google.com/?q={lat},{lon})" if lat and lon else addr
        text += (
            f"🔹 *Заказ #{id_}* от {username_str}\n"
            f"🍋 {flavor} × {qty}\n"
            f"📞 {phone}\n"
            f"🏠 {location_str}\n"
            f"🕒 {dt}\n\n"
        )

    markup = InlineKeyboardMarkup()

    # Кнопки навигации
    if page > 0:
        markup.add(InlineKeyboardButton("⬅️ Назад", callback_data=f"page:{page - 1}"))
    if (page + 1) * 5 < total:
        if markup.keyboard:
            markup.row(InlineKeyboardButton("➡️ Вперёд", callback_data=f"page:{page + 1}"))
        else:
            markup.add(InlineKeyboardButton("➡️ Вперёд", callback_data=f"page:{page + 1}"))

    markup.add(InlineKeyboardButton("🔄 Обновить", callback_data="refresh_orders"))
    markup.add(InlineKeyboardButton("⬅️ Назад в меню", callback_data="admin_menu"))

    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=text,
        parse_mode='Markdown',
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "refresh_orders")
def refresh_orders(call):
    orders = get_all_orders(limit=5, offset=0)
    total = get_total_orders_count()

    text = "📋 *Все заказы* (обновлено)\n\n"
    for order in orders:
        id_, user_id, username, flavor, qty, phone, addr, lat, lon, dt = order
        dt_str = dt.split('.')[0] if dt else "Неизвестно"
        username_str = f"@{username}" if username else f"ID{user_id}"
        location_str = f"[Карта](https://maps.google.com/?q={lat},{lon})" if lat and lon else addr
        text += (
            f"🔹 *Заказ #{id_}* от {username_str}\n"
            f"🍋 {flavor} × {qty}\n"
            f"📞 {phone}\n"
            f"🏠 {location_str}\n"
            f"🕒 {dt}\n\n"
        )

    markup = InlineKeyboardMarkup()
    if total > 5:
        markup.add(InlineKeyboardButton("➡️ Следующие 5", callback_data="page:1"))
    markup.add(InlineKeyboardButton("🔄 Обновить", callback_data="refresh_orders"))
    markup.add(InlineKeyboardButton("⬅️ Назад в меню", callback_data="admin_menu"))

    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text=text,
        parse_mode='Markdown',
        reply_markup=markup
    )


@bot.callback_query_handler(func=lambda call: call.data == "admin_menu")
def back_to_admin_menu(call):
    bot.edit_message_text(
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        text="🔐 Админ-панель:",
        reply_markup=admin_menu()
    )


@bot.message_handler(func=lambda m: m.chat.id == ADMIN_CHAT_ID and m.text == "📊 Статистика")
def show_stats(message):
    total = get_total_orders_count()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT flavor, SUM(quantity) FROM lemonades GROUP BY flavor ORDER BY SUM(quantity) DESC
    ''')
    top_flavors = cursor.fetchall()
    conn.close()

    text = "📊 *Статистика*\n\n"
    text += f"📦 Всего заказов: {total}\n\n"

    if top_flavors:
        text += "🏆 Топ вкусы:\n"
        for flavor, qty in top_flavors:
            text += f"🍋 {flavor}: {qty} бут.\n"
    else:
        text += "📉 Нет данных о вкусох."

    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=admin_menu())


@bot.message_handler(func=lambda m: m.chat.id == ADMIN_CHAT_ID and m.text == "⬅️ Назад")
def go_back_to_main(message):
    bot.send_message(
        message.chat.id,
        "🏠 Вы вернулись в главное меню.",
        reply_markup=main_menu()
    )


# --- Функции ---
def get_address_from_coords(lat, lon):
    try:
        location = geolocator.reverse((lat, lon), language="ru", timeout=10)
        return location.address if location else "Адрес не распознан"
    except GeocoderTimedOut:
        return "⏰ Не удалось определить: таймаут"
    except GeocoderServiceError as e:
        return f"🌐 Ошибка сервиса: {str(e)}"
    except Exception as e:
        return f"❌ Ошибка: {str(e)}"


def save_order(user_id, username, flavor, qty, phone, lat=None, lon=None, address_text=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS lemonades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            flavor TEXT,
            quantity INTEGER,
            phone TEXT,
            latitude REAL,
            longitude REAL,
            address_text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        INSERT INTO lemonades (user_id, username, flavor, quantity, phone, latitude, longitude, address_text)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, username, flavor, qty, phone, lat, lon, address_text))
    conn.commit()
    conn.close()


def get_last_order(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT flavor, quantity, phone, address_text, latitude, longitude, created_at
        FROM lemonades WHERE user_id = ? ORDER BY created_at DESC LIMIT 1
    ''', (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row


# --- Обработчики ---
@bot.message_handler(commands=['start'])
def start(message):
    bot.send_message(
        message.chat.id,
        "🍋 Добро пожаловать в *LemonDeliver*!\n"
        "Свежевыжатый лимонад с доставкой за 30 минут.\n\n"
        "Выберите действие:",
        parse_mode='Markdown',
        reply_markup=main_menu()
    )


@bot.message_handler(func=lambda m: m.text == "Вкусы лимонада 🍹")
def show_flavors(message):
    bot.send_message(message.chat.id, "✨ Наши вкусы лимонада:")

    for flavor in FLAVORS:
        image_path = FLAVOR_IMAGES.get(flavor)
        caption = f"*{flavor}*\n\n{FLAVOR_DESCRIPTIONS[flavor]}"

        # Кнопка "Заказать этот лимонад"
        markup = InlineKeyboardMarkup()
        btn = InlineKeyboardButton("🍋 Заказать этот лимонад", callback_data=f"order_flavor:{flavor}")
        markup.add(btn)

        if os.path.exists(image_path):
            with open(image_path, 'rb') as photo:
                bot.send_photo(
                    message.chat.id,
                    photo,
                    caption=caption,
                    parse_mode='Markdown',
                    reply_markup=markup
                )
        else:
            bot.send_message(
                message.chat.id,
                caption,
                parse_mode='Markdown',
                reply_markup=markup
            )

    bot.send_message(message.chat.id, "Готовы попробовать? Закажите лимонад!", reply_markup=main_menu())


@bot.message_handler(func=lambda m: m.text == "Заказать лимонад 🍋")
def start_order(message):
    USER_STATE[message.chat.id] = {'step': STATE_WAITING_FLAVOR}
    bot.send_message(
        message.chat.id,
        "Выберите вкус лимонада:",
        reply_markup=flavors_menu()
    )


@bot.message_handler(func=lambda m: m.text == "Мой последний заказ 📦")
def show_last_order(message):
    order = get_last_order(message.from_user.id)
    if not order:
        bot.send_message(message.chat.id, "У вас пока нет заказов.", reply_markup=main_menu())
        return

    flavor, qty, phone, addr, lat, lon, dt = order
    dt = dt.split('.')[0]  # без микросекунд

    text = f"📦 Последний заказ:\n\n" \
           f"🍋 Вкус: {flavor}\n" \
           f"🔢 Количество: {qty} шт.\n" \
           f"📞 Телефон: {phone}\n" \
           f"🏠 Адрес: {addr}\n" \
           f"🕒 Дата: {dt}"

    if lat and lon:
        text += f"\n📍 [Открыть на карте](https://maps.google.com/?q={lat},{lon})"

    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_menu())


# --- Inline-обработчик: заказ по кнопке из "Вкусы лимонада"
@bot.callback_query_handler(func=lambda call: call.data.startswith("order_flavor:"))
def handle_order_flavor(call):
    flavor = call.data.split(":", 1)[1]
    USER_STATE[call.message.chat.id] = {
        'step': STATE_WAITING_QUANTITY,
        'flavor': flavor
    }
    bot.answer_callback_query(call.id, "Выбрано!")

    image_path = FLAVOR_IMAGES.get(flavor)
    caption = f"Вы выбрали: *{flavor}*\n\n{FLAVOR_DESCRIPTIONS[flavor]}\n\nСколько бутылок (1–5)?"

    if os.path.exists(image_path):
        with open(image_path, 'rb') as photo:
            bot.send_photo(
                call.message.chat.id,
                photo,
                caption=caption,
                parse_mode='Markdown',
                reply_markup=quantity_menu()
            )
    else:
        bot.send_message(
            call.message.chat.id,
            caption,
            parse_mode='Markdown',
            reply_markup=quantity_menu()
        )


# --- Пошаговый выбор вкуса (альтернативный способ)
@bot.message_handler(func=lambda m: USER_STATE.get(m.chat.id, {}).get('step') == STATE_WAITING_FLAVOR)
def choose_flavor(message):
    if message.text == "Отмена ❌":
        del USER_STATE[message.chat.id]
        bot.send_message(message.chat.id, "❌ Заказ отменён.", reply_markup=main_menu())
        return

    if message.text not in FLAVORS:
        bot.send_message(message.chat.id, "Выберите вкус из меню.")
        return

    flavor = message.text
    USER_STATE[message.chat.id]['flavor'] = flavor
    USER_STATE[message.chat.id]['step'] = STATE_WAITING_QUANTITY

    image_path = FLAVOR_IMAGES.get(flavor)
    caption = f"Вы выбрали: *{flavor}*\n\n{FLAVOR_DESCRIPTIONS[flavor]}\n\nСколько бутылок (1–5)?"

    if os.path.exists(image_path):
        with open(image_path, 'rb') as photo:
            bot.send_photo(
                message.chat.id,
                photo,
                caption=caption,
                parse_mode='Markdown',
                reply_markup=quantity_menu()
            )
    else:
        bot.send_message(
            message.chat.id,
            caption,
            parse_mode='Markdown',
            reply_markup=quantity_menu()
        )


@bot.message_handler(func=lambda m: USER_STATE.get(m.chat.id, {}).get('step') == STATE_WAITING_QUANTITY)
def choose_quantity(message):
    if message.text == "Отмена ❌":
        del USER_STATE[message.chat.id]
        bot.send_message(message.chat.id, "❌ Заказ отменён.", reply_markup=main_menu())
        return

    if not message.text.isdigit() or int(message.text) not in range(1, 6):
        bot.send_message(message.chat.id, "Введите число от 1 до 5.")
        return

    USER_STATE[message.chat.id]['quantity'] = int(message.text)
    USER_STATE[message.chat.id]['step'] = STATE_WAITING_PHONE

    bot.send_message(
        message.chat.id,
        "📞 Теперь отправьте ваш телефон:",
        reply_markup=phone_menu()
    )


@bot.message_handler(content_types=['contact'])
def receive_phone(message):
    if USER_STATE.get(message.chat.id, {}).get('step') != STATE_WAITING_PHONE:
        return

    phone = message.contact.phone_number
    USER_STATE[message.chat.id]['phone'] = phone
    USER_STATE[message.chat.id]['step'] = STATE_WAITING_LOCATION

    bot.send_message(
        message.chat.id,
        "📍 Отлично! Теперь укажите адрес доставки.\n"
        "Вы можете отправить геопозицию или ввести адрес вручную.",
        reply_markup=location_menu()
    )


# --- Обработчик: выбор локации или ручной ввод
@bot.message_handler(func=lambda m: USER_STATE.get(m.chat.id, {}).get('step') == STATE_WAITING_LOCATION)
def handle_location_step(message):
    chat_id = message.chat.id
    user_data = USER_STATE.get(chat_id)

    if not user_data:
        return

    if message.text == "Отмена ❌":
        del USER_STATE[chat_id]
        bot.send_message(chat_id, "❌ Заказ отменён.", reply_markup=main_menu())
        return

    if message.text == "✍️ Ввести адрес вручную":
        USER_STATE[chat_id]['step'] = STATE_WAITING_ADDRESS_TEXT
        bot.send_message(
            chat_id,
            "Введите полный адрес (улица, дом, квартира):",
            reply_markup=ReplyKeyboardRemove()
        )
        return

    if message.text == "📍 Отправить местоположение":
        markup = location_menu()
        bot.send_message(
            chat_id,
            "Нажмите на кнопку ниже, чтобы отправить своё местоположение:",
            reply_markup=markup
        )
        return

    # 🔥 Пользователь просто ввёл адрес — принимаем
    if message.text and len(message.text.strip()) >= 5:
        common_non_address = ['спасибо', 'привет', 'ок', 'да', 'нет', 'круто', 'понял']
        if message.text.strip().lower() in common_non_address:
            bot.send_message(
                chat_id,
                "Пожалуйста, отправьте геопозицию или введите адрес доставки.",
                reply_markup=location_menu()
            )
            return

        addr = message.text.strip()
        save_order(
            user_id=message.from_user.id,
            username=message.from_user.username or "unknown",
            flavor=user_data['flavor'],
            qty=user_data['quantity'],
            phone=user_data['phone'],
            address_text=addr
        )

        bot.send_message(
            chat_id,
            f"🎉 Заказ оформлен!\n\n"
            f"🍋 Вкус: {user_data['flavor']}\n"
            f"📦 {user_data['quantity']} бутылок\n"
            f"📞 {user_data['phone']}\n"
            f"🏠 Адрес: {addr}\n\n"
            f"🚚 Скоро свяжемся для подтверждения!",
            parse_mode='Markdown',
            reply_markup=main_menu()
        )

        if ADMIN_CHAT_ID:
            bot.send_message(
                ADMIN_CHAT_ID,
                f"🆕 Заказ (вручную)\n"
                f"Пользователь: @{message.from_user.username or 'no_username'}\n"
                f"Вкус: {user_data['flavor']}, кол-во: {user_data['quantity']}\n"
                f"Телефон: {user_data['phone']}\n"
                f"Адрес: {addr}"
            )

        del USER_STATE[chat_id]
        return

    bot.send_message(chat_id, "Адрес слишком короткий. Введите полный адрес.")


# --- Приём геолокации ---
@bot.message_handler(content_types=['location'])
def receive_location(message):
    chat_id = message.chat.id
    user_data = USER_STATE.get(chat_id)

    if not user_data or user_data.get('step') != STATE_WAITING_LOCATION:
        return

    lat = message.location.latitude
    lon = message.location.longitude

    bot.send_message(chat_id, "🔍 Определяем адрес...")
    address_text = get_address_from_coords(lat, lon)

    save_order(
        user_id=message.from_user.id,
        username=message.from_user.username or "unknown",
        flavor=user_data['flavor'],
        qty=user_data['quantity'],
        phone=user_data['phone'],
        lat=lat,
        lon=lon,
        address_text=address_text
    )

    bot.send_message(
        chat_id,
        f"🎉 Заказ оформлен!\n\n"
        f"🍋 Вкус: {user_data['flavor']}\n"
        f"📦 {user_data['quantity']} бутылок\n"
        f"📞 {user_data['phone']}\n"
        f"🏠 {address_text}\n"
        f"📍 [Карта](https://maps.google.com/?q={lat},{lon})\n\n"
        f"🚚 Курьер уже в пути!",
        parse_mode='Markdown',
        reply_markup=main_menu()
    )

    if ADMIN_CHAT_ID:
        bot.send_message(
            ADMIN_CHAT_ID,
            f"🆕 Новый заказ!\n"
            f"Пользователь: @{message.from_user.username or 'no_username'}\n"
            f"Вкус: {user_data['flavor']}, кол-во: {user_data['quantity']}\n"
            f"Телефон: {user_data['phone']}\n"
            f"Адрес: {address_text}"
        )

    del USER_STATE[chat_id]


# --- Ручной ввод адреса ---
@bot.message_handler(func=lambda m: USER_STATE.get(m.chat.id, {}).get('step') == STATE_WAITING_ADDRESS_TEXT)
def receive_address_text(message):
    addr = message.text.strip()
    if len(addr) < 5:
        bot.send_message(message.chat.id, "Адрес слишком короткий. Введите полный адрес.")
        return

    user_data = USER_STATE[message.chat.id]

    save_order(
        user_id=message.from_user.id,
        username=message.from_user.username or "unknown",
        flavor=user_data['flavor'],
        qty=user_data['quantity'],
        phone=user_data['phone'],
        address_text=addr
    )

    bot.send_message(
        message.chat.id,
        f"🎉 Заказ оформлен!\n\n"
        f"🍋 Вкус: {user_data['flavor']}\n"
        f"📦 {user_data['quantity']} бутылок\n"
        f"📞 {user_data['phone']}\n"
        f"🏠 Адрес: {addr}\n\n"
        f"🚚 Скоро свяжемся для подтверждения!",
        parse_mode='Markdown',
        reply_markup=main_menu()
    )

    if ADMIN_CHAT_ID:
        bot.send_message(
            ADMIN_CHAT_ID,
            f"🆕 Заказ (вручную)\n"
            f"Адрес: {addr}\n"
            f"Телефон: {user_data['phone']}"
        )

    del USER_STATE[message.chat.id]


# --- Запуск ---
if __name__ == '__main__':
    print("🍋 LemonDeliver бот запущен...")
    bot.polling(none_stop=True)