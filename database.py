
import sqlite3
import os
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "irrigation.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():

    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = get_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT,
            username TEXT UNIQUE NOT NULL,
            email TEXT,
            password TEXT NOT NULL
        )
    """)

    user_columns = [
        row["name"]
        for row in cursor.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "full_name" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN full_name TEXT")

    if "email" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN email TEXT")

    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email
        ON users(email COLLATE NOCASE)
        WHERE email IS NOT NULL AND email != ''
    """)

    # System state table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_state (
            id INTEGER PRIMARY KEY,
            moisture REAL NOT NULL,
            pump_on INTEGER NOT NULL,
            auto_mode INTEGER NOT NULL,
            updated_at TEXT,
            last_simulated_at TEXT
        )
    """)

    user_columns = [
        row["name"]
        for row in cursor.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "full_name" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN full_name TEXT")

    if "email" not in user_columns:
        cursor.execute("ALTER TABLE users ADD COLUMN email TEXT")

    cursor.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email
        ON users(email COLLATE NOCASE)
        WHERE email IS NOT NULL AND email != ''
    """)

    # Add simulation timestamp to existing database if missing
    columns = [
        row["name"]
        for row in cursor.execute(
            "PRAGMA table_info(system_state)"
        ).fetchall()
    ]

    if "last_simulated_at" not in columns:

        cursor.execute("""
            ALTER TABLE system_state
            ADD COLUMN last_simulated_at TEXT
        """)

    # Initialize timestamp for existing database
    cursor.execute("""
        UPDATE system_state
        SET last_simulated_at =
            COALESCE(updated_at, CURRENT_TIMESTAMP)
        WHERE id = 1 AND last_simulated_at IS NULL
    """)

    # Moisture readings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            moisture REAL NOT NULL,
            recorded_at TEXT NOT NULL
        )
    """)

    # Irrigation logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS irrigation_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT NOT NULL,
            mode TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        )
    """)

    # Create admin account if it doesn't exist
    cursor.execute(
        "SELECT id FROM users WHERE username = ?",
        ("admin",)
    )

    if cursor.fetchone() is None:

        cursor.execute("""
            INSERT INTO users (username, password)
            VALUES (?, ?)
        """, (
            "admin",
            generate_password_hash("Rose@123")
        ))

    # Initial system state
    cursor.execute("""
        INSERT OR IGNORE INTO system_state
        (id, moisture, pump_on, auto_mode,
         updated_at, last_simulated_at)
        VALUES (
            1, 35, 1, 1,
            CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
    """)

    # Initial moisture reading
    cursor.execute("SELECT COUNT(*) FROM readings")

    if cursor.fetchone()[0] == 0:

        cursor.execute("""
            INSERT INTO readings (moisture, recorded_at)
            VALUES (35, CURRENT_TIMESTAMP)
        """)

    # Initial irrigation log
    cursor.execute("SELECT COUNT(*) FROM irrigation_logs")

    if cursor.fetchone()[0] == 0:

        cursor.execute("""
            INSERT INTO irrigation_logs
            (status, mode, recorded_at)
            VALUES ('ON', 'Automatic', CURRENT_TIMESTAMP)
        """)

    conn.commit()
    conn.close()


def verify_user(username, password):

    from werkzeug.security import check_password_hash

    conn = get_connection()

    user = conn.execute("""
    SELECT * FROM users
    WHERE username = ? COLLATE NOCASE
""", (username,)).fetchone()

    conn.close()

    if user and check_password_hash(user["password"], password):
        return user["id"], user["username"]

    return None
def create_user(full_name, username, email, password):
    conn = get_connection()

    try:
        existing_user = conn.execute("""
            SELECT id FROM users
            WHERE username = ? COLLATE NOCASE
               OR email = ? COLLATE NOCASE
        """, (username, email)).fetchone()

        if existing_user:
            return False

        hashed_password = generate_password_hash(password)

        conn.execute("""
            INSERT INTO users (full_name, username, email, password)
            VALUES (?, ?, ?, ?)
        """, (full_name, username, email, hashed_password))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()