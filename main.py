import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from schemas import OrderCreate, WorkLogCreate
from database import DB

# Импортируем ОБА бота
from bot1_service import bot1, create_project_group
from bot3_service import bot3, dp3, send_order_notification

from fastapi.staticfiles import StaticFiles
from starlette.responses import RedirectResponse

# --- Управление жизнью приложения ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 API запускается...")

    # 1. Запускаем Userbot (Бот 1)
    await bot1.start()

    # 2. Очищаем вебхук для Бота 3 (РЕШЕНИЕ ВАШЕЙ ОШИБКИ)
    # Это скажет Телеграму: "Забудь старый адрес, я буду сам спрашивать обновления"
    await bot3.delete_webhook(drop_pending_updates=True)

    # 3. Запускаем polling для Бота 3 в фоновом режиме
    polling_task = asyncio.create_task(dp3.start_polling(bot3))

    yield

    print("🛑 API останавливается...")
    await bot1.stop()
    polling_task.cancel()
    await bot3.session.close()


app = FastAPI(title="Manager Module API", lifespan=lifespan)
@app.get("/")
async def root():
    return RedirectResponse(url="/ui/")

app.mount("/ui", StaticFiles(directory="static", html=True), name="static")
db = DB()


# --- Методы для CRM ---

@app.post("/api/crm/order/create")
async def create_order(order: OrderCreate):
    try:
        # 1. Сохраняем заказ в БД
        order_data = order.dict()
        order_data['chat_link'] = None
        new_order_id = db.create_full_order(order_data)
        print(f"💾 Заказ {new_order_id} сохранен.")

        # 2. Бот 1 создает группу
        curator = order_data['contractors'][0]['username'] if order_data['contractors'] else None

        chat_link = await create_project_group(
            title=f"Заказ {order.crm_id}",
            description=order.description,
            curator_username=curator
        )

        # 3. Обновляем ссылку в БД
        if chat_link:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE orders SET chat_link = ? WHERE id = ?", (chat_link, new_order_id))
            conn.commit()
            conn.close()

        # 4. Бот 3 рассылает уведомления
        notify_status = {}
        for cont in order.contractors:
            is_sent = await send_order_notification(
                tg_id=cont.tg_id,
                order_title=order.description,
                chat_link=chat_link if chat_link else "Ссылка формируется..."
            )
            notify_status[cont.tg_id] = "Sent" if is_sent else "Failed (Bot blocked?)"

        return {
            "status": "ok",
            "order_id": new_order_id,
            "chat_link": chat_link,
            "notifications": notify_status
        }

    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# --- Методы для Mini App ---
@app.get("/api/webapp/orders/{tg_id}")
async def get_my_orders(tg_id: int):
    return {"orders": db.get_contractor_orders(tg_id)}


@app.post("/api/webapp/log")
async def add_log(log: WorkLogCreate):
    success = db.add_work_log(log.dict())
    if not success:
        raise HTTPException(status_code=404, detail="Ошибка логгирования")
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)