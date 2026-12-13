
from flask import Flask, render_template, request, redirect, url_for, flash
import requests
import sqlite3
import random
from datetime import datetime

app = Flask(__name__)
app.secret_key = "quoteverse-secret-key"

DATABASE = "quotes.db"
API_URL = "https://dummyjson.com/quotes?limit=0"


# Available moods and matching keywords
MOODS = {
    "Happy": {
        "emoji": "😊",
        "keywords": [
            "happy", "happiness", "joy", "smile", "laugh",
            "fun", "sunshine", "beautiful", "love", "life",
            "pleasure", "cheerful", "wonderful"
        ]
    },

    "Sad": {
        "emoji": "😔",
        "keywords": [
            "sad", "pain", "tears", "hope", "difficult",
            "dark", "strength", "healing", "sorrow",
            "courage", "heart", "suffering"
        ]
    },

    "Love": {
        "emoji": "❤️",
        "keywords": [
            "love", "heart", "relationship", "beloved",
            "romance", "kindness", "affection", "care",
            "friendship", "together", "beautiful"
        ]
    },

"Motivation": {
    "emoji": "🔥",
    "keywords": [
        "success", "work", "dream", "goal",
        "achieve", "great", "hard", "never",
        "try", "effort", "believe", "determination",
        "action", "failure", "win", "victory",
        "ambition", "perseverance", "future",
        "challenge", "inspire"
    ]
},

    "Calm": {
        "emoji": "🌿",
        "keywords": [
            "peace", "calm", "quiet", "silence",
            "mind", "nature", "patience", "still",
            "peaceful", "breathe", "serenity", "simple"
        ]
    },

    "Confidence": {
        "emoji": "✨",
        "keywords": [
            "believe", "yourself", "confidence",
            "strong", "courage", "fear", "potential",
            "power", "brave", "strength", "capable",
            "self", "independent"
        ]
    }
}


# Database connection
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# Create table and upgrade old database
def create_table():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL UNIQUE,
            author TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            mood TEXT DEFAULT 'General'
        )
    """)

    # Add mood column if using the previous database
    columns = [
        row["name"]
        for row in conn.execute("PRAGMA table_info(quotes)").fetchall()
    ]

    if "mood" not in columns:
        conn.execute(
            "ALTER TABLE quotes ADD COLUMN mood TEXT DEFAULT 'General'"
        )

    conn.commit()
    conn.close()


# Fetch quotes from DummyJSON
def fetch_quotes():
    try:
        response = requests.get(API_URL, timeout=8)
        response.raise_for_status()

        data = response.json()
        quotes = data.get("quotes", [])

        if not isinstance(quotes, list):
            return None

        return quotes

    except (requests.RequestException, ValueError):
        return None


# Find a quote matching the selected mood
def fetch_mood_quote(selected_mood):
    quotes = fetch_quotes()

    if quotes is None:
        return None

    keywords = MOODS[selected_mood]["keywords"]

    matching_quotes = []

    for quote in quotes:
        quote_text = quote.get("quote", "")
        text = quote_text.lower()

        if any(keyword in text for keyword in keywords):
            matching_quotes.append(quote)

    if not matching_quotes:
        return None

    return random.choice(matching_quotes)


# Save quote without duplicates
def save_quote(quote_text, author, mood):
    conn = get_db_connection()

    try:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO quotes
            (text, author, fetched_at, mood)
            VALUES (?, ?, ?, ?)
        """, (
            quote_text,
            author,
            datetime.now().strftime("%d-%m-%Y %I:%M:%S %p"),
            mood
        ))

        conn.commit()

        return cursor.rowcount == 1

    finally:
        conn.close()


# Get last 10 quotes
def get_history():
    conn = get_db_connection()

    history = conn.execute("""
        SELECT * FROM quotes
        ORDER BY id DESC
        LIMIT 10
    """).fetchall()

    conn.close()

    return history


# Home page
@app.route("/")
def home():
    return render_template(
        "index.html",
        history=get_history(),
        new_quote=None,
        moods=MOODS,
        selected_mood=None
    )


# Generate mood-based quote
@app.route("/new-quote", methods=["POST"])
def new_quote():

    selected_mood = request.form.get("mood", "").strip()

    if selected_mood not in MOODS:
        flash("Please select a valid mood.", "error")
        return redirect(url_for("home"))

    quote = fetch_mood_quote(selected_mood)

    if quote is None:
        flash(
            "Sorry! We couldn't find a matching quote right now. "
            "Please try another mood or try again later.",
            "error"
        )
        return redirect(url_for("home"))

    quote_text = quote["quote"]
    author = quote["author"]

    save_quote(quote_text, author, selected_mood)

    return render_template(
        "index.html",
        history=get_history(),
        new_quote={
            "text": quote_text,
            "author": author,
            "mood": selected_mood,
            "emoji": MOODS[selected_mood]["emoji"]
        },
        moods=MOODS,
        selected_mood=selected_mood
    )


if __name__ == "__main__":
    create_table()
    app.run(debug=True ,port=5004)
