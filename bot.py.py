import telebot
import sqlite3
from datetime import datetime, timedelta
import re
import time
import json
from config import TOKEN, ADMIN_ID, ADMIN_GROUP_ID, GOOGLE_FORM_URL, GROUP_ID

bot = telebot.TeleBot(TOKEN)

conn = sqlite3.connect('excursions.db', check_same_thread=False)
cursor = conn.cursor()

def delete_old_dates():
    today = datetime.now().strftime("%d.%m.%Y")
    cursor.execute("DELETE FROM excursion_dates WHERE date < ?", (today,))
    conn.commit()

cursor.execute("DROP TABLE IF EXISTS excursions")
cursor.execute("DROP TABLE IF EXISTS excursion_dates")
cursor.execute("DROP TABLE IF EXISTS verified_users")
cursor.execute("DROP TABLE IF EXISTS news_log")
cursor.execute("DROP TABLE IF EXISTS ideas")
cursor.execute("DROP TABLE IF EXISTS news")
cursor.execute("DROP TABLE IF EXISTS reviews")
cursor.execute("DROP TABLE IF EXISTS users")
cursor.execute("DROP TABLE IF EXISTS support_requests")
conn.commit()

cursor.execute('''CREATE TABLE excursions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, city TEXT, description TEXT,
    price INTEGER, duration TEXT,
    photo_urls TEXT, status TEXT DEFAULT 'approved'
)''')

cursor.execute('''CREATE TABLE excursion_dates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    excursion_id INTEGER, date TEXT, time TEXT, slots INTEGER DEFAULT 10
)''')

cursor.execute('''CREATE TABLE verified_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, user_name TEXT,
    excursion_id INTEGER, excursion_name TEXT,
    verified_date TEXT,
    UNIQUE(user_id, excursion_id)
)''')

cursor.execute('''CREATE TABLE news_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER, news_date TEXT
)''')

cursor.execute('''CREATE TABLE ideas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, user_name TEXT,
    text TEXT, date TEXT, status TEXT, admin_response TEXT
)''')

cursor.execute('''CREATE TABLE news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT, date TEXT
)''')

cursor.execute('''CREATE TABLE reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    excursion_id INTEGER, user_id INTEGER,
    user_name TEXT, text TEXT, rating INTEGER, date TEXT,
    is_verified BOOLEAN DEFAULT 0
)''')

cursor.execute('''CREATE TABLE users (
    user_id INTEGER PRIMARY KEY,
    name TEXT, join_date TEXT
)''')

cursor.execute('''CREATE TABLE support_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, user_name TEXT,
    question TEXT, answer TEXT, date TEXT, status TEXT
)''')

conn.commit()

excursion_photos = {
    1: ["https://i.ibb.co/9F8fvY5/red-square.jpg", "https://i.ibb.co/QFDk8bd7/red-square2.jpg",
        "https://i.ibb.co/60dLYxkg/red-square3.jpg"],
    2: ["https://i.ibb.co/Q78BVRXb/hermitage.jpg", "https://i.ibb.co/3yM3q27Z/hermitage2.jpg",
        "https://i.ibb.co/KzrdLCH0/hermitage3.jpg"],
    3: ["https://i.ibb.co/NnQn7q9r/peterhof-fountains.jpg", "https://i.ibb.co/dw0JQpvr/peterhof2.jpg",
        "https://i.ibb.co/Xr6sgrf4/peterhof3.jpg"],
    4: ["https://i.ibb.co/gMPN36HK/kremlin.jpg", "https://i.ibb.co/mCTP4Nwm/kremlin2.jpg",
        "https://i.ibb.co/ksFtgJnB/kremlin3.jpg"],
    5: ["https://i.ibb.co/jvgqYYRz/isaac-cathedral.jpg", "https://i.ibb.co/gMMxw4ps/isaac2.jpg",
        "https://i.ibb.co/gMgdsq5d/isaac3.jpg"],
    6: ["https://i.ibb.co/2YnszB9C/peter-paul-fortress.jpg", "https://i.ibb.co/B22D8jzS/fortress2.jpg",
        "https://i.ibb.co/CpyBk7Vg/fortress3.jpg"],
    7: ["https://i.ibb.co/HDs9YjtC/vdnh.jpg", "https://i.ibb.co/9m7xsWdN/vdnh2.jpg",
        "https://i.ibb.co/d439VFRm/vdnh3.jpg"],
    8: ["https://i.ibb.co/sJtKh12g/catherine-palace.jpg", "https://i.ibb.co/tjY8yzR/catherine2.jpg",
        "https://i.ibb.co/TxkDRQL3/catherine3.jpg"],
    9: ["https://i.ibb.co/3m3QW4mZ/pavlovsk-palace.jpg", "https://i.ibb.co/xtYyG0xq/pavlovsk2.jpg",
        "https://i.ibb.co/8gRJGLDz/pavlovsk3.jpg"],
    10: ["https://i.ibb.co/sdm3H8qS/kolomenskoye-church.jpg", "https://i.ibb.co/fz3XVHwm/kolomenskoye2.jpg",
         "https://i.ibb.co/gZVn8nVK/kolomenskoye3.jpg"],
}

excursion_descriptions = {
    1: "Красная площадь — сердце Москвы и главная площадь страны. Здесь находятся Собор Василия Блаженного, Исторический музей, Мавзолей и ГУМ.",
    2: "Эрмитаж — один из величайших музеев мира, где собраны шедевры Да Винчи, Рембрандта и Тициана.",
    3: "Петергоф — знаменитая резиденция русских царей, которую называют русским Версалем. Вы увидите Большой каскад фонтанов.",
    4: "Московский Кремль — древняя крепость в центре Москвы, где находятся Успенский, Архангельский и Благовещенский соборы.",
    5: "Исаакиевский собор — главный собор Санкт-Петербурга с золотым куполом.",
    6: "Петропавловская крепость — историческое ядро Санкт-Петербурга, место основания города.",
    7: "ВДНХ — главная выставка страны, где представлены павильоны, фонтаны и арка Главного входа.",
    8: "Царское Село — императорская резиденция с Екатерининским дворцом и знаменитой Янтарной комнатой.",
    9: "Павловск — дворцово-парковый ансамбль, где можно насладиться прогулкой по живописному парку.",
    10: "Коломенское — бывшая царская резиденция, где находится Церковь Вознесения и дворец Алексея Михайловича.",
}

excursion_contacts = {
    1: ("@red_square_guide", "+7 999 111-11-11", "red.square@excursion.ru", "https://redsquare.excursion.ru"),
    2: ("@hermitage_guide", "+7 999 222-22-22", "hermitage@excursion.ru", "https://hermitage.excursion.ru"),
    3: ("@peterhof_guide", "+7 999 333-33-33", "peterhof@excursion.ru", "https://peterhof.excursion.ru"),
    4: ("@kremlin_guide", "+7 999 444-44-44", "kremlin@excursion.ru", "https://kremlin.excursion.ru"),
    5: ("@isaac_guide", "+7 999 555-55-55", "isaac@excursion.ru", "https://isaac.excursion.ru"),
    6: ("@fortress_guide", "+7 999 666-66-66", "fortress@excursion.ru", "https://fortress.excursion.ru"),
    7: ("@vdnh_guide", "+7 999 777-77-77", "vdnh@excursion.ru", "https://vdnh.excursion.ru"),
    8: ("@tsarskoe_guide", "+7 999 888-88-88", "tsarskoe@excursion.ru", "https://tsarskoe.excursion.ru"),
    9: ("@pavlovsk_guide", "+7 999 999-99-99", "pavlovsk@excursion.ru", "https://pavlovsk.excursion.ru"),
    10: ("@kolomenskoe_guide", "+7 999 000-00-00", "kolomenskoe@excursion.ru", "https://kolomenskoe.excursion.ru"),
}

excursion_times = ["10:00", "12:00", "14:00", "16:00", "18:00"]

excursions_data = [
    (1, "Красная площадь", "Москва", excursion_descriptions[1], 1500, "2 часа"),
    (2, "Эрмитаж", "Санкт-Петербург", excursion_descriptions[2], 2500, "3 часа"),
    (3, "Петергоф", "Санкт-Петербург", excursion_descriptions[3], 3000, "4 часа"),
    (4, "Московский Кремль", "Москва", excursion_descriptions[4], 2000, "2.5 часа"),
    (5, "Исаакиевский собор", "Санкт-Петербург", excursion_descriptions[5], 1000, "1.5 часа"),
    (6, "Петропавловская крепость", "Санкт-Петербург", excursion_descriptions[6], 1200, "2 часа"),
    (7, "ВДНХ", "Москва", excursion_descriptions[7], 800, "2 часа"),
    (8, "Царское Село", "Санкт-Петербург", excursion_descriptions[8], 2800, "4 часа"),
    (9, "Павловск", "Санкт-Петербург", excursion_descriptions[9], 1800, "3 часа"),
    (10, "Коломенское", "Москва", excursion_descriptions[10], 900, "2 часа"),
]

delete_old_dates()
now = datetime.now()
current_year = now.year
current_month = now.month
last_day = (datetime(current_year, current_month + 1, 1) - timedelta(days=1)).day if current_month < 12 else 31

for idx, exc in enumerate(excursions_data):
    exc_id = exc[0]
    photo_urls = json.dumps(excursion_photos.get(exc_id, []))
    cursor.execute('''INSERT INTO excursions (id, name, city, description, price, duration, photo_urls, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'approved')''',
                   (exc_id, exc[1], exc[2], exc[3], exc[4], exc[5], photo_urls))
    shift = idx % 5
    step = max(1, last_day // 15)
    days_set = set()
    for i in range(15):
        day = 1 + (shift + i * step) % last_day
        days_set.add(day)
    while len(days_set) < 15:
        for d in range(1, last_day + 1):
            if d not in days_set:
                days_set.add(d)
                break
    for day in sorted(days_set):
        date_str = f"{day:02d}.{current_month:02d}.{current_year}"
        cursor.execute("SELECT id FROM excursion_dates WHERE excursion_id = ? AND date = ?", (exc_id, date_str))
        if not cursor.fetchone():
            for time_slot in excursion_times:
                cursor.execute("INSERT INTO excursion_dates (excursion_id, date, time) VALUES (?, ?, ?)",
                               (exc_id, date_str, time_slot))
conn.commit()
pass

cursor.execute("INSERT INTO news (text, date) VALUES (?, ?)",
               ("Мы запустили нашего бота!", datetime.now().strftime("%d.%m.%Y %H:%M")))
conn.commit()

calendar_data = {}

def clean_old_dates():
    today = datetime.now().strftime("%d.%m.%Y")
    cursor.execute("DELETE FROM excursion_dates WHERE date < ?", (today,))
    conn.commit()

def notify_admin_group(text):
    if ADMIN_GROUP_ID:
        try:
            bot.send_message(ADMIN_GROUP_ID, text, parse_mode="Markdown")
        except:
            pass

def main_keyboard():
    keyboard = telebot.types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    keyboard.add("Каталог", "Поиск и фильтр")
    keyboard.add("Предложить идею", "Новости и акции")
    keyboard.add("Для туроператоров", "Тех.поддержка")
    keyboard.add("Главное меню")
    return keyboard

def get_dates_and_times(excursion_id):
    clean_old_dates()
    cursor.execute("SELECT date, time FROM excursion_dates WHERE excursion_id = ? ORDER BY date, time", (excursion_id,))
    rows = cursor.fetchall()
    if rows:
        unique_dates = {}
        for r in rows:
            if r[0] not in unique_dates:
                unique_dates[r[0]] = []
            unique_dates[r[0]].append(r[1])
        lines = [f"{d} ({', '.join(unique_dates[d])})" for d in sorted(unique_dates.keys())]
        return "Доступные даты и время:\n" + "\n".join(lines)
    return "Даты уточняйте"

def get_photo_urls(excursion_id):
    cursor.execute("SELECT photo_urls FROM excursions WHERE id = ?", (excursion_id,))
    result = cursor.fetchone()
    if result and result[0]:
        try:
            return json.loads(result[0])
        except:
            return []
    return []

def get_contacts(excursion_id):
    return excursion_contacts.get(excursion_id,
                                  ("@guide", "+7 999 999 99-99", "info@excursion.ru", "https://excursion.ru"))

def get_average_rating(excursion_id):
    cursor.execute("SELECT AVG(rating) FROM reviews WHERE excursion_id = ? AND is_verified = 1", (excursion_id,))
    result = cursor.fetchone()[0]
    return round(result, 1) if result else None

def show_calendar(call, user_id, year=None, month=None):
    today = datetime.now()
    if year is None:
        year = today.year
        month = today.month
    max_year = today.year
    max_month = today.month + 6
    while max_month > 12:
        max_month -= 12
        max_year += 1
    if year > max_year or (year == max_year and month > max_month):
        bot.answer_callback_query(call.id, "Нельзя выбрать дату дальше чем через 6 месяцев", show_alert=True)
        return
    calendar_data[user_id] = {"year": year, "month": month}
    keyboard = telebot.types.InlineKeyboardMarkup(row_width=7)
    month_names = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
                   "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
    prev_year = year
    prev_month = month - 1
    if prev_month < 1:
        prev_month = 12
        prev_year -= 1
    next_year = year
    next_month = month + 1
    if next_month > 12:
        next_month = 1
        next_year += 1
    keyboard.add(
        telebot.types.InlineKeyboardButton("Предыдущий", callback_data=f"calendar_prev_{prev_year}_{prev_month}"),
        telebot.types.InlineKeyboardButton(f"{month_names[month - 1]} {year}", callback_data="noop"),
        telebot.types.InlineKeyboardButton("Следующий", callback_data=f"calendar_next_{next_year}_{next_month}")
    )
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    keyboard.add(*[telebot.types.InlineKeyboardButton(d, callback_data="noop") for d in days])
    first_day = datetime(year, month, 1)
    start_weekday = first_day.weekday()
    if month == 12:
        last_day = datetime(year + 1, 1, 1) - timedelta(days=1)
    else:
        last_day = datetime(year, month + 1, 1) - timedelta(days=1)
    row = []
    for i in range(start_weekday):
        row.append(telebot.types.InlineKeyboardButton(" ", callback_data="noop"))
    for day in range(1, last_day.day + 1):
        current_date = datetime(year, month, day).date()
        if current_date < today.date():
            row.append(telebot.types.InlineKeyboardButton("X", callback_data=f"past_date_{day}_{month}_{year}"))
        else:
            row.append(telebot.types.InlineKeyboardButton(str(day), callback_data=f"date_{day}_{month}_{year}"))
        if len(row) == 7:
            keyboard.add(*row)
            row = []
    if row:
        while len(row) < 7:
            row.append(telebot.types.InlineKeyboardButton(" ", callback_data="noop"))
        keyboard.add(*row)
    keyboard.add(
        telebot.types.InlineKeyboardButton("Любая дата", callback_data="date_any"),
        telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter")
    )
    city_disp = user_filters.get(user_id, {}).get("city", "Любой")
    price_disp = user_filters.get(user_id, {}).get("price", "Любая")
    duration_disp = user_filters.get(user_id, {}).get("duration", "Любая")
    text = f"Поиск экскурсий\n\nШаг 4 из 5: Выберите дату\n\nГород: {city_disp}\nЦена: {price_disp}\nДлительность: {duration_disp}\n\n{month_names[month - 1]} {year}"
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)

def show_time_selection(call, user_id, selected_date):
    times = ["10:00", "12:00", "14:00", "16:00", "18:00"]
    keyboard = telebot.types.InlineKeyboardMarkup(row_width=3)
    for t in times:
        keyboard.add(telebot.types.InlineKeyboardButton(t, callback_data=f"time_{t}_{selected_date}"))
    keyboard.add(telebot.types.InlineKeyboardButton("Любое время", callback_data=f"time_any_{selected_date}"))
    keyboard.add(
        telebot.types.InlineKeyboardButton("Назад", callback_data="back_to_calendar"),
        telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter")
    )
    text = f"Поиск экскурсий\n\nШаг 5 из 5: Выберите время\n\nДата: {selected_date}\n\nВыберите удобное время начала экскурсии:"
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)

@bot.message_handler(commands=['start', 'menu'])
def start(message):
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    cursor.execute("INSERT OR IGNORE INTO users (user_id, name, join_date) VALUES (?, ?, ?)",
                   (user_id, user_name, datetime.now().strftime("%d.%m.%Y %H:%M")))
    conn.commit()
    text = f"Доброе пожаловать в экскурсионный бот, {user_name}!\n\nЗдесь вы найдете подходящую экскурсию или сможете сможете привлечь новых клиентов на ваши экскурсии.\n\nДоступные команды:\n/start - Запустить\n/menu - Главное меню\n/catalog - Каталог\n/search - Поиск и фильтр\n/idea - Предложить идея\n/news - Новости и акции\n/operator - Для туроператоров\n/support - Тех.поддержка\n/myid - Узнать свой ID\n\nИспользуйте кнопки меню ниже или напишите(нажмите) на команду:"
    bot.send_message(message.chat.id, text, reply_markup=main_keyboard())

@bot.message_handler(func=lambda message: message.text == "Главное меню")
def menu_button(message):
    start(message)

@bot.message_handler(commands=['myid'])
def my_id(message):
    user_id = message.from_user.id
    text = f"ВАШ TELEGRAM ID: {user_id}\n\nЭтот ID нужно сообщить администратору для получения верификации.\n\n/menu - Главное меню"
    bot.reply_to(message, text)

@bot.message_handler(commands=['admin'])
def admin_help(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа\n\n/menu - Главное меню")
        return
    text = """ВСЕ КОМАНДЫ АДМИНИСТРАТОРА
    Вначале айди а потом уже ответ либо название

ВЕРИФИКАЦИЯ:
/verify [ID] [Название] - Верифицировать
/unverify [ID] [Название] - Удалить верификацию
/verified_list - Список верифицированных

НОВОСТИ:
/add_news [Текст] - Добавить новость
/del_news - Список новостей
/del_news_id [ID] - Удалить новость

ОТЗЫВЫ:
/reviews_list - Список отзывов
/del_review [ID] - Удалить отзыв
/del_review_by_excursion [ID] - Удалить все отзывы на экскурсию

ИДЕИ:
/ideas_list - Список идей
/reply_idea [ID] [ответ] - Ответить на идею
/del_idea [ID] - Удалить идею

ТЕХПОДДЕРЖКА:
/support_list - Список вопросов
/reply_support [ID] [ответ] - Ответить
/del_support [ID] - Удалить вопрос

СТАТИСТИКА:
/stats - Статистика бота

РАССЫЛКА:
/broadcast [Текст] - Отправить всем

/menu - Главное меню"""
    bot.reply_to(message, text)

excursion_offset = {}

@bot.message_handler(func=lambda message: message.text == "Каталог")
@bot.message_handler(commands=['catalog'])
def catalog(message):
    user_id = message.from_user.id
    excursion_offset[user_id] = 0
    cursor.execute("SELECT id, name, city, price, duration FROM excursions WHERE status = 'approved'")
    excursions = cursor.fetchall()
    if not excursions:
        bot.send_message(message.chat.id, "Пока нет доступных экскурсий\n\n/menu - Главное меню")
        return
    total = len(excursions)
    bot.send_message(message.chat.id,
                     f"Каталог экскурсий\n\nЭкскурсий в наличие: {total} шт.\n\n/menu - Главное меню")
    show_excursions_chunk(message, excursions, 0, 3)
    if total > 3:
        show_more_keyboard = telebot.types.InlineKeyboardMarkup()
        show_more_keyboard.add(
            telebot.types.InlineKeyboardButton("Показать еще", callback_data="show_more_excursions"))
        bot.send_message(message.chat.id, "Нажмите для загрузки следующих экскурсий",
                         reply_markup=show_more_keyboard)

def show_excursions_chunk(message, excursions, start, count):
    for exc in excursions[start:start + count]:
        text = f"{exc[1]}\n\nГород: {exc[2]}\nЦена: {exc[3]} руб\nПродолжительность: {exc[4]}"
        keyboard = telebot.types.InlineKeyboardMarkup()
        keyboard.add(
            telebot.types.InlineKeyboardButton("Подробнее", callback_data=f"detail_{exc[0]}"),
            telebot.types.InlineKeyboardButton("Отзывы", callback_data=f"reviews_{exc[0]}")
        )
        photo_urls = get_photo_urls(exc[0])
        if photo_urls:
            try:
                bot.send_photo(message.chat.id, photo_urls[0], caption=text, reply_markup=keyboard)
            except:
                bot.send_message(message.chat.id, text, reply_markup=keyboard)
        else:
            bot.send_message(message.chat.id, text, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data == "show_more_excursions")
def show_more_excursions(call):
    user_id = call.from_user.id
    offset = excursion_offset.get(user_id, 0)
    cursor.execute("SELECT id, name, city, price, duration FROM excursions WHERE status = 'approved'")
    excursions = cursor.fetchall()
    total = len(excursions)
    if offset >= total:
        bot.answer_callback_query(call.id, "Все экскурсии загружены")
        bot.edit_message_text("Экскурсии закончились", call.message.chat.id, call.message.message_id)
        return
    show_excursions_chunk(call.message, excursions, offset, 3)
    new_offset = offset + 3
    excursion_offset[user_id] = new_offset
    if new_offset < total:
        show_more_keyboard = telebot.types.InlineKeyboardMarkup()
        show_more_keyboard.add(
            telebot.types.InlineKeyboardButton("Показать еще", callback_data="show_more_excursions"))
        bot.send_message(call.message.chat.id, "Нажмите для загрузки следующих экскурсий",
                         reply_markup=show_more_keyboard)
    else:
        bot.send_message(call.message.chat.id, "Экскурсии закончились\n\n/menu - Главное меню",
                         reply_markup=main_keyboard())
    bot.answer_callback_query(call.id, f"Загружено еще {min(3, total - offset)} экскурсий")

@bot.callback_query_handler(func=lambda call: call.data.startswith("past_date_"))
def past_date_error(call):
    bot.answer_callback_query(call.id, "X Эта дата уже прошла( Выберите другую дату.", show_alert=True)


@bot.callback_query_handler(func=lambda call: call.data.startswith("detail_"))
def show_detail(call):
    exc_id = int(call.data.split("_")[1])
    cursor.execute("SELECT * FROM excursions WHERE id = ?", (exc_id,))
    exc = cursor.fetchone()
    if not exc:
        bot.send_message(call.message.chat.id, "Экскурсия не найдена")
        return
    dates_text = get_dates_and_times(exc_id)
    photo_urls = get_photo_urls(exc_id)
    tg, phone, email, website = get_contacts(exc_id)
    exc_name_lower = exc[1].lower().replace(" ", "_")
    text = f"{exc[1]}\n\nГород: {exc[2]}\nЦена: {exc[4]} руб\nПродолжительность: {exc[5]}\n\nОписание:\n{exc[3]}\n\n{dates_text}\n\nВ стоимость входит: услуги гида, входные билеты\n\nКонтакты:\nTelegram: {tg}\nТелефон: {phone}\nEmail: {exc_name_lower}@excursion.ru\nСайт: https://{exc_name_lower}.excursion.ru\n\n/menu - Главное меню"
    keyboard = telebot.types.InlineKeyboardMarkup()
    keyboard.add(telebot.types.InlineKeyboardButton("Связаться", callback_data=f"contact_{exc_id}"))
    keyboard.add(telebot.types.InlineKeyboardButton("Отзывы", callback_data=f"reviews_{exc_id}"))
    keyboard.add(telebot.types.InlineKeyboardButton("Главное меню", callback_data="back_to_menu"))
    if photo_urls:
        try:
            media = []
            for i, url in enumerate(photo_urls[:3]):
                if i == 0:
                    media.append(telebot.types.InputMediaPhoto(url, caption=text))
                else:
                    media.append(telebot.types.InputMediaPhoto(url))
            bot.send_media_group(call.message.chat.id, media)
            bot.send_message(call.message.chat.id, "Действия:", reply_markup=keyboard)
        except:
            bot.send_photo(call.message.chat.id, photo_urls[0], caption=text, reply_markup=keyboard)
    else:
        bot.send_message(call.message.chat.id, text, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data.startswith("contact_"))
def show_contact(call):
    exc_id = int(call.data.split("_")[1])
    tg, phone, email, website = get_contacts(exc_id)
    cursor.execute("SELECT name FROM excursions WHERE id = ?", (exc_id,))
    exc_name = cursor.fetchone()[0]
    exc_name_lower = exc_name.lower().replace(" ", "_")
    text = f"СВЯЗАТЬСЯ С ОРГАНИЗАТОРОМ ЭКСКУРСИИ \"{exc_name}\":\n\nTelegram: {tg}\nТелефон: {phone}\nEmail: {exc_name_lower}@excursion.ru\nСайт: https://{exc_name_lower}.excursion.ru\n\nДля записи укажите название экскурсии, дату, время и количество человек.\n\n/menu - Главное меню"
    bot.send_message(call.message.chat.id, text, reply_markup=main_keyboard())
@bot.callback_query_handler(func=lambda call: call.data == "back_to_menu")
def back_to_menu(call):
    start(call.message)
@bot.callback_query_handler(func=lambda call: call.data.startswith("reviews_"))
def show_reviews(call):
    exc_id = int(call.data.split("_")[1])
    cursor.execute("SELECT name FROM excursions WHERE id = ?", (exc_id,))
    exc_name = cursor.fetchone()[0]

    cursor.execute(
        "SELECT user_name, text, rating, date FROM reviews WHERE excursion_id = ? AND is_verified = 1 ORDER BY id DESC",
        (exc_id,))
    reviews = cursor.fetchall()

    avg_rating = get_average_rating(exc_id)

    if reviews:
        rating_header = f"Средний рейтинг: {avg_rating}/5\n\n" if avg_rating else ""
        text = f"ОТЗЫВЫ НА ЭКСКУРСИЮ '{exc_name}':\n\n{rating_header}"
        for rev in reviews:
            text += f"━━━━━━━━━━━━━━━━━━━━\n{rev[0]}\nОценка: {'*' * rev[2]}\n{rev[1]}\n{rev[3]}\n"
    else:
        text = f"ОТЗЫВЫ НА ЭКСКУРСИЮ '{exc_name}'\n\nПока нет отзывов. Будьте первым!"

    keyboard = telebot.types.InlineKeyboardMarkup()
    user_id = call.from_user.id
    cursor.execute("SELECT id FROM verified_users WHERE user_id = ? AND excursion_id = ?", (user_id, exc_id))
    is_verified = cursor.fetchone()

    if is_verified:
        keyboard.add(telebot.types.InlineKeyboardButton("НАПИСАТЬ ОТЗЫВ", callback_data=f"write_review_{exc_id}"))
    else:
        keyboard.add(
            telebot.types.InlineKeyboardButton("НАПИСАТЬ ОТЗЫВ (требуется верификация)", callback_data="no_verify"))

    keyboard.add(telebot.types.InlineKeyboardButton("ГЛАВНОЕ МЕНЮ", callback_data="back_to_menu"))
    bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
@bot.callback_query_handler(func=lambda call: call.data == "no_verify")
def no_verify(call):
    user_id = call.from_user.id
    text = f"ВЫ НЕ МОЖЕТЕ НАПИСАТЬ ОТЗЫВ!\n\nЧтобы получить право писать отзывы:\n1. Посетите экскурсию\n2. Узнайте свой ID: /myid\n3. Сообщите ID администратору\n4. Администратор введет: /verify {user_id} Название_экскурсии\n\n/menu - Главное меню"
    bot.send_message(call.message.chat.id, text, reply_markup=main_keyboard())

@bot.callback_query_handler(func=lambda call: call.data.startswith("write_review_"))
def write_review(call):
    exc_id = int(call.data.split("_")[2])
    user_id = call.from_user.id
    cursor.execute("SELECT id FROM verified_users WHERE user_id = ? AND excursion_id = ?", (user_id, exc_id))
    if not cursor.fetchone():
        bot.send_message(call.message.chat.id, "Вы не верифицированы! Обратитесь к администратору.")
        return
    msg = bot.send_message(call.message.chat.id,
                           "НАПИШИТЕ ВАШ ОТЗЫВ:\n\nОпишите впечатления от экскурсии.\nВ конце поставьте оценку (1-5)\n\nПример: Экскурсия понравилась! Оценка: 5\n\n/menu - Главное меню")
    bot.register_next_step_handler(msg, save_review, exc_id)

def save_review(message, exc_id):
    review_text = message.text
    rating_match = re.search(r'Оценка:\s*(\d)', review_text)
    rating = int(rating_match.group(1)) if rating_match else 5
    rating = min(max(rating, 1), 5)
    user_name = message.from_user.first_name
    cursor.execute('''INSERT INTO reviews (excursion_id, user_id, user_name, text, rating, date, is_verified)
                      VALUES (?, ?, ?, ?, ?, ?, 1)''',
                   (exc_id, message.from_user.id, user_name, review_text, rating,
                    datetime.now().strftime("%d.%m.%Y %H:%M")))
    conn.commit()
    notify_admin_group(
        f"НОВЫЙ ОТЗЫВ!\n\n{user_name} (ID: {message.from_user.id})\nОценка: {'*' * rating}\n{review_text[:200]}")
    bot.send_message(message.chat.id,
                     f"СПАСИБО ЗА ОТЗЫВ!\n\nВаша оценка: {'*' * rating}\nОтзыв опубликован.\n\n/menu - Главное меню",
                     reply_markup=main_keyboard())

user_filters = {}

@bot.message_handler(func=lambda message: message.text == "Поиск и фильтр")
@bot.message_handler(commands=['search'])
def filter_start(message):
    user_filters[message.from_user.id] = {}
    text = "Поиск экскурсий\n\nШаг 1 из 5: Выберите город"
    keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(telebot.types.InlineKeyboardButton("Москва", callback_data="city_Москва"))
    keyboard.add(telebot.types.InlineKeyboardButton("Санкт-Петербург", callback_data="city_Санкт-Петербург"))
    keyboard.add(telebot.types.InlineKeyboardButton("Другой", callback_data="city_другой"))
    keyboard.add(telebot.types.InlineKeyboardButton("Пропустить", callback_data="skip_city"))
    keyboard.add(telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter"))
    bot.send_message(message.chat.id, text, reply_markup=keyboard)

@bot.callback_query_handler(
    func=lambda call: call.data in ["city_Москва", "city_Санкт-Петербург", "city_другой", "skip_city", "cancel_filter"])
def filter_city(call):
    if call.data == "cancel_filter":
        bot.answer_callback_query(call.id, "Поиск отменен")
        bot.edit_message_text("Поиск отменен", call.message.chat.id, call.message.message_id)
        start(call.message)
        return
    user_id = call.from_user.id
    if call.data.startswith("city_"):
        city = call.data.replace("city_", "")
        if city != "skip_city" and city != "другой":
            user_filters[user_id]["city"] = city
    city_disp = user_filters[user_id].get("city", "Любой")
    text = f"Поиск экскурсий\n\nШаг 2 из 5: Выберите цену\n\nГород: {city_disp}"
    keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        telebot.types.InlineKeyboardButton("До 2000 руб", callback_data="price_2000"),
        telebot.types.InlineKeyboardButton("До 5000 руб", callback_data="price_5000"),
        telebot.types.InlineKeyboardButton("Более 5000 руб", callback_data="price_5000+"),
        telebot.types.InlineKeyboardButton("Любая цена", callback_data="price_any")
    )
    keyboard.add(
        telebot.types.InlineKeyboardButton("Назад", callback_data="back_city"),
        telebot.types.InlineKeyboardButton("Пропустить", callback_data="skip_price"),
        telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter")
    )
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)

@bot.callback_query_handler(
    func=lambda call: call.data in ["back_city", "skip_price", "back_price", "skip_duration", "back_duration",
                                    "skip_time", "back_time", "price_2000", "price_5000", "price_5000+", "price_any",
                                    "duration_1", "duration_2", "duration_3", "duration_any"])
def filter_price_duration(call):
    user_id = call.from_user.id
    if call.data == "back_city":
        filter_start(call.message)
        return
    if call.data == "skip_price":
        city_disp = user_filters[user_id].get("city", "Любой")
        text = f"Поиск экскурсий\n\nШаг 3 из 5: Выберите длительность\n\nГород: {city_disp}\nЦена: Любая"
        keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            telebot.types.InlineKeyboardButton("До 1 часа", callback_data="duration_1"),
            telebot.types.InlineKeyboardButton("До 2 часов", callback_data="duration_2"),
            telebot.types.InlineKeyboardButton("Более 3 часов", callback_data="duration_3"),
            telebot.types.InlineKeyboardButton("Любая", callback_data="duration_any")
        )
        keyboard.add(
            telebot.types.InlineKeyboardButton("Назад", callback_data="back_price"),
            telebot.types.InlineKeyboardButton("Пропустить", callback_data="skip_duration"),
            telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter")
        )
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)
        return
    if call.data.startswith("price_"):
        price = call.data.replace("price_", "")
        user_filters[user_id]["price"] = price
        city_disp = user_filters[user_id].get("city", "Любой")
        price_disp = user_filters[user_id].get("price", "Любая")
        text = f"Поиск экскурсий\n\nШаг 3 из 5: Выберите длительность\n\nГород: {city_disp}\nЦена: {price_disp}"
        keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            telebot.types.InlineKeyboardButton("До 1 часа", callback_data="duration_1"),
            telebot.types.InlineKeyboardButton("До 2 часов", callback_data="duration_2"),
            telebot.types.InlineKeyboardButton("Более 3 часов", callback_data="duration_3"),
            telebot.types.InlineKeyboardButton("Любая", callback_data="duration_any")
        )
        keyboard.add(
            telebot.types.InlineKeyboardButton("Назад", callback_data="back_price"),
            telebot.types.InlineKeyboardButton("Пропустить", callback_data="skip_duration"),
            telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter")
        )
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)
        return
    if call.data == "back_price":
        city_disp = user_filters[user_id].get("city", "Любой")
        text = f"Поиск экскурсий\n\nШаг 2 из 5: Выберите цену\n\nГород: {city_disp}"
        keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            telebot.types.InlineKeyboardButton("До 2000 руб", callback_data="price_2000"),
            telebot.types.InlineKeyboardButton("До 5000 руб", callback_data="price_5000"),
            telebot.types.InlineKeyboardButton("Более 5000 руб", callback_data="price_5000+"),
            telebot.types.InlineKeyboardButton("Любая", callback_data="price_any")
        )
        keyboard.add(
            telebot.types.InlineKeyboardButton("Назад", callback_data="back_city"),
            telebot.types.InlineKeyboardButton("Пропустить", callback_data="skip_price"),
            telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter")
        )
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)
        return
    if call.data == "skip_duration":
        show_calendar(call, user_id)
        return
    if call.data == "back_duration":
        city_disp = user_filters[user_id].get("city", "Любой")
        price_disp = user_filters[user_id].get("price", "Любая")
        text = f"Поиск экскурсий\n\nШаг 3 из 5: Выберите длительность\n\nГород: {city_disp}\nЦена: {price_disp}"
        keyboard = telebot.types.InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            telebot.types.InlineKeyboardButton("До 1 часа", callback_data="duration_1"),
            telebot.types.InlineKeyboardButton("До 2 часов", callback_data="duration_2"),
            telebot.types.InlineKeyboardButton("Более 3 часов", callback_data="duration_3"),
            telebot.types.InlineKeyboardButton("Любая", callback_data="duration_any")
        )
        keyboard.add(
            telebot.types.InlineKeyboardButton("Назад", callback_data="back_price"),
            telebot.types.InlineKeyboardButton("Пропустить", callback_data="skip_duration"),
            telebot.types.InlineKeyboardButton("Отменить", callback_data="cancel_filter")
        )
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)
        return
    if call.data.startswith("duration_"):
        duration = call.data.replace("duration_", "")
        user_filters[user_id]["duration"] = duration
        show_calendar(call, user_id)
        return

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("calendar_prev_") or call.data.startswith("calendar_next_"))
def calendar_navigate(call):
    data = call.data.split("_")
    year = int(data[2])
    month = int(data[3])
    user_id = call.from_user.id
    show_calendar(call, user_id, year, month)

@bot.callback_query_handler(func=lambda call: call.data.startswith("date_"))
def date_selected(call):
    user_id = call.from_user.id
    data = call.data.split("_")
    if len(data) >= 3 and data[0] == "date" and data[1] != "any":
        day = int(data[1])
        month = int(data[2])
        year = int(data[3])
        selected_date = f"{day:02d}.{month:02d}.{year}"
        cursor.execute("SELECT id FROM excursion_dates WHERE date = ? AND date >= ?",
                       (selected_date, datetime.now().strftime("%d.%m.%Y")))
        if cursor.fetchone():
            show_time_selection(call, user_id, selected_date)
        else:
            bot.answer_callback_query(call.id, "На эту дату нет экскурсий, выберите другую", show_alert=True)
            show_calendar(call, user_id, year, month)
    else:
        show_time_selection(call, user_id, "Любая")

@bot.callback_query_handler(func=lambda call: call.data.startswith("time_"))
def time_selected(call):
    user_id = call.from_user.id
    data = call.data.split("_")
    if data[1] == "any":
        selected_time = "Любое"
        selected_date = data[2]
    else:
        selected_time = data[1]
        selected_date = data[2]
    perform_search(call, user_id, selected_date, selected_time)

@bot.callback_query_handler(func=lambda call: call.data == "back_to_calendar")
def back_to_calendar(call):
    user_id = call.from_user.id
    today = datetime.now()
    show_calendar(call, user_id, today.year, today.month)

@bot.callback_query_handler(func=lambda call: call.data == "date_any")
def date_any(call):
    user_id = call.from_user.id
    perform_search(call, user_id, "Любая", "Любое")

@bot.callback_query_handler(func=lambda call: call.data == "noop")
def noop(call):
    pass

def perform_search(call, user_id, selected_date, selected_time):
    filters = user_filters.get(user_id, {})
    query = "SELECT id, name, city, price, duration FROM excursions WHERE status = 'approved'"
    params = []
    if filters.get("city") and filters["city"] not in ["Любой", None]:
        query += " AND city = ?"
        params.append(filters["city"])
    if filters.get("price"):
        if filters["price"] == "2000":
            query += " AND price <= 2000"
        elif filters["price"] == "5000":
            query += " AND price <= 5000"
        elif filters["price"] == "5000+":
            query += " AND price > 5000"
    if filters.get("duration"):
        if filters["duration"] == "1":
            query += " AND CAST(SUBSTR(duration, 1, INSTR(duration, ' ')-1) AS REAL) <= 1"
        elif filters["duration"] == "2":
            query += " AND CAST(SUBSTR(duration, 1, INSTR(duration, ' ')-1) AS REAL) <= 2"
        elif filters["duration"] == "3":
            query += " AND CAST(SUBSTR(duration, 1, INSTR(duration, ' ')-1) AS REAL) > 3"
    cursor.execute(query, params)
    results = cursor.fetchall()
    if selected_date != "Любая" or selected_time != "Любое":
        filtered_results = []
        for exc in results:
            date_ok = True
            time_ok = True
            if selected_date != "Любая":
                date_ok = False
                cursor.execute("SELECT id FROM excursion_dates WHERE excursion_id = ? AND date = ?",
                               (exc[0], selected_date))
                if cursor.fetchone():
                    date_ok = True
            if selected_time != "Любое" and date_ok:
                time_ok = False
                cursor.execute("SELECT id FROM excursion_dates WHERE excursion_id = ? AND date = ? AND time = ?",
                               (exc[0], selected_date, selected_time))
                if cursor.fetchone():
                    time_ok = True
            if date_ok and time_ok:
                filtered_results.append(exc)
        results = filtered_results
    city_disp = filters.get("city", "Любой")
    price_disp = filters.get("price", "Любая")
    duration_disp = filters.get("duration", "Любая")
    if results:
        bot.answer_callback_query(call.id, f"Найдено {len(results)} экскурсий")
        bot.edit_message_text(
            f"Найдено {len(results)} экскурсий\n\nФильтры:\nГород: {city_disp}\nЦена: {price_disp}\nДлительность: {duration_disp}\nДата: {selected_date}\nВремя: {selected_time}\n\nРезультаты:",
            call.message.chat.id, call.message.message_id)
        for exc in results:
            dates_text = get_dates_and_times(exc[0])
            photo_urls = get_photo_urls(exc[0])
            text = f"{exc[1]}\n\n{exc[2]} | {exc[4]} | {exc[3]} руб\n{dates_text}"
            keyboard = telebot.types.InlineKeyboardMarkup()
            keyboard.add(telebot.types.InlineKeyboardButton("Подробнее", callback_data=f"detail_{exc[0]}"))
            keyboard.add(telebot.types.InlineKeyboardButton("Отзывы", callback_data=f"reviews_{exc[0]}"))
            if photo_urls:
                try:
                    bot.send_photo(call.message.chat.id, photo_urls[0], caption=text, reply_markup=keyboard)
                except:
                    bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
            else:
                bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        keyboard = telebot.types.InlineKeyboardMarkup()
        keyboard.add(
            telebot.types.InlineKeyboardButton("Сбросить фильтры", callback_data="reset_filters"),
            telebot.types.InlineKeyboardButton("Изменить фильтры", callback_data="change_filters")
        )
        bot.send_message(call.message.chat.id, "━━━━━━━━━━━━━━━━━━━━", reply_markup=keyboard)
        bot.send_message(call.message.chat.id, "/menu - Главное меню", reply_markup=main_keyboard())
    else:
        text = f"По вашему запросу ничего не найдено\n\nФильтры:\nГород: {city_disp}\nЦена: {price_disp}\nДлительность: {duration_disp}\nДата: {selected_date}\nВремя: {selected_time}\n\nПопробуйте изменить условия поиска.\n\n/menu - Главное меню"
        keyboard = telebot.types.InlineKeyboardMarkup()
        keyboard.add(
            telebot.types.InlineKeyboardButton("Сбросить фильтры", callback_data="reset_filters"),
            telebot.types.InlineKeyboardButton("Изменить фильтры", callback_data="change_filters")
        )
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data in ["reset_filters", "change_filters"])
def reset_or_change(call):
    user_id = call.from_user.id
    if call.data == "reset_filters":
        if user_id in user_filters:
            del user_filters[user_id]
        bot.answer_callback_query(call.id, "Фильтры сброшены")
        bot.edit_message_text("Фильтры сброшены!\n\n/menu - Главное меню", call.message.chat.id,
                              call.message.message_id)
        catalog(call.message)
    else:
        filter_start(call.message)

@bot.message_handler(func=lambda message: message.text == "Предложить идею")
@bot.message_handler(commands=['idea'])
def idea_menu(message):
    user_id = message.from_user.id
    cursor.execute("SELECT id, text, date, status, admin_response FROM ideas WHERE user_id = ? ORDER BY id DESC",
                   (user_id,))
    ideas = cursor.fetchall()
    if ideas:
        text = "ВАШИ ИДЕИ:\n\n"
        for idea in ideas:
            status_emoji = "Одобрено" if idea[3] == "approved" else "На рассмотрении"
            text += f"━━━━━━━━━━━━━━━━━━━━\n{idea[1]}\n{idea[2]} {status_emoji}\n"
            if idea[4]:
                text += f"Ответ: {idea[4]}\n"
    else:
        text = "У вас пока нет идей. Напишите свою идею!"
    keyboard = telebot.types.InlineKeyboardMarkup()
    keyboard.add(telebot.types.InlineKeyboardButton("Написать идею", callback_data="write_idea"))
    bot.send_message(message.chat.id, text, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data == "write_idea")
def write_idea(call):
    msg = bot.send_message(call.message.chat.id,
                           "НАПИШИТЕ ВАШУ ИДЕЮ:\n(Для отмены /cancel)\n\n/menu - Главное меню")
    bot.register_next_step_handler(msg, save_idea)

def save_idea(message):
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "Отменено\n\n/menu - Главное меню", reply_markup=main_keyboard())
        return
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    idea_text = message.text
    cursor.execute('''INSERT INTO ideas (user_id, user_name, text, date, status)
                      VALUES (?, ?, ?, ?, 'pending')''',
                   (user_id, user_name, idea_text, datetime.now().strftime("%d.%m.%Y %H:%M")))
    idea_id = cursor.lastrowid
    conn.commit()
    bot.send_message(message.chat.id,
                     "ИДЕЯ ОТПРАВЛЕНА! Администратор рассмотрит её и ответит.\n\n/menu - Главное меню",
                     reply_markup=main_keyboard())
    notify_admin_group(
        f"НОВАЯ ИДЕЯ! (ID: {idea_id})\n\n{user_name} (ID: {user_id})\n{idea_text}\n\nОтвет: /reply_idea {idea_id} [ответ]\nУдалить: /del_idea {idea_id}")

@bot.message_handler(commands=['reply_idea'])
def reply_to_idea(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа\n\n/menu - Главное меню")
        return
    try:
        parts = message.text.split(' ', 2)
        if len(parts) < 3:
            bot.reply_to(message, "Используйте: /reply_idea [ID] [ответ]\nПример: /reply_idea 5 Спасибо за идею!")
            return
        idea_id = int(parts[1])
        answer = parts[2]
        cursor.execute("SELECT user_id FROM ideas WHERE id = ?", (idea_id,))
        result = cursor.fetchone()
        if result:
            user_id = result[0]
            cursor.execute("UPDATE ideas SET status = 'approved', admin_response = ? WHERE id = ?", (answer, idea_id))
            conn.commit()
            bot.send_message(user_id,
                             f"ОТВЕТ НА ВАШУ ИДЕЮ!\n\n{answer}\n\nСпасибо за участие!\n\n/menu - Главное меню")
            bot.reply_to(message, f"Ответ отправлен на идею #{idea_id}!")
        else:
            bot.reply_to(message, "Идея не найдена")
    except:
        bot.reply_to(message, "Ошибка. Используйте: /reply_idea [ID] [ответ]")

@bot.message_handler(commands=['del_idea'])
def del_idea(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    try:
        parts = message.text.split()
        if len(parts) < 2:
            bot.reply_to(message, "Используйте: /del_idea [ID]")
            return
        idea_id = int(parts[1])
        cursor.execute("DELETE FROM ideas WHERE id = ?", (idea_id,))
        conn.commit()
        bot.reply_to(message, f"Идея #{idea_id} удалена!")
    except:
        bot.reply_to(message, "Ошибка. Используйте: /del_idea [ID]")

@bot.message_handler(commands=['ideas_list'])
def ideas_list(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    cursor.execute("SELECT id, user_id, user_name, text, date, status FROM ideas ORDER BY id DESC LIMIT 20")
    ideas = cursor.fetchall()
    if not ideas:
        bot.reply_to(message, "Нет идей")
        return
    text = "СПИСОК ИДЕЙ:\n\n"
    for idea in ideas:
        status_emoji = "Одобрено" if idea[5] == "approved" else "На рассмотрении"
        text += f"ID: {idea[0]} | {idea[2]} (ID: {idea[1]}) | {idea[4]} {status_emoji}\n{idea[3][:80]}...\nОтвет: /reply_idea {idea[0]} [ответ]\nУдалить: /del_idea {idea[0]}\n\n"
    bot.reply_to(message, text)

@bot.message_handler(func=lambda message: message.text == "Новости и акции")
@bot.message_handler(commands=['news'])
def show_news(message):
    cursor.execute("SELECT text, date FROM news ORDER BY id DESC LIMIT 10")
    news_list = cursor.fetchall()
    if news_list:
        text = "НОВОСТИ И АКЦИИ:\n\n"
        for news_item in news_list:
            text += f"━━━━━━━━━━━━━━━━━━━━\n{news_item[0]}\n{news_item[1]}\n"
    else:
        text = "Пока нет новостей"
    bot.send_message(message.chat.id, text, reply_markup=main_keyboard())

@bot.message_handler(commands=['add_news'])
def add_news_command(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    news_text = message.text.replace('/add_news', '').strip()
    if not news_text:
        bot.reply_to(message, "Используйте: /add_news [Текст новости]")
        return
    cursor.execute("INSERT INTO news (text, date) VALUES (?, ?)",
                   (news_text, datetime.now().strftime("%d.%m.%Y %H:%M")))
    conn.commit()
    notify_admin_group(f"НОВАЯ НОВОСТЬ!\n\n{news_text}")
    bot.reply_to(message, f"Новость добавлена!")

@bot.message_handler(commands=['del_news'])
def del_news_list(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    cursor.execute("SELECT id, text, date FROM news ORDER BY id DESC LIMIT 10")
    news_list = cursor.fetchall()
    if not news_list:
        bot.reply_to(message, "Нет новостей")
        return
    text = "СПИСОК НОВОСТЕЙ:\n\n"
    for news in news_list:
        text += f"ID: {news[0]} | {news[2]}\n{news[1][:50]}...\n\n"
    text += "Удалить: /del_news_id [ID]"
    bot.reply_to(message, text)

@bot.message_handler(commands=['del_news_id'])
def del_news_by_id(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    try:
        parts = message.text.split()
        if len(parts) < 2:
            bot.reply_to(message, "Используйте: /del_news_id [ID]")
            return
        news_id = int(parts[1])
        cursor.execute("DELETE FROM news WHERE id = ?", (news_id,))
        conn.commit()
        bot.reply_to(message, f"Новость #{news_id} удалена!")
    except:
        bot.reply_to(message, "Ошибка. Используйте: /del_news_id [ID]")

@bot.message_handler(func=lambda message: message.text == "Тех.поддержка")
@bot.message_handler(commands=['support'])
def support_chat(message):
    user_id = message.from_user.id
    cursor.execute("SELECT id, question, answer, date, status FROM support_requests WHERE user_id = ? ORDER BY id DESC",
                   (user_id,))
    questions = cursor.fetchall()
    if questions:
        text = "ВАШИ ВОПРОСЫ В ТЕХПОДДЕРЖКУ:\n\n"
        for q in questions:
            status_emoji = "Отвечен" if q[4] == "answered" else "На рассмотрении"
            text += f"━━━━━━━━━━━━━━━━━━━━\n{q[1]}\n{q[3]} {status_emoji}\n"
            if q[2]:
                text += f"Ответ: {q[2]}\n"
    else:
        text = "У вас пока нет вопросов. Напишите свой вопрос!"
    keyboard = telebot.types.InlineKeyboardMarkup()
    keyboard.add(telebot.types.InlineKeyboardButton("Задать вопрос", callback_data="write_support"))
    bot.send_message(message.chat.id, text, reply_markup=keyboard)

@bot.callback_query_handler(func=lambda call: call.data == "write_support")
def write_support(call):
    msg = bot.send_message(call.message.chat.id,
                           "НАПИШИТЕ ВАШ ВОПРОС:\n(Для отмены /cancel)\n\n/menu - Главное меню")
    bot.register_next_step_handler(msg, save_support)

def save_support(message):
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "Отменено\n\n/menu - Главное меню", reply_markup=main_keyboard())
        return
    user_id = message.from_user.id
    user_name = message.from_user.first_name
    question = message.text
    cursor.execute('''INSERT INTO support_requests (user_id, user_name, question, date, status)
                      VALUES (?, ?, ?, ?, 'pending')''',
                   (user_id, user_name, question, datetime.now().strftime("%d.%m.%Y %H:%M")))
    support_id = cursor.lastrowid
    conn.commit()
    bot.send_message(message.chat.id,
                     "ВОПРОС ОТПРАВЛЕН! Администратор ответит в ближайшее время.\n\n/menu - Главное меню",
                     reply_markup=main_keyboard())
    notify_admin_group(
        f"НОВЫЙ ВОПРОС! (ID: {support_id})\n\n{user_name} (ID: {user_id})\n{question}\n\nОтвет: /reply_support {user_id} [ответ]\nУдалить: /del_support {support_id}")

@bot.message_handler(commands=['reply_support'])
def reply_to_support(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа\n\n/menu - Главное меню")
        return
    try:
        parts = message.text.split(' ', 2)
        if len(parts) < 3:
            bot.reply_to(message,
                         "Используйте: /reply_support [ID] [ответ]\nПример: /reply_support 123456789 Спасибо за вопрос!")
            return
        user_id = int(parts[1])
        answer = parts[2]
        bot.send_message(user_id,
                         f"ОТВЕТ ОТ ТЕХПОДДЕРЖКИ:\n\n{answer}\n\nЕсли остались вопросы, напишите снова.\n\n/menu - Главное меню")
        cursor.execute(
            "UPDATE support_requests SET answer = ?, status = 'answered' WHERE user_id = ? AND status = 'pending'",
            (answer, user_id))
        conn.commit()
        bot.reply_to(message, f"Ответ отправлен пользователю {user_id}!")
    except:
        bot.reply_to(message, "Ошибка. Используйте: /reply_support [ID] [ответ]")

@bot.message_handler(commands=['support_list'])
def support_list(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    cursor.execute(
        "SELECT id, user_id, user_name, question, date, status FROM support_requests ORDER BY id DESC LIMIT 30")
    questions = cursor.fetchall()
    if not questions:
        bot.reply_to(message, "Нет вопросов")
        return
    text = "СПИСОК ВОПРОСОВ:\n\n"
    for q in questions:
        status_emoji = "На рассмотрении" if q[5] == "pending" else "Отвечен"
        text += f"ID: {q[0]} | {q[2]} (ID: {q[1]}) | {q[4]} {status_emoji}\n{q[3][:80]}...\nОтвет: /reply_support {q[1]} [ответ]\nУдалить: /del_support {q[0]}\n\n"
    bot.reply_to(message, text)

@bot.message_handler(commands=['del_support'])
def del_support(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    try:
        parts = message.text.split()
        if len(parts) < 2:
            bot.reply_to(message, "Используйте: /del_support [ID]")
            return
        support_id = int(parts[1])
        cursor.execute("DELETE FROM support_requests WHERE id = ?", (support_id,))
        conn.commit()
        bot.reply_to(message, f"Вопрос #{support_id} удален!")
    except:
        bot.reply_to(message, "Ошибка. Используйте: /del_support [ID]")

@bot.message_handler(commands=['reviews_list'])
def reviews_list(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    cursor.execute('''
        SELECT r.id, r.user_id, r.user_name, r.text, r.rating, r.date, e.id, e.name 
        FROM reviews r 
        JOIN excursions e ON r.excursion_id = e.id 
        ORDER BY r.id DESC 
        LIMIT 30
    ''')
    reviews = cursor.fetchall()
    if not reviews:
        bot.reply_to(message, "Нет отзывов")
        return
    text = "СПИСОК ОТЗЫВОВ:\n\n"
    for rev in reviews:
        text += f"━━━━━━━━━━━━━━━━━━━━\n"
        text += f"ID отзыва: {rev[0]}\n"
        text += f"Экскурсия: {rev[7]} (ID: {rev[6]})\n"
        text += f"{rev[2]} (ID: {rev[1]})\n"
        text += f"Оценка: {'*' * rev[4]}\n"
        text += f"{rev[3][:80]}...\n"
        text += f"{rev[5]}\n"
        text += f"Удалить: /del_review {rev[0]}\n"
        text += f"Удалить все отзывы на экскурсию: /del_review_by_excursion {rev[6]}\n"
    bot.reply_to(message, text)

@bot.message_handler(commands=['del_review'])
def del_review(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа\n\n/menu - Главное меню")
        return
    try:
        parts = message.text.split()
        if len(parts) < 2:
            bot.reply_to(message, "Используйте: /del_review [ID_отзыва]")
            return
        review_id = int(parts[1])
        cursor.execute("SELECT id, user_id, user_name, text, rating, excursion_id FROM reviews WHERE id = ?",
                       (review_id,))
        review = cursor.fetchone()
        if not review:
            bot.reply_to(message, f"Отзыв с ID {review_id} не найден")
            return
        cursor.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
        conn.commit()
        bot.reply_to(message,
                     f"Отзыв #{review_id} удален!\n\n{review[2]}\nОценка: {review[4]}\n{review[3][:100]}...")
        notify_admin_group(f"УДАЛЕН ОТЗЫВ #{review_id}\n\n{review[2]}\nОценка: {review[4]}\n{review[3][:100]}")
    except ValueError:
        bot.reply_to(message, "ID должен быть числом\n\nИспользуйте: /del_review [ID_отзыва]")
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(commands=['del_review_by_excursion'])
def del_review_by_excursion(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа\n\n/menu - Главное меню")
        return
    try:
        parts = message.text.split()
        if len(parts) < 2:
            bot.reply_to(message, "Используйте: /del_review_by_excursion [ID_экскурсии]")
            return
        excursion_id = int(parts[1])
        cursor.execute("SELECT name FROM excursions WHERE id = ?", (excursion_id,))
        exc = cursor.fetchone()
        if not exc:
            bot.reply_to(message, f"Экскурсия с ID {excursion_id} не найдена")
            return
        excursion_name = exc[0]
        cursor.execute("SELECT COUNT(*) FROM reviews WHERE excursion_id = ?", (excursion_id,))
        count = cursor.fetchone()[0]
        if count == 0:
            bot.reply_to(message, f"На экскурсию '{excursion_name}' (ID: {excursion_id}) нет отзывов")
            return
        cursor.execute("DELETE FROM reviews WHERE excursion_id = ?", (excursion_id,))
        conn.commit()
        bot.reply_to(message, f"Удалено {count} отзывов на экскурсию '{excursion_name}' (ID: {excursion_id})")
        notify_admin_group(
            f"УДАЛЕНЫ ВСЕ ОТЗЫВЫ!\n\nЭкскурсия: {excursion_name} (ID: {excursion_id})\nУдалено отзывов: {count}")
    except ValueError:
        bot.reply_to(message, "ID должен быть числом\n\nИспользуйте: /del_review_by_excursion [ID_экскурсии]")
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}")

@bot.message_handler(commands=['verify'])
def verify_user(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа\n\n/menu - Главное меню")
        return
    try:
        parts = message.text.split(' ', 2)
        if len(parts) < 3:
            bot.reply_to(message,
                         "Используйте: /verify [ID] [Название экскурсии]\nПример: /verify 123456789 Красная площадь")
            return
        user_id = int(parts[1])
        excursion_name = parts[2]
        cursor.execute("SELECT id, name FROM excursions WHERE name LIKE ?", (f"%{excursion_name}%",))
        exc = cursor.fetchone()
        if not exc:
            bot.reply_to(message, f"Экскурсия '{excursion_name}' не найдена")
            return
        excursion_id = exc[0]
        excursion_full_name = exc[1]
        cursor.execute("SELECT name FROM users WHERE user_id = ?", (user_id,))
        user = cursor.fetchone()
        user_name = user[0] if user else "Пользователь"
        cursor.execute('''INSERT OR REPLACE INTO verified_users (user_id, user_name, excursion_id, excursion_name, verified_date)
                          VALUES (?, ?, ?, ?, ?)''',
                       (user_id, user_name, excursion_id, excursion_full_name,
                        datetime.now().strftime("%d.%m.%Y %H:%M")))
        conn.commit()
        bot.send_message(user_id,
                         f"ВЫ ВЕРИФИЦИРОВАНЫ!\n\nЭкскурсия: {excursion_full_name}\n\nТеперь вы можете писать отзывы!\n\n/menu - Главное меню")
        bot.reply_to(message,
                     f"Пользователь {user_name} (ID: {user_id}) ВЕРИФИЦИРОВАН для экскурсии '{excursion_full_name}'!")
        notify_admin_group(
            f"НОВЫЙ ВЕРИФИЦИРОВАННЫЙ!\n\n{user_name} (ID: {user_id})\nЭкскурсия: {excursion_full_name}")
    except:
        bot.reply_to(message, "Ошибка. Используйте: /verify [ID] [Название экскурсии]")

@bot.message_handler(commands=['unverify'])
def unverify_user(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа\n\n/menu - Главное меню")
        return
    try:
        parts = message.text.split(' ', 2)
        if len(parts) < 3:
            bot.reply_to(message,
                         "Используйте: /unverify [ID] [Название экскурсии]\nПример: /unverify 123456789 Красная площадь")
            return
        user_id = int(parts[1])
        excursion_name = parts[2]
        cursor.execute(
            "SELECT id, user_name, excursion_name FROM verified_users WHERE user_id = ? AND excursion_name LIKE ?",
            (user_id, f"%{excursion_name}%"))
        result = cursor.fetchone()
        if not result:
            bot.reply_to(message,
                         f"Верификация для пользователя {user_id} на экскурсию '{excursion_name}' не найдена")
            return
        verified_id = result[0]
        user_name = result[1]
        excursion_full_name = result[2]
        cursor.execute("DELETE FROM verified_users WHERE id = ?", (verified_id,))
        conn.commit()
        bot.send_message(user_id,
                         f"ВАША ВЕРИФИКАЦИЯ ОТОЗВАНА!\n\nЭкскурсия: {excursion_full_name}\nТеперь вы не можете писать отзывы на эту экскурсию.\n\n/menu - Главное меню")
        bot.reply_to(message,
                     f"Верификация удалена!\n\nПользователь: {user_name} (ID: {user_id})\nЭкскурсия: {excursion_full_name}")
        notify_admin_group(
            f"ВЕРИФИКАЦИЯ УДАЛЕНА!\n\n{user_name} (ID: {user_id})\nЭкскурсия: {excursion_full_name}")
    except Exception as e:
        bot.reply_to(message, f"Ошибка: {e}\n\nИспользуйте: /unverify [ID] [Название экскурсии]")

@bot.message_handler(commands=['verified_list'])
def verified_list(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    cursor.execute(
        "SELECT user_id, user_name, excursion_name, verified_date FROM verified_users ORDER BY id DESC LIMIT 30")
    users = cursor.fetchall()
    if not users:
        bot.reply_to(message, "Нет верифицированных пользователей")
        return
    text = "СПИСОК ВЕРИФИЦИРОВАННЫХ:\n\n"
    for user in users:
        text += f"{user[0]} | {user[1]}\nЭкскурсия: {user[2]}\n{user[3]}\n\n"
    bot.reply_to(message, text)

@bot.message_handler(commands=['stats'])
def cmd_stats(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    cursor.execute("SELECT COUNT(*) FROM excursions")
    exc = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM users")
    users = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM reviews")
    rev = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM ideas WHERE status='pending'")
    ideas = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM support_requests WHERE status='pending'")
    support = cursor.fetchone()[0]
    text = f"СТАТИСТИКА БОТА\n\nЭкскурсий: {exc}\nПользователей: {users}\nОтзывов: {rev}\nИдей без ответа: {ideas}\nВопросов без ответа: {support}\n\n/menu - Главное меню"
    bot.reply_to(message, text)

@bot.message_handler(commands=['broadcast'])
def broadcast_command(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Нет доступа")
        return
    broadcast_text = message.text.replace('/broadcast', '').strip()
    if not broadcast_text:
        bot.reply_to(message, "Используйте: /broadcast [Текст сообщения]")
        return
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    sent = 0
    for user in users:
        try:
            bot.send_message(user[0], f"ОБЪЯВЛЕНИЕ\n\n{broadcast_text}\n\n/menu - Главное меню",
                             parse_mode="Markdown")
            sent += 1
            time.sleep(0.05)
        except:
            pass
    bot.reply_to(message, f"Сообщение отправлено {sent} пользователям!")

@bot.message_handler(func=lambda message: message.text == "Для туроператоров")
@bot.message_handler(commands=['operator'])
def show_operator(message):
    text = f"ДЛЯ ТУРОПЕРАТОРА:\n\n1) Размещение бесплатное\n2) Статистика просмотров\n3) Без комиссии\n\nЧтобы подать заявку, заполните форму:\n{GOOGLE_FORM_URL}\n\nПосле заполнения мы свяжемся с вами.\n\n/menu - Главное меню"
    keyboard = telebot.types.InlineKeyboardMarkup()
    keyboard.add(telebot.types.InlineKeyboardButton("Заполнить форму", url=GOOGLE_FORM_URL))
    bot.send_message(message.chat.id, text, reply_markup=keyboard, disable_web_page_preview=True)

@bot.message_handler(func=lambda message: True)
def unknown(message):
    if message.text and message.text.startswith('/'):
        bot.reply_to(message,
                     f"Неизвестная команда {message.text}\n\nДоступные команды:\n/start, /menu, /catalog, /search, /idea, /news, /operator, /support, /myid, /admin\n\n/menu - Главное меню")
    elif message.text and message.text not in ["Каталог", "Поиск и фильтр", "Предложить идею", "Новости и акции",
                                               "Для туроператоров", "Тех.поддержка", "Главное меню"]:
        bot.send_message(message.chat.id,
                         "Пожалуйста, используйте кнопки меню или доступные команды.\n\n/menu - Главное меню",
                         reply_markup=main_keyboard())

clean_old_dates()
notify_admin_group("Бот успешно запущен!\n\nДля просмотра всех команд используйте /admin")
print("ЭКСКУРСИОННЫЙ БОТ ЗАПУЩЕН!")
bot.infinity_polling()