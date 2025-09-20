import logging
import re
from datetime import datetime, timedelta
import asyncio
from collections import defaultdict
from fuzzywuzzy import process
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pytz

# Логирование
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

# Конфиг
USER_ID = 542345855
TIMEZONE = pytz.timezone("Europe/Minsk")

# Разрешенные чаты и треды
ALLOWED_TOPICS = {
    -1002079167705: [48],
    -1002936236597: [3],
    -1002423500927: [2],
    -1002535060344: [5],
    -1002477650634: [3],
    -1002660511483: [3],
    -1002864795738: [3],
    -1002360529455: [3],
    -1002538985387: [3],
}

# Триггеры
TRIGGERS = {
    "group1": {
        "+": 3.00, "+ мк": 3.00, "+ мк синяя": 5.00, "+ мк красная": 7.00,
        "+ мк оранжевая": 8.00, "+ мк салатовая": 10.00, "+ мк коричневая": 11.00,
        "+ мк светло-серая": 13.00, "+ мк розовая": 14.00, "+ мк темно-серая": 16.00,
        "+ мк голубая": 17.00, "габ": 3.00, "дв": 3.00,
    },
    "group2": {
        "+": 2.55, "+ мк": 2.38, "+ мк синяя": 4.03, "+ мк красная": 5.69,
        "+ мк оранжевая": 6.34, "+ мк салатовая": 8.00, "+ мк коричневая": 8.66,
        "+ мк светло-серая": 10.31, "+ мк розовая": 10.97, "+ мк темно-серая": 12.62,
        "+ мк голубая": 13.28, "габ": 2.66, "дв": 2.55,
    },
    "group3": {
        "+": 2.00, "+ мк": 2.00, "+ мк синяя": 4.00, "+ мк красная": 6.00,
        "+ мк оранжевая": 7.00, "+ мк салатовая": 9.00, "+ мк коричневая": 10.00,
        "+ мк светло-серая": 12.00, "+ мк розовая": 13.00, "+ мк темно-серая": 15.00,
        "+ мк голубая": 16.00, "габ": 3.00, "дв": 2.00,
    },
}

# Соответствие чатов к группам триггеров
CHAT_GROUPS = {
    -1002079167705: "group1", -1002660511483: "group1",
    -1002360529455: "group1", -1002538985387: "group1",
    -1002423500927: "group2", -1002535060344: "group2",
    -1002477650634: "group2", -1002864795738: "group2",
    -1002936236597: "group3",
}

# Данные по прибыли
profits = defaultdict(float)
expenses = {}

# Функция поиска ближайшего триггера
def get_trigger_value(chat_id, text):
    group = CHAT_GROUPS.get(chat_id)
    if not group:
        return 0.0

    triggers = TRIGGERS[group]
    text = text.lower()

    # Проверка "nгаб"
    match = re.search(r"(\d+)\s*габ", text)
    if match:
        n = int(match.group(1))
        base = triggers["габ"]
        return base * n

    # Проверка "дв"
    if "дв" in text:
        return triggers["дв"] * 2

    # Поиск ближайшего совпадения
    best_match, score = process.extractOne(text, triggers.keys())
    if score > 75:
        return triggers[best_match]

    return 0.0

# Обработка сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    chat_id = update.message.chat_id
    thread_id = update.message.message_thread_id
    text = update.message.text

    if chat_id in ALLOWED_TOPICS and thread_id in ALLOWED_TOPICS[chat_id]:
        value = get_trigger_value(chat_id, text)
        if value:
            profits[datetime.now(TIMEZONE).date()] += value
            logging.info(f"Добавлено {value} BYN от {chat_id}:{thread_id}")

# Расчет прибыли
async def calculate_profit(context: ContextTypes.DEFAULT_TYPE):
    today = datetime.now(TIMEZONE).date()
    total = profits.get(today, 0.0)

    await context.bot.send_message(
        chat_id=USER_ID,
        text="Были ли непредвиденные и иные расходы в течение дня? Напишите суммарное значение.",
    )

    expenses[today] = None

    # Ждем 45 минут
    await asyncio.sleep(45 * 60)

    expense = expenses.get(today) or 0.0
    result = total - expense

    await context.bot.send_message(
        chat_id=USER_ID,
        text=f"Прибыль за {today.strftime('%d.%m.%Y')} составляет {result:.2f} BYN",
    )

# Обработка ответа с расходами
async def handle_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.chat_id != USER_ID:
        return

    today = datetime.now(TIMEZONE).date()
    try:
        expense = float(update.message.text.replace(",", "."))
        expenses[today] = expense

        total = profits.get(today, 0.0)
        result = total - expense

        await update.message.reply_text(
            f"Прибыль за {today.strftime('%d.%m.%Y')} составляет {result:.2f} BYN"
        )
    except ValueError:
        await update.message.reply_text("Пожалуйста, введите число.")

# Главная функция
async def main():
    application = Application.builder().token("YOUR_TELEGRAM_BOT_TOKEN").build()

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(MessageHandler(filters.TEXT & filters.User(USER_ID), handle_expense))

    scheduler = AsyncIOScheduler(timezone=TIMEZONE)
    scheduler.add_job(calculate_profit, "cron", hour=23, minute=0, args=[application])
    scheduler.start()

    await application.run_polling()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
