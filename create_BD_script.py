import sqlite3
import json

def create_db():
    # Создаем подключение к файлу (он создастся автоматически)
    conn = sqlite3.connect('project_manager.db')
    cursor = conn.cursor()

    # Включаем поддержку внешних ключей
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. Таблица ЗАКАЗЫ [cite: 77]
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        crm_id TEXT UNIQUE,       -- Айди заказа из CRM [cite: 78, 107]
        chat_link TEXT,           -- Ссылка на чат [cite: 79, 108]
        description TEXT,         -- ТЗ [cite: 80, 109]
        files_json TEXT,          -- Файлы (храним как JSON список) [cite: 81, 110]
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    # 2. Таблица ПОДРЯДЧИКИ [cite: 96]
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS contractors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER UNIQUE,     -- Telegram ID (уникальный идентификатор)
        username TEXT,            -- Юзернейм [cite: 97, 128]
        contact_info TEXT,        -- Как с ним связаться [cite: 100, 130]
        payment_details TEXT,     -- Как ему оплачивать [cite: 101, 131]
        current_advance REAL DEFAULT 0 -- Текущая сумма аванса [cite: 99, 129]
    )
    ''')

    # 3. Таблица НАЗНАЧЕНИЯ (Связь Заказ <-> Подрядчик + Условия) [cite: 82, 91]
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS order_assignments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        contractor_id INTEGER NOT NULL,
        display_mode TEXT DEFAULT 'hours', -- 'hours' или 'money' [cite: 84, 113]
        is_readonly BOOLEAN DEFAULT 0,     -- Только для просмотра: да/нет [cite: 85, 114]
        FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
        FOREIGN KEY (contractor_id) REFERENCES contractors (id) ON DELETE CASCADE,
        UNIQUE(order_id, contractor_id)    -- Защита от дублей
    )
    ''')

    # 4. Таблица ЭТАПЫ РАБОТ (Логи) [cite: 86]
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS work_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        assignment_id INTEGER NOT NULL, -- Ссылка на конкретную связь (кто и где работал)
        log_date TEXT,            -- Дата [cite: 87, 116]
        hours REAL,               -- Трудочасы [cite: 88, 117]
        amount REAL,              -- Сумма [cite: 89, 118]
        comment TEXT,             -- Комментарий [cite: 90, 119]
        FOREIGN KEY (assignment_id) REFERENCES order_assignments (id) ON DELETE CASCADE
    )
    ''')

    # 5. Таблица ИМУЩЕСТВО [cite: 92]
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        name TEXT NOT NULL,       -- Наименование [cite: 93, 122]
        quantity REAL,            -- Количество [cite: 94, 123]
        comment TEXT,             -- Комментарий для подрядчиков [cite: 95, 124]
        FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE
    )
    ''')

    conn.commit()
    print("База данных 'project_manager.db' успешно создана!")
    conn.close()

if __name__ == '__main__':
    create_db()