import sqlite3
import random
from typing import List, Dict, Optional

DB_NAME = "products.db"

def init_db():
    """Инициализирует базу данных и создаёт таблицу products"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()

def fill_test_data():
    """Заполняет базу данных 100 тестовыми товарами"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Проверяем, есть ли уже данные
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]
    
    if count > 0:
        conn.close()
        return
    
    # Категории товаров
    categories = {
        "Фрукты": ["Яблоки", "Бананы", "Апельсины", "Виноград", "Клубника", "Манго", "Персики", "Груши", "Сливы", "Вишня"],
        "Овощи": ["Помидоры", "Огурцы", "Морковь", "Картофель", "Лук", "Капуста", "Перец", "Баклажаны", "Кабачки", "Тыква"],
        "Молочные": ["Молоко", "Сыр", "Йогурт", "Творог", "Сметана", "Кефир", "Масло", "Сливки", "Ряженка", "Сыр плавленый"],
        "Мясо": ["Говядина", "Свинина", "Курица", "Индейка", "Баранина", "Колбаса", "Сосиски", "Фарш", "Печень", "Сердце"],
        "Напитки": ["Вода", "Сок", "Чай", "Кофе", "Лимонад", "Энергетик", "Квас", "Морс", "Компот", "Газировка"],
        "Хлеб": ["Хлеб белый", "Хлеб чёрный", "Булочки", "Батон", "Багет", "Лаваш", "Пита", "Круассан", "Пончик", "Печенье"],
        "Сладости": ["Шоколад", "Конфеты", "Печенье", "Торт", "Пирожное", "Мармелад", "Зефир", "Халва", "Вафли", "Пряники"],
        "Бакалея": ["Рис", "Гречка", "Макароны", "Мука", "Сахар", "Соль", "Масло подсолнечное", "Уксус", "Специи", "Приправы"],
        "Рыба": ["Лосось", "Треска", "Сельдь", "Камбала", "Креветки", "Кальмары", "Мидии", "Икра", "Рыбные консервы", "Краб"],
        "Замороженные": ["Мороженое", "Замороженные овощи", "Замороженные ягоды", "Пельмени", "Блины", "Котлеты", "Рыба", "Мясо", "Фрукты", "Тесто"]
    }
    
    products = []
    for category, names in categories.items():
        for name in names:
            price = round(random.uniform(50, 2000), 2)
            products.append((name, category, price))
    
    cursor.executemany(
        "INSERT INTO products (name, category, price) VALUES (?, ?, ?)",
        products
    )
    
    conn.commit()
    conn.close()

def get_all_products() -> List[Dict]:
    """Возвращает все товары из базы данных"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM products ORDER BY id")
    rows = cursor.fetchall()
    
    products = [dict(row) for row in rows]
    conn.close()
    return products

def find_products_by_name(name: str) -> List[Dict]:
    """Ищет товары по совпадению имени"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT * FROM products WHERE name LIKE ? ORDER BY id",
        (f"%{name}%",)
    )
    rows = cursor.fetchall()
    
    products = [dict(row) for row in rows]
    conn.close()
    return products

def add_product(name: str, category: str, price: float) -> Dict:
    """Добавляет новый товар в базу данных"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT INTO products (name, category, price) VALUES (?, ?, ?)",
        (name, category, price)
    )
    
    product_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return {
        "id": product_id,
        "name": name,
        "category": category,
        "price": price
    }
