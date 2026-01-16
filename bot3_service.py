import logging
import httpx
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel
from pyrogram import Client
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# --- КОНФИГУРАЦИЯ БОТА ---
# Ваши данные из предыдущих файлов
API_ID = 23431353
API_HASH = "c9d2636b34fefbb259c35d83bd837113"
BOT_TOKEN = "8302164767:AAH2kEt11V8uSkYMNYyX2eO26w2VBi0_G6s"
API_KEY = "SECRET_PASSWORD_2025"

# Ссылка на ваше веб-приложение
MINI_APP_URL = "https://45.87.219.8.sslip.io"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Bot3")

client = Client("bot3_session", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)
app = FastAPI(title="Bot 3 Webhook", root_path="/bot3")


# Модель входящего вебхука от Планфикса
class PlanfixWebhookData(BaseModel):
    event: str
    order_id: int
    order_title: str
    # Планфикс может прислать сюда число, ссылку или username
    contractor_tg_id: str | int | float
    chat_link: str | None = None


# Функция очистки ссылок (превращает https://t.me/@user в user)
def parse_telegram_identifier(raw_value) -> str | int:
    if isinstance(raw_value, (int, float)):
        return int(raw_value)

    text = str(raw_value).strip()

    # Если строка состоит только из цифр
    if text.isdigit():
        return int(text)

    # Убираем префиксы ссылок
    for prefix in ["https://t.me/", "http://t.me/", "t.me/"]:
        if text.startswith(prefix):
            text = text[len(prefix):]

    # Собачку @ Pyrogram понимает, но можно оставить как есть
    return text


@app.on_event("startup")
async def startup():
    await client.start()


@app.on_event("shutdown")
async def shutdown():
    await client.stop()


@app.post("/planfix_webhook")
async def planfix_trigger(data: PlanfixWebhookData):
    """Принимает уведомления от Сценария Планфикса"""
    logger.info(f"Webhook received from PF: {data}")

    if not data.contractor_tg_id:
        return {"status": "error", "msg": "No TG info provided"}

    # Превращаем грязную ссылку в чистый ID или Username
    target_chat = parse_telegram_identifier(data.contractor_tg_id)

    try:
        if data.event == "new_order":
            msg = f"🆕 <b>Назначен новый заказ!</b>\n\n" \
                  f"📌 <b>{data.order_title}</b>\n" \
                  f"🆔 Заказ #{data.order_id}"

            buttons = []
            # Кнопка ссылки на чат
            if data.chat_link and "t.me" in data.chat_link:
                buttons.append([InlineKeyboardButton("💬 Перейти в чат заказа", url=data.chat_link)])

            # Кнопка приложения
            buttons.append([InlineKeyboardButton("📱 Открыть Личный Кабинет", web_app=WebAppInfo(url=MINI_APP_URL))])

            await client.send_message(
                chat_id=target_chat,
                text=msg,
                reply_markup=InlineKeyboardMarkup(buttons)
            )
            logger.info(f"Message sent to {target_chat}")
            return {"status": "ok", "sent_to": target_chat}

    except Exception as e:
        logger.error(f"Ошибка отправки сообщения: {e}")
        return {
            "status": "error",
            "detail": f"Не удалось отправить сообщение. Ошибка: {str(e)}"
        }


if __name__ == "__main__":
    import uvicorn

    # Запуск на порту 8001
    uvicorn.run(app, host="127.0.0.1", port=8001)