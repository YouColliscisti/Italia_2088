import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path("italia2088_save.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS game_progress (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                unlocked_level INTEGER NOT NULL DEFAULT 1,
                selected_operative TEXT NOT NULL DEFAULT 'BEATRICE',
                total_matches INTEGER NOT NULL DEFAULT 0,
                total_launches INTEGER NOT NULL DEFAULT 0,
                last_stopped_level INTEGER NOT NULL DEFAULT 1,
                last_outcome TEXT NOT NULL DEFAULT 'NONE',
                updated_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS session_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                operative TEXT NOT NULL,
                level_reached INTEGER NOT NULL DEFAULT 1,
                score INTEGER NOT NULL DEFAULT 0,
                difficulty TEXT NOT NULL DEFAULT 'Normal',
                timestamp TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS match_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operative TEXT NOT NULL,
                score INTEGER NOT NULL DEFAULT 0,
                outcome TEXT NOT NULL,
                level_reached INTEGER NOT NULL DEFAULT 1,
                difficulty TEXT NOT NULL DEFAULT 'Normal',
                played_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS highscores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                operative TEXT NOT NULL,
                score INTEGER NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Normal',
                achieved_at TEXT NOT NULL
            )
        """)

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("""
            INSERT OR IGNORE INTO game_progress (
                id, unlocked_level, selected_operative, total_matches,
                total_launches, last_stopped_level, last_outcome, updated_at
            )
            VALUES (1, 1, 'BEATRICE', 0, 0, 1, 'NONE', ?)
        """, (now,))
        conn.commit()


def record_app_launch(operative="BEATRICE", difficulty="Normal"):
    """Registra ogni apertura del gioco e incrementa il contatore degli accessi."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE game_progress
            SET total_launches = total_launches + 1,
                updated_at = ?
            WHERE id = 1
        """, (now,))

        cursor.execute("""
            INSERT INTO session_logs (event_type, operative, level_reached, score, difficulty, timestamp)
            VALUES ('APP_OPENED', ?, 1, 0, ?, ?)
        """, (operative, difficulty, now))
        conn.commit()


def record_match_result(operative, score, outcome, level_reached=1, difficulty="Normal"):
    """Registra fine partita, livello in cui ti sei fermata, punteggio e aggiorna i progressi."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO match_history (operative, score, outcome, level_reached, difficulty, played_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (operative, score, outcome, level_reached, difficulty, now))

        cursor.execute("""
            INSERT INTO session_logs (event_type, operative, level_reached, score, difficulty, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (f"STOPPED_{outcome}", operative, level_reached, score, difficulty, now))

        next_level = level_reached + 1 if outcome in ("WIN", "VICTORY") else level_reached
        cursor.execute("""
            UPDATE game_progress
            SET total_matches = total_matches + 1,
                selected_operative = ?,
                unlocked_level = MAX(unlocked_level, ?),
                last_stopped_level = ?,
                last_outcome = ?,
                updated_at = ?
            WHERE id = 1
        """, (operative, next_level, level_reached, outcome, now))

        if score > 0:
            cursor.execute("""
                INSERT INTO highscores (operative, score, difficulty, achieved_at)
                VALUES (?, ?, ?, ?)
            """, (operative, score, difficulty, now))

        conn.commit()