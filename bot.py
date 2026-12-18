import os
import json
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
DATA_FILE = "vocab.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"words": []}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📚 Привет! Я — Джасур, твой словарик.

"
        "Команды:
"
        "/add слово - перевод - добавить слово
"
        "/list - показать все слова
"
        "/quiz - викторина
"
        "/delete слово - удалить
"
        "/count - сколько слов
"
        "/help - помощь"
    )

async def add_word(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text("Используй: /add слово - перевод")
        return
    word = context.args[0].lower()
    translation = " ".join(context.args[1:])
    data = load_data()
    for w in data["words"]:
        if w["word"] == word:
            await update.message.reply_text(f"⚠️ Слово '{word}' уже есть в словаре.")
            return
    data["words"].append({"word": word, "translation": translation})
    save_data(data)
    await update.message.reply_text(f"✅ Добавлено: {word} - {translation}")

async def list_words(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data["words"]:
        await update.message.reply_text("📖 Словарь пуст.")
        return
    text = "\n".join(f"{i+1}. {w['word']} - {w['translation']}" for i, w in enumerate(data["words"]))
    if len(text) > 4000:
        text = text[:4000] + "\n..."
    await update.message.reply_text(f"📖 Твой словарик:\n{text}")

async def delete_word(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Используй: /delete слово")
        return
    word = context.args[0].lower()
    data = load_data()
    new_words = [w for w in data["words"] if w["word"] != word]
    if len(new_words) == len(data["words"]):
        await update.message.reply_text(f"❌ Слово '{word}' не найдено.")
        return
    data["words"] = new_words
    save_data(data)
    await update.message.reply_text(f"🗑 Удалено: {word}")

async def count_words(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    await update.message.reply_text(f"📊 В словаре {len(data['words'])} слов.")

async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if len(data["words"]) < 2:
        await update.message.reply_text("⚠️ Добавь хотя бы 2 слова для викторины.")
        return
    correct = random.choice(data["words"])
    options = [correct]
    while len(options) < 4:
        candidate = random.choice(data["words"])
        if candidate not in options:
            options.append(candidate)
    random.shuffle(options)
    keyboard = [[InlineKeyboardButton(w["translation"], callback_data=f"quiz:{w['word']}")] for w in options]
    await update.message.reply_text(
        f"🎲 Как переводится \'{correct['word']}'?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def quiz_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, chosen = query.data.split(":", 1)
    data = load_data()
    # find the word that was asked
    msg_text = query.message.text
    import re
    m = re.search(r"\'(.+?)\'", msg_text)
    asked_word = m.group(1) if m else None
    if asked_word and chosen == asked_word:
        await query.edit_message_text(f"✅ Верно! {chosen}")
    else:
        real = next((w["translation"] for w in data["words"] if w["word"] == asked_word), "?")
        await query.edit_message_text(f"❌ Не тот. Правильно: {asked_word} - {real}")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("add", add_word))
    app.add_handler(CommandHandler("list", list_words))
    app.add_handler(CommandHandler("delete", delete_word))
    app.add_handler(CommandHandler("count", count_words))
    app.add_handler(CommandHandler("quiz", quiz))
    app.add_handler(CallbackQueryHandler(quiz_answer, pattern="^quiz:"))
    app.run_polling()

if __name__ == "__main__":
    main()
