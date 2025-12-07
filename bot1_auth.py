from pyrogram import Client

# ВСТАВЬТЕ СЮДА ВАШИ ДАННЫЕ С MY.TELEGRAM.ORG
API_ID = 23431353  # Ваш api_id (числом)
API_HASH = "c9d2636b34fefbb259c35d83bd837113"
PHONE_NUMBER = "+79962169845"  # Номер телефона аккаунта Бота 1

# Имя сессии - создаст файл bot1_session.session
app = Client("bot1_session", api_id=API_ID, api_hash=API_HASH, phone_number=PHONE_NUMBER)


def main():
    print("Запуск авторизации...")
    # При запуске библиотека попросит ввести код из Telegram (придет в приложение)
    # Если стоит облачный пароль (2FA), его тоже спросят.
    app.start()

    me = app.get_me()
    print(f"✅ Успешная авторизация! Вы вошли как: {me.first_name} (@{me.username})")
    print("Файл сессии создан. Теперь можно писать основную логику.")

    app.stop()


if __name__ == "__main__":
    main()