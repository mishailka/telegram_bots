import logging
import httpx
from typing import Optional
from fastapi import FastAPI, HTTPException, Header, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# --- КОНФИГУРАЦИЯ ---
API_KEY = "SECRET_PASSWORD_2025"
# Ваши данные из переписки
PLANFIX_TOKEN = "f8fa68127279faf77ae78ec2209bbc99"
PLANFIX_HOST = "https://akm.planfix.ru"
# ID аналитики "Фактическое время" (которое вы нашли в ссылке)
ANALYTIC_ID_TIME = 3594

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MiniApp_PF")
app = FastAPI()
templates = Jinja2Templates(directory="templates")


# --- СЕРВИС РАБОТЫ С ПЛАНФИКСОМ ---
class PlanfixClient:
    def __init__(self):
        self.base_url = f"{PLANFIX_HOST}/rest"
        self.headers = {
            "Authorization": f"Bearer {PLANFIX_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

    async def search_contact_by_telegram(self, tg_identifier: str):
        """
        Ищет сотрудника в ПФ по строке (ID или username).
        Используем общий поиск (фильтр 103), чтобы найти совпадение в любом поле (Telegram, Телефон и т.д.).
        """
        # Очищаем идентификатор от @, если он есть, для улучшения поиска
        search_value = str(tg_identifier).replace("@", "").replace("https://t.me/", "")

        async with httpx.AsyncClient() as client:
            payload = {
                "offset": 0,
                "pageSize": 5,
                "filters": [
                    {
                        "type": 103,  # Поиск по строке (Email, телефон, мессенджеры)
                        "operator": "contain",
                        "value": search_value
                    }
                ],
                "fields": ["id", "name"]
            }
            try:
                resp = await client.post(f"{self.base_url}/contact/list", json=payload, headers=self.headers)
                data = resp.json()
                if data.get("contacts"):
                    contact = data["contacts"][0]
                    logger.info(f"Найден контакт: {contact['name']} (ID: {contact['id']}) для TG: {tg_identifier}")
                    return contact["id"]
            except Exception as e:
                logger.error(f"Ошибка поиска контакта в ПФ: {e}")
            return None

    async def get_active_orders(self, contact_id: int):
        """Получает активные задачи сотрудника (статус 'В работе')"""
        async with httpx.AsyncClient() as client:
            payload = {
                "offset": 0,
                "pageSize": 50,
                "filters": [
                    {
                        "type": 4002,  # Фильтр: Исполнитель/Участник = contact_id
                        "value": contact_id
                    },
                    {
                        "type": 102,  # Фильтр: Статус задачи
                        "operator": "equal",
                        "value": 2  # 2 = Стандартный статус "В работе". Если у вас свой набор статусов - проверьте ID.
                    }
                ],
                "fields": [
                    "id", "name", "description",
                    "customFieldData",  # Для поиска ссылки на чат
                    "processId"
                ]
            }

            try:
                resp = await client.post(f"{self.base_url}/task/list", json=payload, headers=self.headers)
                if resp.status_code != 200:
                    logger.error(f"PF Error tasks: {resp.text}")
                    return []
                return resp.json().get("tasks", [])
            except Exception as e:
                logger.error(f"Ошибка получения задач: {e}")
                return []

    async def add_time_analytic(self, task_id: int, hours: float, comment: str, date_str: str):
        """Отправляет отчет о времени в Планфикс"""
        async with httpx.AsyncClient() as client:
            payload = {
                "analyticId": ANALYTIC_ID_TIME,
                "date": date_str,
                "value": hours,
                "comment": comment
            }
            resp = await client.post(f"{self.base_url}/task/{task_id}/analytic", json=payload, headers=self.headers)

            if resp.status_code != 200:
                logger.error(f"PF Add Analytic Error: {resp.text}")
                raise HTTPException(status_code=400, detail="Ошибка записи в Планфикс")


pf_client = PlanfixClient()


# --- МОДЕЛИ ДАННЫХ ---
class StageCreate(BaseModel):
    order_id: int
    contractor_id: str | int
    hours: float
    comment: Optional[str] = ""
    date: str  # YYYY-MM-DD


async def verify_key(x_api_key: str = Header(None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")


# --- ЭНДПОИНТЫ API ---

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/data/{user_id}")
async def get_user_data(user_id: str):
    logger.info(f"Запрос данных для TG User: {user_id}")

    # 1. Ищем ID сотрудника в Планфиксе
    pf_id = await pf_client.search_contact_by_telegram(user_id)

    if not pf_id:
        return {
            "profile": {},
            "orders": [],
            "items": [],
            "error": "Сотрудник не найден в Планфиксе. Проверьте карточку контакта."
        }

    # 2. Получаем задачи
    tasks = await pf_client.get_active_orders(pf_id)

    formatted_orders = []
    for t in tasks:
        # Ищем ссылку на чат в кастомных полях
        chat_link = ""
        for field in t.get("customFieldData", []):
            val = str(field.get("value", ""))
            if "t.me" in val:
                chat_link = val

        formatted_orders.append({
            "id": t["id"],
            "title": t["name"],
            "description": t.get("description", "") or "Нет описания",
            "chat_link": chat_link,
            "stages": []
        })

    return {
        "profile": {"user_id": user_id, "pf_id": pf_id},
        "orders": formatted_orders,
        "items": []
    }


@app.post("/api/add_stage", dependencies=[Depends(verify_key)])
async def add_stage(stage: StageCreate):
    await pf_client.add_time_analytic(stage.order_id, stage.hours, stage.comment, stage.date)
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    # Запуск на порту 8002
    uvicorn.run(app, host="0.0.0.0", port=8002)