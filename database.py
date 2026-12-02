import sqlite3
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "shop.db")

print("USING DB:", DB_NAME)

# ================= CONNECT DATABASE =================
def get_db():

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row

    return conn

# ================= INITIALIZE DATABASE =================
def init_db():

    db = sqlite3.connect(DB_NAME)

    # ================= USERS =================
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT
        )
    """)

    # ================= PRODUCTS =================
    db.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            artist TEXT,
            category TEXT,
            price INTEGER,
            image TEXT,
            description TEXT,
            stock INTEGER
        )
    """)
    # ================= CART =================
    db.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_id INTEGER,
            quantity INTEGER DEFAULT 1
        )
    """)
    # ================= ORDERS =================
    db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            address TEXT,
            total INTEGER,
            status TEXT
        )
    """)

    # ================= ORDER ITEMS =================
    db.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            name TEXT,
            price INTEGER,
            quantity INTEGER,
            image TEXT
        )
    """)

    # ================= INSERT PRODUCTS =================
    count = db.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    if count == 0:

        db.executemany("""
            INSERT INTO products
            (name, artist, category, price, image, description, stock)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [

            # ===== BTS =====
            (
                'BTS Album',
                'bts',
                'albums',
                1800,
                'images/bts/album (1).jpg',
                'Official BTS Album Collection',
                15
            ),

            # ===== BLACKPINK =====
            (
                'BLACKPINK Lightstick',
                'blackpink',
                'lightsticks',
                2600,
                'images/bp/album (1).jpg',
                'Official BLACKPINK Lightstick',
                10
            ),

            # ===== TWICE =====
            (
                'TWICE Photocard Set',
                'twice',
                'photocards',
                500,
                'images/twice/album (1).jpg',
                'Limited Edition TWICE Photocards',
                20
            )

    ])

    db.commit()
    db.close()