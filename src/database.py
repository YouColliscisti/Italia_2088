import sqlite3
import os
import sys

def get_db_path():
    """
    Determines the safe path to save the local database.
    - In the compiled executable (.exe / .dmg): saves in the user's home directory (~) to avoid write permission issues.
    - In development (VS Code): saves in the project's root directory.
    """
    if hasattr(sys, '_MEIPASS'):
        base_dir = os.path.expanduser("~")
    else:
        base_dir = os.path.abspath(".")
    return os.path.join(base_dir, "italia2088_save.db")

def init_db():
    """Initializes the database and creates the required tables if they do not exist."""
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    
    # Table for high scores leaderboard
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS highscores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name TEXT NOT NULL,
            operative TEXT,
            score INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Table for game progress and settings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS game_progress (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            unlocked_level INTEGER DEFAULT 1,
            selected_operative TEXT DEFAULT 'BEATRICE',
            music_volume REAL DEFAULT 0.8,
            sfx_volume REAL DEFAULT 0.8
        )
    """)
    
    # Inserts the default progress row if not already present
    cursor.execute("INSERT OR IGNORE INTO game_progress (id) VALUES (1)")
    
    conn.commit()
    conn.close()

def save_score(player_name, score, operative="BEATRICE"):
    """Saves a new score to the leaderboard."""
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO highscores (player_name, operative, score) VALUES (?, ?, ?)",
        (player_name, operative, score)
    )
    conn.commit()
    conn.close()

def get_top_scores(limit=5):
    """Retrieves the highest scores ordered from highest to lowest."""
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    cursor.execute(
        "SELECT player_name, operative, score FROM highscores ORDER BY score DESC LIMIT ?",
        (limit,)
    )
    results = cursor.fetchall()
    conn.close()
    return results

def save_progress(unlocked_level=None, selected_operative=None, music_volume=None, sfx_volume=None):
    """Updates saved game progress or audio settings."""
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    
    if unlocked_level is not None:
        cursor.execute("UPDATE game_progress SET unlocked_level = ? WHERE id = 1", (unlocked_level,))
    if selected_operative is not None:
        cursor.execute("UPDATE game_progress SET selected_operative = ? WHERE id = 1", (selected_operative,))
    if music_volume is not None:
        cursor.execute("UPDATE game_progress SET music_volume = ? WHERE id = 1", (music_volume,))
    if sfx_volume is not None:
        cursor.execute("UPDATE game_progress SET sfx_volume = ? WHERE id = 1", (sfx_volume,))
        
    conn.commit()
    conn.close()

def load_progress():
    """Loads saved progress and settings, returning a dictionary."""
    conn = sqlite3.connect(get_db_path())
    cursor = conn.cursor()
    cursor.execute("SELECT unlocked_level, selected_operative, music_volume, sfx_volume FROM game_progress WHERE id = 1")
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {
            "unlocked_level": row[0],
            "selected_operative": row[1],
            "music_volume": row[2],
            "sfx_volume": row[3]
        }
    return None