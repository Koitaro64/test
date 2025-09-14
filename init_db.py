import sqlite3

conn = sqlite3.connect('database.db')
cursor = conn.cursor()

# --- テーブルを一旦すべて削除 ---
cursor.execute("DROP TABLE IF EXISTS users")
cursor.execute("DROP TABLE IF EXISTS customers")
cursor.execute("DROP TABLE IF EXISTS products")
cursor.execute("DROP TABLE IF EXISTS orders")
cursor.execute("DROP TABLE IF EXISTS order_details")
cursor.execute("DROP TABLE IF EXISTS suppliers")
cursor.execute("DROP TABLE IF EXISTS reorders") # ← 新しいテーブルも削除対象に

# --- テーブルの作成 ---
# (users, customers, orders, order_details, suppliers, products テーブルの作成は変更なし)
# ... (省略) ...
cursor.execute("CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, password TEXT NOT NULL)")
cursor.execute("CREATE TABLE customers (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_code TEXT NOT NULL UNIQUE, customer_name TEXT NOT NULL)")
cursor.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT, order_date TEXT NOT NULL, customer_id INTEGER NOT NULL, FOREIGN KEY (customer_id) REFERENCES customers (id))")
cursor.execute("CREATE TABLE order_details (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, product_id INTEGER NOT NULL, quantity INTEGER NOT NULL, FOREIGN KEY (order_id) REFERENCES orders (id), FOREIGN KEY (product_id) REFERENCES products (id))")
cursor.execute("CREATE TABLE suppliers (id INTEGER PRIMARY KEY AUTOINCREMENT, supplier_name TEXT NOT NULL, supplier_email TEXT NOT NULL)")
cursor.execute("""
CREATE TABLE products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_code TEXT NOT NULL UNIQUE,
    product_name TEXT NOT NULL,
    price INTEGER NOT NULL,
    stock INTEGER NOT NULL,
    stock_threshold INTEGER,
    reorder_amount INTEGER,
    supplier_id INTEGER,
    FOREIGN KEY (supplier_id) REFERENCES suppliers (id)
)
""")


# --- ▼▼▼ ここから変更 ▼▼▼ ---

# 【新規】発注テーブル
cursor.execute("""
CREATE TABLE reorders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reorder_date TEXT NOT NULL,
    product_id INTEGER NOT NULL,
    supplier_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products (id),
    FOREIGN KEY (supplier_id) REFERENCES suppliers (id)
)
""")

# --- サンプルデータの挿入 ---
# (users, customers, suppliers, products のデータは変更なし)
# ... (省略) ...
cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", ('user', 'pass'))
customers_data = [('C001', '株式会社A'), ('C002', '有限会社B商事'), ('C003', 'Cストア')]
cursor.executemany("INSERT INTO customers (customer_code, customer_name) VALUES (?, ?)", customers_data)
suppliers_data = [('仕入れ先X社', 'supplier.x@example.com'), ('問屋Y', 'supplier.y@example.com')]
cursor.executemany("INSERT INTO suppliers (supplier_name, supplier_email) VALUES (?, ?)", suppliers_data)
products_data = [
    ('P001', '商品X', 1000, 50, 40, 50, 1),
    ('P002', '商品Y', 1500, 30, 20, 30, 2),
    ('P003', '商品Z', 2000, 100, None, None, None)
]
cursor.executemany("""
    INSERT INTO products 
    (product_code, product_name, price, stock, stock_threshold, reorder_amount, supplier_id) 
    VALUES (?, ?, ?, ?, ?, ?, ?)
""", products_data)

# --- ▲▲▲ ここまで変更 ▲▲▲ ---

conn.commit()
conn.close()
print("データベースの初期化が完了しました。")