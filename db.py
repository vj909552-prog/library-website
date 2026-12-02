# Database connection and first-time setup
import os
import sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "database", "library.db")
SCHEMA_FILE = os.path.join(BASE, "database", "schema.sql")
TODAY = "date('now','localtime')"


def connect():
    db = sqlite3.connect(DB)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def setup():
    """Create library.db from schema.sql (tables, sample data, view, triggers) on first run."""
    if os.path.exists(DB):
        return
    with open(SCHEMA_FILE, encoding="utf-8") as f:
        schema = f.read()
    db = connect()
    try:
        db.executescript("BEGIN;" + schema + "COMMIT;")
    except Exception:
        db.close()
        os.remove(DB)
        raise
    db.close()
