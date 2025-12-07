import sqlite3
import json

DB_NAME = 'project_manager.db'


class DB:
    def get_connection(self):
        """Создает подключение к БД"""
        conn = sqlite3.connect(DB_NAME)
        conn.row_factory = sqlite3.Row
        return conn

    def create_full_order(self, data: dict):
        """Создает заказ, привязывает подрядчиков и имущество"""
        conn = self.get_connection()  # <-- ТЕПЕРЬ ВЫЗЫВАЕМ ЧЕРЕЗ self
        cursor = conn.cursor()

        try:
            # 1. Создаем сам заказ
            cursor.execute('''
                INSERT INTO orders (crm_id, description, chat_link, files_json)
                VALUES (?, ?, ?, ?)
            ''', (
                data['crm_id'],
                data['description'],
                data['chat_link'],
                json.dumps(data['files_url'])
            ))
            order_id = cursor.lastrowid

            # 2. Добавляем имущество
            for item in data['inventory']:
                cursor.execute('''
                    INSERT INTO inventory (order_id, name, quantity, comment)
                    VALUES (?, ?, ?, ?)
                ''', (order_id, item['name'], item['quantity'], item['comment']))

            # 3. Привязываем подрядчиков
            for cont in data['contractors']:
                cursor.execute('''
                    INSERT INTO contractors (tg_id, username) VALUES (?, ?)
                    ON CONFLICT(tg_id) DO UPDATE SET username=excluded.username
                ''', (cont['tg_id'], cont['username']))

                cursor.execute('SELECT id FROM contractors WHERE tg_id = ?', (cont['tg_id'],))
                row = cursor.fetchone()
                c_id = row['id']

                cursor.execute('''
                    INSERT OR IGNORE INTO order_assignments (order_id, contractor_id, display_mode)
                    VALUES (?, ?, ?)
                ''', (order_id, c_id, cont['display_mode']))

            conn.commit()
            return order_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def add_work_log(self, data: dict):
        """Добавляет отчет о работе"""
        conn = self.get_connection()  # <-- ТЕПЕРЬ ВЫЗЫВАЕМ ЧЕРЕЗ self
        cursor = conn.cursor()
        try:
            cursor.execute('''
                SELECT oa.id FROM order_assignments oa
                JOIN contractors c ON oa.contractor_id = c.id
                WHERE oa.order_id = ? AND c.tg_id = ?
            ''', (data['order_id'], data['contractor_tg_id']))

            res = cursor.fetchone()
            if not res:
                return False

            assignment_id = res['id']

            cursor.execute('''
                INSERT INTO work_logs (assignment_id, log_date, hours, amount, comment)
                VALUES (datetime('now'), ?, ?, ?, ?)
            ''', (data['hours'], data['amount'], data['comment']))

            conn.commit()
            return True
        finally:
            conn.close()

    def get_contractor_orders(self, tg_id: int):
        """Получает заказы для Mini App"""
        conn = self.get_connection()  # <-- ТЕПЕРЬ ВЫЗЫВАЕМ ЧЕРЕЗ self
        cursor = conn.cursor()
        cursor.execute('''
            SELECT o.id, o.crm_id, o.description, o.chat_link 
            FROM orders o
            JOIN order_assignments oa ON o.id = oa.order_id
            JOIN contractors c ON oa.contractor_id = c.id
            WHERE c.tg_id = ?
        ''', (tg_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]