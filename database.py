import os
import sqlite3
from config import Config
from werkzeug.security import generate_password_hash

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    HAS_MYSQL = True
except ImportError:
    HAS_MYSQL = False
    MySQLError = Exception

DB_MODE = 'MYSQL'

def get_db_connection():
    """
    Returns an active database connection.
    Attempts MySQL first; falls back gracefully to local SQLite if MySQL is unavailable.
    """
    global DB_MODE
    if HAS_MYSQL:
        try:
            conn = mysql.connector.connect(
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                database=Config.DB_NAME,
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci'
            )
            DB_MODE = 'MYSQL'
            return conn
        except MySQLError:
            pass

    # Fallback to local SQLite for seamless offline hackathon demonstration
    DB_MODE = 'SQLITE'
    sqlite_path = os.path.join(Config.BASE_DIR, 'verishield.db')
    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    init_sqlite_schema(conn)
    return conn

def init_sqlite_schema(conn):
    """Initializes SQLite tables if operating in fallback mode."""
    cursor = conn.cursor()
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'screener',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS screenings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            full_name TEXT NOT NULL,
            dob TEXT,
            gender TEXT,
            document_type TEXT NOT NULL,
            document_number TEXT NOT NULL,
            document_filename TEXT NOT NULL,
            screening_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS screening_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            screening_id INTEGER NOT NULL UNIQUE,
            risk_score INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            recommendation TEXT NOT NULL,
            ocr_status TEXT NOT NULL,
            ocr_text TEXT,
            image_width INTEGER,
            image_height INTEGER,
            blur_score REAL,
            is_blurry BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (screening_id) REFERENCES screenings(id)
        );
        CREATE TABLE IF NOT EXISTS risk_indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            screening_result_id INTEGER NOT NULL,
            indicator_code TEXT NOT NULL,
            indicator_name TEXT NOT NULL,
            category TEXT NOT NULL,
            score_impact INTEGER NOT NULL,
            status TEXT NOT NULL,
            details TEXT,
            FOREIGN KEY (screening_result_id) REFERENCES screening_results(id)
        );
    ''')
    cursor.execute("SELECT id FROM users WHERE username = ?", ('admin',))
    if not cursor.fetchone():
        demo_hash = generate_password_hash('admin123')
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, ?)",
            ('admin', 'admin@verishield.local', demo_hash, 'administrator')
        )
    conn.commit()

def query_db(query, params=(), one=False):
    """
    Executes a SELECT query using parameterized arguments.
    Returns a dictionary or list of dictionaries.
    """
    conn = get_db_connection()
    try:
        if DB_MODE == 'MYSQL':
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params)
            result = cursor.fetchall()
            cursor.close()
            return (result[0] if result else None) if one else result
        else:
            sqlite_query = query.replace('%s', '?')
            cursor = conn.cursor()
            cursor.execute(sqlite_query, params)
            rows = cursor.fetchall()
            result = [dict(row) for row in rows]
            cursor.close()
            return (result[0] if result else None) if one else result
    finally:
        conn.close()

def execute_db(query, params=()):
    """
    Executes an INSERT, UPDATE, or DELETE query using parameterized arguments.
    Returns lastrowid.
    """
    conn = get_db_connection()
    try:
        if DB_MODE == 'MYSQL':
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            last_id = cursor.lastrowid
            cursor.close()
            return last_id
        else:
            sqlite_query = query.replace('%s', '?')
            cursor = conn.cursor()
            cursor.execute(sqlite_query, params)
            conn.commit()
            last_id = cursor.lastrowid
            cursor.close()
            return last_id
    finally:
        conn.close()

def get_db_status():
    """Returns the current active database engine and status."""
    try:
        conn = get_db_connection()
        conn.close()
        return {'engine': DB_MODE, 'status': 'Connected'}
    except Exception as e:
        return {'engine': 'None', 'status': f'Error: {str(e)}'}
