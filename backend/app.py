"""
app.py
------
Flask application factory.
Creates the app, initialises the database, registers blueprints, and serves
the frontend static files so everything runs from a single `python app.py`.
"""

import os
import sqlite3

from flask import Flask, send_from_directory
from routes import api

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")
DB_DIR = "/tmp" if os.getenv("VERCEL") else BASE_DIR
DATABASE_PATH = os.path.join(DB_DIR, "database.db")


# ---------------------------------------------------------------------------
# Database bootstrap
# ---------------------------------------------------------------------------

def init_db(db_path: str):
    """Create tables if they don't already exist."""
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            url        TEXT    NOT NULL,
            result     TEXT    NOT NULL,
            confidence REAL,
            timestamp  TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app():
    app = Flask(__name__, static_folder=FRONTEND_DIR)
    app.config["DATABASE"] = DATABASE_PATH

    # Ensure the DB is ready before first request
    init_db(DATABASE_PATH)

    # Register API blueprint under /api prefix
    app.register_blueprint(api, url_prefix="/api")

    # Serve frontend files
    @app.route("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/<path:filename>")
    def static_files(filename):
        return send_from_directory(FRONTEND_DIR, filename)

    return app


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = create_app()
    print("=" * 55)
    print("  Phishing Detector API + Frontend")
    print("  http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, port=5000)
