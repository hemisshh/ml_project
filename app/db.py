import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "data"
DB_DIR.mkdir(exist_ok=True)
DB_PATH = DB_DIR / "logs.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clustered_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            raw_event TEXT NOT NULL,
            cluster_id INTEGER NOT NULL,
            norm_service TEXT NOT NULL,
            norm_message TEXT NOT NULL,
            cluster_text TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


def save_clustered_request(
    raw_event: str,
    cluster_id: int,
    norm_service: str,
    norm_message: str,
    cluster_text: str,
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO clustered_requests (
            raw_event,
            cluster_id,
            norm_service,
            norm_message,
            cluster_text
        )
        VALUES (?, ?, ?, ?, ?)
    """, (raw_event, cluster_id, norm_service, norm_message, cluster_text))

    conn.commit()
    inserted_id = cursor.lastrowid
    conn.close()

    return inserted_id


def get_recent_requests(limit: int = 20):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, raw_event, cluster_id, norm_service, norm_message, cluster_text, created_at
        FROM clustered_requests
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows