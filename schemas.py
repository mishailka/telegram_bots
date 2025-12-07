from pydantic import BaseModel
from typing import List, Optional

# --- Модели для создания заказа (от CRM) ---
class InventoryItem(BaseModel):
    name: str
    quantity: float
    comment: Optional[str] = None

class ContractorShort(BaseModel):
    tg_id: int
    username: Optional[str] = None
    # 'hours' или 'money', по умолчанию hours
    display_mode: Optional[str] = 'hours'

class OrderCreate(BaseModel):
    crm_id: str
    description: str
    chat_link: Optional[str] = None
    files_url: Optional[List[str]] = [] # Список ссылок на файлы
    contractors: List[ContractorShort]  # Список подрядчиков
    inventory: List[InventoryItem]      # Список имущества

# --- Модели для работы Подрядчика (от Mini App) ---
class WorkLogCreate(BaseModel):
    order_id: int           # Внутренний ID заказа
    contractor_tg_id: int   # Кто вносит
    hours: Optional[float] = 0
    amount: Optional[float] = 0
    comment: Optional[str] = ""

class ContractorUpdate(BaseModel):
    tg_id: int
    contact_info: Optional[str] = None
    payment_details: Optional[str] = None