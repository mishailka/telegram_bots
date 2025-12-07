from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import WebAppInfo

# ВСТАВЬТЕ СЮДА ТОКЕН ОТ BOTFATHER
BOT_TOKEN = "8575105511:AAEtmJNFbBRunYel-OV7nCQRqCdFg92mny8"

# Создаем объекты бота и диспетчера
bot3 = Bot(token=BOT_TOKEN)
dp3 = Dispatcher()


# --- Обработчики команд ---

@dp3.message(Command("start"))
async def cmd_start(message: types.Message):
    """
    По команде /start мы показываем кнопку для открытия Mini App.
    Пока ссылки нет, поставим заглушку (google.com).
    """
    kb = [
        [types.KeyboardButton(text="📱 Открыть Личный Кабинет", web_app=WebAppInfo(url="https://5059512ae6185c.lhr.life"))]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

    await message.answer(
        "Привет! Я бот-уведомитель. Здесь вы будете получать заказы.",
        reply_markup=keyboard
    )


# --- Функции для вызова из API ---

async def send_order_notification(tg_id: int, order_title: str, chat_link: str):
    """
    Отправляет уведомление о новом заказе.
    ТЗ: Если бот заблокирован, нужно вернуть ошибку, чтобы сработал фолбэк (Бот 1).
    """
    try:
        text = (
            f"🔔 <b>У вас новый заказ:</b> {order_title}\n"
            f"Подробности в чате: {chat_link}"
        )
        await bot3.send_message(chat_id=tg_id, text=text, parse_mode="HTML")
        return True
    except Exception as e:
        print(f"⚠️ Бот 3: Не удалось отправить сообщение юзеру {tg_id}. Причина: {e}")
        return False