import os
import random
import aiohttp
from openai import OpenAI
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    MessageHandler,
    CommandHandler,
    filters,
    ContextTypes,
)
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)


# ========== ИИ ==========
async def ask_ai(prompt: str) -> str:
    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": "Ты весёлый и полезный ассистент. Отвечай на русском коротко и с лёгким юмором."
                },
                {"role": "user", "content": prompt}
            ],
            max_tokens=900
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Ошибка ИИ: {e}"


def get_message(update: Update):
    """Обычное сообщение или business_message"""
    return update.business_message or update.message


def get_prompt(update: Update, prefix: str) -> str:
    msg = get_message(update)
    if not msg or not msg.text:
        return ""

    text = msg.text.strip()
    after = text[len(prefix):].strip()

    # Если ответили на сообщение — берём его текст
    if msg.reply_to_message and msg.reply_to_message.text:
        replied = msg.reply_to_message.text.strip()
        if after:
            return f"{after}\n\nТекст сообщения:\n{replied}"
        return replied

    return after


async def reply(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str, **kwargs):
    """
    Универсальный ответ.
    Если есть business_connection_id — отвечает от твоего имени.
    """
    msg = get_message(update)
    if not msg:
        return

    business_id = getattr(msg, "business_connection_id", None)

    await context.bot.send_message(
        chat_id=msg.chat_id,
        text=text,
        business_connection_id=business_id,
        reply_to_message_id=msg.message_id,
        **kwargs
    )


async def reply_photo(update: Update, context: ContextTypes.DEFAULT_TYPE, photo: str, caption: str = None):
    msg = get_message(update)
    if not msg:
        return

    business_id = getattr(msg, "business_connection_id", None)

    await context.bot.send_photo(
        chat_id=msg.chat_id,
        photo=photo,
        caption=caption,
        business_connection_id=business_id,
        reply_to_message_id=msg.message_id
    )


# ========== /start ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Привет! 👋\n\n"
        "Я умный бот с кучей команд.\n\n"
        "📌 <b>Основные команды:</b>\n"
        "<code>.расскажи</code> — рассказать / объяснить\n"
        "<code>.код</code> — написать код (можно подробно описать задачу)\n"
        "<code>.cat</code> — случайный кот\n"
        "<code>.ghoul</code> — 1000-7\n"
        "<code>.info</code> — информация о тебе\n"
        "<code>.spam текст</code> — спам\n"
        "<code>.a_troll</code> — авто-троллинг\n\n"
        "Можно просто писать команду или <b>отвечать</b> на сообщение командой.\n\n"
        "🔧 Разработчик: @iyiny"
    )

    keyboard = [[InlineKeyboardButton("Создатель @iyiny", url="https://t.me/iyiny")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(text, parse_mode="HTML", reply_markup=reply_markup)


# ========== Основной обработчик ==========
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = get_message(update)
    if not msg or not msg.text:
        return

    text = msg.text.strip()
    lower = text.lower()
    user = msg.from_user

    # .расскажи
    if lower.startswith(".расскажи"):
        prompt = get_prompt(update, ".расскажи") or "Расскажи что-нибудь интересное и короткое"
        answer = await ask_ai(prompt)
        await reply(update, context, answer)

    # .код
    elif lower.startswith(".код"):
        prompt = get_prompt(update, ".код") or "Напиши простой пример"
        answer = await ask_ai(
            f"Напиши рабочий код по задаче: {prompt}. "
            f"Только код + очень короткое объяснение."
        )
        await reply(update, context, answer)

    # .cat
    elif lower == ".cat":
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get("https://api.thecatapi.com/v1/images/search") as resp:
                    data = await resp.json()
                    url = data[0]["url"]
                    await reply_photo(update, context, url, caption="🐱 Вот тебе кот")
        except Exception:
            await reply(update, context, "Не удалось получить кота 😿")

    # .ghoul
    elif lower == ".ghoul":
        await reply(update, context, "1000\n993\n986\n...\nЯ гуль...")

    # .info
    elif lower == ".info":
        await reply(
            update,
            context,
            f"👤 <b>Информация</b>\n\n"
            f"Имя: {user.first_name}\n"
            f"Username: @{user.username or 'нет'}\n"
            f"ID: <code>{user.id}</code>\n"
            f"Язык: {user.language_code or 'неизвестно'}",
            parse_mode="HTML"
        )

    # .spam
    elif lower.startswith(".spam "):
        spam_text = text[6:].strip()
        if not spam_text:
            await reply(update, context, "Напиши: .spam текст")
            return
        for _ in range(5):
            await reply(update, context, spam_text)

    # .a_troll
    elif lower == ".a_troll":
        trolls = [
            "Ты серьёзно это написал?",
            "Ого, какой умный...",
            "Дальше будет ещё смешнее",
            "Я бы на твоём месте помолчал",
            "Классика жанра"
        ]
        await reply(update, context, random.choice(trolls))

    # Всё остальное — игнорируем
    else:
        return


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    # Обычные сообщения
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Сообщения через Telegram Business
    app.add_handler(MessageHandler(filters.UpdateType.BUSINESS_MESSAGE, handle_message))

    print("Бот запущен (поддержка Business)...")
    app.run_polling(allowed_updates=["message", "business_message", "business_connection"])


if __name__ == "__main__":
    main()