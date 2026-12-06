import os
import asyncio
import logging
import threading
from flask import Flask
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

@app.route('/')
def health():
    return "Bot is running"

def run_flask():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ---- Твои вопросы ----
QUESTIONS = [
    ("Какой тип данных у значения 3.14?", "float"),
    ("Каким ключевым словом объявляется функция?", "def"),
    ("Какая функция выводит текст на экран?", "print"),
    ("Какая команда SQL выбирает данные?", "select"),
    ("Что такое база данных?", "хранилище"),
    ("Что такое API?", "интерфейс"),
    ("Что такое алгоритм?", "последовательность"),
    ("Что такое рефакторинг?", "улучшение"),
    ("Что такое SSD?", "накопитель"),
    ("Что такое ООП?", "объектно ориентированное программирование"),
]

users = {}

# Функция для создания кнопки "Начать заново"
def get_restart_keyboard():
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Начать заново", callback_data="restart_quiz")
    return builder.as_markup()

async def send_question(message: Message, user_id: int):
    users[user_id]["question"] += 1
    index = users[user_id]["question"]

    # Проверка на завершение викторины
    if index >= len(QUESTIONS):
        users[user_id]["question"] = -1 
        users[user_id]["is_waiting"] = False
        
        await message.answer(
            f"🎉 Поздравляю! Ты прошел всю викторину!\n"
            f"Твой итоговый результат: {users[user_id]['score']} из {len(QUESTIONS)} баллов.\n\n"
            f"Хочешь попробовать еще раз?",
            reply_markup=get_restart_keyboard()
        )
        return

    users[user_id]["is_waiting"] = True
    question_text, _ = QUESTIONS[index]
    await message.answer(f"Вопрос {index + 1}/{len(QUESTIONS)}:\n\n{question_text}")

@dp.message(Command("start"))
async def cmd_start(message: Message):
    users[message.from_user.id] = {"question": -1, "score": 0, "is_waiting": False}
    await message.answer("Привет! Я бот-викторина.\n/quiz — начать\n/score — мои баллы")

@dp.message(Command("quiz"))
async def cmd_quiz(message: Message):
    user_id = message.from_user.id
    if user_id not in users:
        users[user_id] = {"question": -1, "score": 0, "is_waiting": False}
    if users[user_id]["is_waiting"]:
        await message.answer("Сначала ответь на текущий вопрос!")
        return
    
    # Если нажимают /quiz после завершения, обнуляем баллы для новой игры
    if users[user_id]["question"] == -1:
         users[user_id]["score"] = 0

    await send_question(message, user_id)

@dp.message(Command("score"))
async def cmd_score(message: Message):
    score = users.get(message.from_user.id, {}).get("score", 0)
    await message.answer(f"Твои баллы: {score}")

@dp.message(F.text)
async def on_answer(message: Message):
    user_id = message.from_user.id
    data = users.get(user_id)
    if not data or not data["is_waiting"]:
        await message.answer("Напиши /quiz, чтобы начать!")
        return
    index = data["question"]
    _, correct = QUESTIONS[index]
    if message.text.strip().lower() == correct.lower():
        data["score"] += 1
        await message.answer(f"✅ Верно! Баллы: {data['score']}")
    else:
        await message.answer(f"❌ Неверно. Правильный ответ: {correct}")
    await send_question(message, user_id)

# Обработка нажатия на кнопку "Начать заново"
@dp.callback_query(F.data == "restart_quiz")
async def on_restart(callback):
    user_id = callback.from_user.id
    
    # Обнуляем прогресс и баллы
    users[user_id] = {"question": -1, "score": 0, "is_waiting": False}
    
    # Убираем кнопку из старого сообщения
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Начинаем заново!")
    
    # Запускаем первый вопрос
    await send_question(callback.message, user_id)

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    asyncio.run(main())
