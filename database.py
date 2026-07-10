import sqlite3
import json
from config import DB_PATH

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Chat memory table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Reels draft table to keep track of generated scripts and media files before posting
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reels_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        topic TEXT NOT NULL,
        script TEXT NOT NULL,
        image_prompt TEXT NOT NULL,
        caption TEXT NOT NULL,
        audio_path TEXT,
        image_path TEXT,
        video_path TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    conn.close()

def add_chat_message(user_id: int, role: str, content: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chat_memory (user_id, role, content) VALUES (?, ?, ?)",
        (user_id, role, content)
    )
    conn.commit()
    conn.close()

def get_chat_history(user_id: int, limit: int = 15):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, content FROM chat_memory WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit)
    )
    rows = cursor.fetchall()
    conn.close()
    # Return in chronological order
    return [{"role": r, "content": c} for r, c in reversed(rows)]

def clear_chat_history(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM chat_memory WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def save_draft(user_id: int, topic: str, script: str, image_prompt: str, caption: str,
               audio_path: str = None, image_path: str = None, video_path: str = None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO reels_drafts (user_id, topic, script, image_prompt, caption, audio_path, image_path, video_path)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, topic, script, image_prompt, caption, audio_path, image_path, video_path))
    conn.commit()
    conn.close()

def get_latest_draft(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT topic, script, image_prompt, caption, audio_path, image_path, video_path, id
    FROM reels_drafts WHERE user_id = ? ORDER BY id DESC LIMIT 1
    """, (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "topic": row[0],
            "script": row[1],
            "image_prompt": row[2],
            "caption": row[3],
            "audio_path": row[4],
            "image_path": row[5],
            "video_path": row[6],
            "id": row[7]
        }
    return None

def update_draft_media(draft_id: int, audio_path: str, image_path: str, video_path: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
    UPDATE reels_drafts
    SET audio_path = ?, image_path = ?, video_path = ?
    WHERE id = ?
    """, (audio_path, image_path, video_path, draft_id))
    conn.commit()
    conn.close()

# Initialize database on import
init_db()
