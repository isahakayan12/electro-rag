"""
database.py
=============================================================================
This module handles SQLite database setup, table creation, and connection helpers.
Designed to be simple, clean, and easy to understand for Data Analysts.
=============================================================================
"""

import sqlite3
import os
import shutil

# Default database path resolved relative to this module (works in serverless cwd)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BUNDLED_DB_PATH = os.path.join(BASE_DIR, "transformers.db")


def _resolve_db_path():
    env_path = os.getenv("DATABASE_PATH")
    if env_path:
        return env_path

    # Vercel serverless filesystems are read-only except /tmp.
    # Copy the bundled SQLite DB to /tmp once per warm container so resets work.
    if os.getenv("VERCEL"):
        tmp_db = "/tmp/transformers.db"
        if not os.path.exists(tmp_db) and os.path.exists(BUNDLED_DB_PATH):
            shutil.copy2(BUNDLED_DB_PATH, tmp_db)
        return tmp_db

    return BUNDLED_DB_PATH


DB_NAME = _resolve_db_path()


def get_db_connection(db_path=None):
    """
    Creates and returns a connection to the SQLite database.
    row_factory is set to sqlite3.Row so we can access columns by name (e.g., row['name']).
    """
    target_path = db_path if db_path is not None else _resolve_db_path()
    conn = sqlite3.connect(target_path)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables(db_path=DB_NAME):
    """
    Creates all necessary tables if they do not already exist:
    1. transformers      - Master table of physical transformers and specifications
    2. hourly_readings   - Time-series electrical sensor readings (voltage, current, kVA, kW, PF)
    3. events            - Flagged overload, near-capacity, auto-trip, and manual reset events
    4. maintenance_logs  - Narrative log entries (used for RAG similarity search)
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # 1. Transformers Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transformers (
        transformer_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        location TEXT NOT NULL,
        rated_kva REAL NOT NULL,
        line_id TEXT NOT NULL,
        installed_date TEXT NOT NULL
    );
    """)

    # 2. Hourly Readings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS hourly_readings (
        reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
        transformer_id INTEGER NOT NULL,
        timestamp TEXT NOT NULL,
        voltage REAL NOT NULL,
        current REAL NOT NULL,
        kva REAL NOT NULL,
        kw REAL NOT NULL,
        power_factor REAL NOT NULL,
        FOREIGN KEY (transformer_id) REFERENCES transformers (transformer_id)
    );
    """)

    # 3. Events Table (Overloads, Trips, Warnings, Resets)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS events (
        event_id INTEGER PRIMARY KEY AUTOINCREMENT,
        transformer_id INTEGER NOT NULL,
        timestamp TEXT NOT NULL,
        event_type TEXT NOT NULL,
        threshold_pct REAL NOT NULL,
        actual_kva REAL NOT NULL,
        notes TEXT,
        FOREIGN KEY (transformer_id) REFERENCES transformers (transformer_id)
    );
    """)

    # 4. Maintenance Logs Table (Used for RAG context)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS maintenance_logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        transformer_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        description TEXT NOT NULL,
        FOREIGN KEY (transformer_id) REFERENCES transformers (transformer_id)
    );
    """)

    # Commit changes and close
    conn.commit()
    conn.close()
    print(f" Database tables created successfully in '{db_path}'.")


if __name__ == "__main__":
    create_tables()
