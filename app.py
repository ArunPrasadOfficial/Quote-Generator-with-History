import os
import sqlite3
from contextlib import closing
import requests
from flask import Flask, abort, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
app.config["DATABASE"] = os.path.join(app.root_path, "quotes.db")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # reject oversized request bodies


def get_db():
    """Open one SQLite connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.errorhandler(HTTPException)
def handle_http_error(error):
    return jsonify(error=error.description), error.code


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    app.logger.exception(error)
    return jsonify(error="Something went wrong on the server."), 500


@app.after_request
def security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' https: data:; frame-ancestors 'none'")
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Send a JSON object with Content-Type: application/json.")
    return data


@app.get("/")
def index():
    return render_template("index.html")


QUOTE_API = "https://dummyjson.com/quotes/random"

def init_db():
    with closing(sqlite3.connect(app.config["DATABASE"])) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            author TEXT NOT NULL,
            fetched_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
            UNIQUE (text, author))""")


def history():
    rows = get_db().execute("SELECT * FROM quotes ORDER BY id DESC LIMIT 10")
    return [dict(row) for row in rows]


@app.get("/quotes")
def list_quotes():
    rows = history()
    return jsonify(latest=rows[0] if rows else None, history=rows)


@app.post("/quotes/fetch")
def fetch_quote():
    try:
        response = requests.get(QUOTE_API, timeout=5)
        response.raise_for_status()
        data = response.json()
        text, author = data["quote"].strip(), data["author"].strip()
        if not text or not author:
            raise ValueError("empty quote")
    except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError) as error:
        app.logger.warning("Quote API failed: %s", error)
        return jsonify(error="Could not get a new quote right now. "
                             "Your saved quotes are still here. Please try again."), 502
    db = get_db()
    with db:
        added = db.execute("INSERT OR IGNORE INTO quotes (text, author) VALUES (?, ?)",
                           (text, author)).rowcount == 1
    row = db.execute("SELECT * FROM quotes WHERE text = ? AND author = ?",
                     (text, author)).fetchone()
    return jsonify(latest=dict(row), history=history(), duplicate=not added)


init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5005)
