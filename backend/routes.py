"""
routes.py
---------
Flask Blueprint defining all API endpoints.
Keeps route logic separate from app setup (cleaner architecture).
"""

import sqlite3
from datetime import datetime

from flask import Blueprint, request, jsonify, current_app

from model import predict_url, load_model
from feature_extractor import extract_features, get_feature_names

api = Blueprint("api", __name__)

# Module-level model cache so we only load it once per process
_clf = None


def get_classifier():
    global _clf
    if _clf is None:
        _clf = load_model()
    return _clf


def get_db():
    """Open a connection to the SQLite database defined in app config."""
    conn = sqlite3.connect(current_app.config["DATABASE"])
    conn.row_factory = sqlite3.Row   # lets us access columns by name
    return conn


# ---------------------------------------------------------------------------
# POST /predict
# ---------------------------------------------------------------------------

@api.route("/predict", methods=["POST"])
def predict():
    """
    Accepts JSON: { "url": "https://example.com" }
    Returns:      { "url", "label", "confidence", "features", "timestamp" }
    """
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("url"), str):
        return jsonify({"error": "Request body must contain a 'url' field."}), 400

    url = data["url"].strip()
    if not url:
        return jsonify({"error": "URL cannot be empty."}), 400

    # Run prediction
    clf = get_classifier()
    try:
        result = predict_url(url, clf)
    except ValueError:
        return jsonify({"error": "Invalid URL."}), 400

    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    # Persist to database
    try:
        db = get_db()
        db.execute(
            "INSERT INTO scans (url, result, confidence, timestamp) VALUES (?, ?, ?, ?)",
            (url, result["label"], result["confidence"], timestamp)
        )
        db.commit()
        db.close()
    except Exception as e:
        current_app.logger.error(f"DB insert failed: {e}")

    return jsonify({
        "url": url,
        "label": result["label"],
        "confidence": result["confidence"],
        "features": result["features"],
        "timestamp": timestamp
    })


# ---------------------------------------------------------------------------
# GET /history
# ---------------------------------------------------------------------------

@api.route("/history", methods=["GET"])
def history():
    """
    Returns the last N scans from the database.
    Optional query param: ?limit=20 (default 50)
    """
    try:
        limit = int(request.args.get("limit", 50))
        limit = max(1, min(limit, 200))   # clamp between 1 and 200
    except ValueError:
        limit = 50

    try:
        db = get_db()
        rows = db.execute(
            "SELECT id, url, result, confidence, timestamp FROM scans ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
        db.close()
    except Exception as e:
        current_app.logger.error(f"DB read failed: {e}")
        return jsonify({"error": "Could not retrieve history."}), 500

    records = [
        {
            "id": row["id"],
            "url": row["url"],
            "label": row["result"],
            "confidence": row["confidence"],
            "timestamp": row["timestamp"]
        }
        for row in rows
    ]

    return jsonify({"history": records, "count": len(records)})


# ---------------------------------------------------------------------------
# GET /health
# ---------------------------------------------------------------------------

@api.route("/health", methods=["GET"])
def health():
    """Simple health-check endpoint."""
    return jsonify({"status": "ok"})
