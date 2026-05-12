from telethon import TelegramClient, events
from google import genai
import asyncio
import random
import json
import os
import time

# Telegram API
api_id = 33485539
api_hash = "be02354147ae7d6946906d14ffa44b6f"

# Gemini API
client_ai = genai.Client(
    api_key="AIzaSyCMtaz9Sfiz57j7y5v1BCSY2gKC7nDVdz0"
)

telegram = TelegramClient("session", api_id, api_hash)

BOT_STATE_FILE = "bot_state.json"
MEMORY_FILE = "memory.json"

URGENT_WORDS = [
    "срочно", "важно", "tez", "shoshilinch", "pepsico",
    "координатор", "kpi", "заявка", "app", "рэк", "rek"
]

IGNORE_NAMES = [
    "My Love 🩷🩷🩷", "Адам", "Оила", "Мухаммад Гл. Координатор"
]

last_my_message_time = {}
pending_tasks = {}


def load_json(file, default):
    if os.path.exists(file):
        with open(file, "r", encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(file, data):
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def bot_enabled():
    data = load_json(BOT_STATE_FILE, {"enabled": True})
    return data.get("enabled", True)


def set_bot_enabled(value):
    save_json(BOT_STATE_FILE, {"enabled": value})


def add_memory(chat_id, role, text):
    memory = load_json(MEMORY_FILE, {})
    chat_id = str(chat_id)

    if chat_id not in memory:
        memory[chat_id] = []

    memory[chat_id].append({"role": role, "text": text})
    memory[chat_id] = memory[chat_id][-10:]

    save_json(MEMORY_FILE, memory)


def get_memory(chat_id):
    memory = load_json(MEMORY_FILE, {})
    chat_id = str(chat_id)
    return memory.get(chat_id, [])


@telegram.on(events.NewMessage(outgoing=True))
async def my_commands(event):
    text = event.raw_text.lower().strip()
    chat_id = event.chat_id

    last_my_message_time[chat_id] = time.time()

    if text == "bot off":
        set_bot_enabled(False)
        await event.reply("Bot ochirildi ✅")
        return

    if text == "bot on":
        set_bot_enabled(True)
        await event.reply("Bot yoqildi ✅")
        return

    if text == "bot status":
        status = "yoqilgan ✅" if bot_enabled() else "o‘chirilgan ❌"
        await event.reply(f"Bot hozir: {status}")
        return


@telegram.on(events.NewMessage(incoming=True))
async def handler(event):

    if not bot_enabled():
        return

    if not event.is_private:
        return

    sender = await event.get_sender()

    if getattr(sender, "bot", False):
        return

    sender_name = getattr(sender, "first_name", "") or ""
    user_message = event.raw_text
    chat_id = event.chat_id

    for name in IGNORE_NAMES:
        if name.lower() in sender_name.lower():
            return

    lower_text = user_message.lower()

    for word in URGENT_WORDS:
        if word.lower() in lower_text:
            await telegram.send_message(
                "me",
                f"⚠️ Muhim xabar keldi:\n\nKimdan: {sender_name}\nXabar: {user_message}"
            )
            return

    if chat_id in pending_tasks:
        pending_tasks[chat_id].cancel()

    async def delayed_reply():

        wait_time = random.randint(8, 18)
        await asyncio.sleep(wait_time)

        if chat_id in last_my_message_time:
            if time.time() - last_my_message_time[chat_id] < wait_time + 5:
                return

        add_memory(chat_id, "user", user_message)

        history = get_memory(chat_id)

        history_text = ""
        for item in history:
            history_text += f"{item['role']}: {item['text']}\n"

        prompt = f"""
Sen Muhammad ismli oddiy odamdek Telegramda javob berasan.

Muhammadning uslubi:
- qisqa yozadi
- oddiy gapiradi
- ortiqcha rasmiy emas
- hazilni tushunadi
- ba'zida ruscha so'z aralashtiradi
- juda ko'p emoji ishlatmaydi

Qoidalar:
- 1-2 gapdan oshirma
- call-centerga o'xshama
- AI ekaningni aytma
- falsafa yozma
- ro'yxat yozma
- mavzuni cho'zma
- odam qanday yozsa, shunga mos javob ber
- agar odam ruscha yozsa, ruscha javob ber
- agar odam o'zbekcha yozsa, o'zbekcha javob ber
- agar kulgi yoki emoji yuborsa, oddiy hazil bilan javob ber

Hech qachon bunday yozma:
"qanday yordam bera olaman"
"taklif qilaman"
"murojaat qiling"
"men yordamchiman"

Oldingi suhbat:
{history_text}

Yangi xabar:
{user_message}
"""

        response = None

        for _ in range(3):
            try:
                response = client_ai.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                break

            except Exception as e:
                print("Qayta urinish...", e)
                await asyncio.sleep(3)

        if response:
            reply = response.text.strip()
        else:
            fallback_answers = [
                "Hozir sal bandman 😄",
                "Keyinroq yozaman 🙂",
                "Bir ozdan keyin javob beraman"
            ]
            reply = random.choice(fallback_answers)

        add_memory(chat_id, "Muhammad", reply)

        await event.reply(reply)

    pending_tasks[chat_id] = asyncio.create_task(delayed_reply())


telegram.start()
print("Gemini bot ishlayapti...")
print("Komandalar: bot on | bot off | bot status")
telegram.run_until_disconnected()