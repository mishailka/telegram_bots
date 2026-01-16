import logging
from typing import List
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel
from pyrogram import Client
from pyrogram.types import ChatPrivileges

# --- КОНФИГУРАЦИЯ ---
# Вставьте свои данные с my.telegram.org
API_ID = 23431353  # ЗАМЕНИТЬ НА ВАШ
API_HASH = "c9d2636b34fefbb259c35d83bd837113"  # ЗАМЕНИТЬ НА ВАШ
SESSION_NAME = "bot1_session"  # Имя файла сессии
API_KEY = "SECRET_PASSWORD_2025"  # <--- ВАШ СЕКРЕТНЫЙ КЛЮЧ

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Bot1")

client = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH)
app = FastAPI(title="Bot 1 (Userbot)", root_path="/bot1")


# --- БЕЗОПАСНОСТЬ ---
async def verify_key(x_api_key: str = Header(None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")


# --- МОДЕЛИ ---
class CreateChatRequest(BaseModel):
    order_name: str
    description: str
    curator_id: int | str
    curator_label: str
    contractors_ids: List[int | str]
    bot2_username: str
    bot3_username: str


class NotifyRequest(BaseModel):
    contractor_id: int | str
    message_text: str


class KickRequest(BaseModel):
    chat_id: int | str
    user_id: int | str


# --- СОБЫТИЯ ---
@app.on_event("startup")
async def startup_event():
    await client.start()
    me = await client.get_me()
    logger.info(f"Bot 1 started as: {me.first_name}")


@app.on_event("shutdown")
async def shutdown_event():
    await client.stop()


# --- API МЕТОДЫ (ЗАЩИЩЕНЫ) ---

@app.post("/create_project_chat", dependencies=[Depends(verify_key)])
async def create_chat(request: CreateChatRequest):
    try:
        chat = await client.create_supergroup(title=request.order_name, description=request.description)
        chat_id = chat.id

        # Добавляем ботов
        for bot in [request.bot2_username, request.bot3_username]:
            try:
                await client.add_chat_members(chat_id, bot)
                await client.promote_chat_member(
                    chat_id, bot,
                    privileges=ChatPrivileges(can_manage_chat=True, can_delete_messages=True, can_invite_users=True,
                                              is_anonymous=True)
                )
            except Exception as e:
                logger.error(f"Err add bot {bot}: {e}")

        # Добавляем куратора
        try:
            await client.add_chat_members(chat_id, request.curator_id)
            await client.promote_chat_member(
                chat_id, request.curator_id,
                privileges=ChatPrivileges(can_manage_chat=True, can_invite_users=True, can_pin_messages=True)
            )
            await client.set_administrator_title(chat_id, request.curator_id, request.curator_label)
        except Exception as e:
            logger.error(f"Err add curator: {e}")

        # Добавляем подрядчиков
        if request.contractors_ids:
            try:
                await client.add_chat_members(chat_id, request.contractors_ids)
            except Exception as e:
                logger.error(f"Err add contractors: {e}")

        invite_link = await client.export_chat_invite_link(chat_id)
        return {"status": "success", "group_id": chat_id, "invite_link": invite_link}
    except Exception as e:
        logger.error(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/notify_backup", dependencies=[Depends(verify_key)])
async def notify_backup(request: NotifyRequest):
    try:
        await client.send_message(chat_id=request.contractor_id, text=request.message_text)
        return {"status": "sent"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/remove_contractor", dependencies=[Depends(verify_key)])
async def remove_contractor(request: KickRequest):
    try:
        target_id = int(request.chat_id)
        # Фикс для поиска чата
        try:
            chat = await client.get_chat(target_id)
        except:
            if not str(target_id).startswith("-100"):
                target_id = int(f"-100{target_id}")
                chat = await client.get_chat(target_id)
            else:
                raise

        await client.ban_chat_member(chat.id, request.user_id)
        await client.unban_chat_member(chat.id, request.user_id)
        return {"status": "removed"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)