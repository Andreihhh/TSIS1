import sqlite3
import csv
import json
import os

# Используем локальный файл базы данных (без паролей и серверов)
def get_connection():
    return sqlite3.connect('phonebook_data.db')

class ContactBook:
    def __init__(self):
        # Создаем таблицы, если их еще нет
        self._setup_db()

    def _setup_db(self):
        """Автоматическая настройка структуры таблиц в SQLite"""
        conn = get_connection()
        cur = conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE
            );
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT,
                phone TEXT,
                email TEXT,
                birthday TEXT,
                group_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (group_id) REFERENCES groups(id)
            );
            CREATE TABLE IF NOT EXISTS phones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_id INTEGER,
                phone TEXT,
                type TEXT,
                FOREIGN KEY (contact_id) REFERENCES contacts(id)
            );
        """)
        conn.commit()
        conn.close()

    def add_new_contact(self):
        """Добавление контакта и нескольких номеров"""
        name = input("Имя: ").strip()
        mail = input("Email: ").strip()
        bday = input("Дата рождения (YYYY-MM-DD): ").strip()
        group = input("Группа: ").strip()
        main_p = input("Основной телефон: ").strip()
        p_type = input("Тип (home/work/mobile): ").strip().lower()

        conn = get_connection()
        cur = conn.cursor()

        # Работа с группой
        cur.execute("SELECT id FROM groups WHERE name = ?", (group,))
        row = cur.fetchone()
        if row is None:
            cur.execute("INSERT INTO groups(name) VALUES (?)", (group,))
            group_id = cur.lastrowid
        else:
            group_id = row[0]

        # Вставка контакта
        cur.execute(
            "INSERT INTO contacts(first_name, phone, email, birthday, group_id) VALUES (?, ?, ?, ?, ?)",
            (name, main_p, mail if mail else None, bday if bday else None, group_id)
        )
        contact_id = cur.lastrowid

        # Сохранение телефонов
        cur.execute("INSERT INTO phones(contact_id, phone, type) VALUES (?, ?, ?)", 
                    (contact_id, main_p, p_type))

        while True:
            extra = input("Доп. номер (пусто чтобы стоп): ").strip()
            if not extra: break
            ext_type = input("Тип доп. номера: ").strip().lower()
            cur.execute("INSERT INTO phones(contact_id, phone, type) VALUES (?, ?, ?)", 
                        (contact_id, extra, ext_type))

        conn.commit()
        conn.close()
        print("Контакт сохранен.")

    def add_extra_phone(self):
        """Замена CALL add_phone: прямой запрос"""
        name = input("Имя контакта: ").strip()
        new_p = input("Новый номер: ").strip()
        p_t = input("Тип: ").strip().lower()

        conn = get_connection()
        cur = conn.cursor()
        
        # Находим ID контакта по имени
        cur.execute("SELECT id FROM contacts WHERE first_name = ?", (name,))
        res = cur.fetchone()
        if res:
            cur.execute("INSERT INTO phones(contact_id, phone, type) VALUES (?, ?, ?)", (res[0], new_p, p_t))
            conn.commit()
            print("Номер добавлен.")
        else:
            print("Контакт не найден.")
        conn.close()

    def update_group(self):
        """Замена CALL move_to_group"""
        name = input("Имя контакта: ").strip()
        new_g = input("Новая группа: ").strip()

        conn = get_connection()
        cur = conn.cursor()
        
        # Проверяем/создаем группу
        cur.execute("SELECT id FROM groups WHERE name = ?", (new_g,))
        g_res = cur.fetchone()
        g_id = g_res[0] if g_res else None
        
        if not g_id:
            cur.execute("INSERT INTO groups(name) VALUES (?)", (new_g,))
            g_id = cur.lastrowid

        cur.execute("UPDATE contacts SET group_id = ? WHERE first_name = ?", (g_id, name))
        conn.commit()
        conn.close()
        print("Группа изменена.")

    def search_email(self):
        """Поиск по части почты (SQLite использует LIKE)"""
        pattern = input("Введите часть email: ").strip()
        conn = get_connection()
        cur = conn.cursor()
        # В SQLite используем обычный LIKE (он не чувствителен к регистру для ASCII)
        cur.execute("SELECT * FROM contacts WHERE email LIKE ?", (f"%{pattern}%",))
        for row in cur.fetchall(): print(row)
        conn.close()

    def view_pages(self):
        """Пагинация (Limit/Offset)"""
        size = int(input("Размер страницы: "))
        offset = 0
        while True:
            conn = get_connection()
            cur = conn.cursor()
            cur.execute("SELECT id, first_name, phone FROM contacts LIMIT ? OFFSET ?", (size, offset))
            rows = cur.fetchall()
            print("\n--- Данные ---")
            for r in rows: print(r)
            conn.close()

            cmd = input("\n[n]ext / [p]rev / [q]uit: ").lower()
            if cmd == 'n': offset += size
            elif cmd == 'p': offset = max(0, offset - size)
            elif cmd == 'q': break

    def main_menu(self):
        actions = {
            "1": self.add_new_contact,
            "2": self.add_extra_phone,
            "3": self.update_group,
            "4": self.search_email,
            "5": self.view_pages,
            "0": exit
        }
        while True:
            print("\n=== ТЕЛЕФОННАЯ КНИГА (SQLite) ===")
            print("1. Добавить контакт")
            print("2. Добавить телефон к существующему")
            print("3. Сменить группу")
            print("4. Поиск по Email")
            print("5. Постраничный просмотр")
            print("0. Выход")
            
            choice = input("Выбор: ").strip()
            if choice in actions:
                actions[choice]()
            else:
                print("Неверный ввод.")

if __name__ == "__main__":
    app = ContactBook()
    app.main_menu()
