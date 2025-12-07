from pyrogram import Client
from pyrogram.types import ChatPrivileges

# ВАШИ ДАННЫЕ (Убедитесь, что они верные)
API_ID = 23431353
API_HASH = "c9d2636b34fefbb259c35d83bd837113"

# Создаем клиента, но НЕ запускаем его здесь (это сделает main.py)
bot1 = Client("bot1_session", api_id=API_ID, api_hash=API_HASH)


async def create_project_group(title: str, description: str, curator_username: str):
    """Функция создания группы, которую будет вызывать API"""
    try:
        print(f"🤖 Бот 1: Создаю группу '{title}'...")

        # 1. Создаем группу
        chat = await bot1.create_supergroup(title, description)
        chat_id = chat.id

        # 2. Добавляем куратора и делаем админом
        # (Пропускаем, если куратора нет или ошибка, чтобы не ломать весь процесс)
        if curator_username:
            try:
                await bot1.add_chat_members(chat_id, curator_username)
                await bot1.promote_chat_member(
                    chat_id,
                    curator_username,
                    privileges=ChatPrivileges(
                        can_manage_chat=True,
                        can_delete_messages=True,
                        can_invite_users=True,
                        can_pin_messages=True
                    )
                )
            except Exception as e:
                print(f"⚠️ Бот 1: Не удалось добавить куратора: {e}")

        # 3. Генерируем ссылку
        link = await bot1.export_chat_invite_link(chat_id)
        print(f"✅ Бот 1: Группа готова. Ссылка: {link}")

        return link

    except Exception as e:
        print(f"❌ Бот 1: Критическая ошибка при создании группы: {e}")
        return None