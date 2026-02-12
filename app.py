import os
import sqlite3
from datetime import datetime

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
import joblib
import numpy as np

# ------------------------------------
# Flask app configuration
# ------------------------------------
app = Flask(__name__)
app.secret_key = "change_this_to_a_random_secret_key"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "stress.db")
MODEL_PATH = os.path.join(BASE_DIR, "stress_model.pkl")


# ------------------------------------
# Database helpers
# ------------------------------------
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they do not exist."""
    conn = get_db_connection()
    cur = conn.cursor()

    # Users table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
        """
    )

    # Prediction history table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            sleep_hours REAL,
            study_hours REAL,
            screen_time REAL,
            exercise INTEGER,
            water_intake REAL,
            mood_level INTEGER,
            stress_label TEXT,
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
        """
    )

    conn.commit()
    conn.close()


# Initialize database on startup
init_db()

# ------------------------------------
# Load ML model
# ------------------------------------
if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)
else:
    model = None  # app will show a friendly error if model not trained


# ------------------------------------
# Authentication helpers
# ------------------------------------
def login_required(func):
    """Simple decorator to protect routes."""
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return func(*args, **kwargs)

    return wrapper


# ------------------------------------
# Routes
# ------------------------------------
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        # Basic server-side validation
        if not name or not email or not password:
            flash("All fields are required.", "danger")
            return render_template("signup.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("signup.html")

        password_hash = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (name, email, password_hash),
            )
            conn.commit()
            flash("Account created successfully. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Email already registered. Please log in.", "warning")
            return render_template("signup.html")
        finally:
            conn.close()

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cur.fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash("Logged in successfully.", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT sleep_hours, study_hours, screen_time,
               exercise, water_intake, mood_level,
               stress_label, created_at
        FROM predictions
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 10;
        """,
        (user_id,),
    )
    history = cur.fetchall()
    conn.close()

    return render_template("dashboard.html", history=history)


@app.route("/predict", methods=["GET", "POST"])
@login_required
def predict():
    if request.method == "POST":
        if model is None:
            flash("Model is not trained yet. Please run train_model.py.", "danger")
            return redirect(url_for("dashboard"))

        try:
            sleep_hours = float(request.form.get("sleep_hours", 0))
            study_hours = float(request.form.get("study_hours", 0))
            screen_time = float(request.form.get("screen_time", 0))
            exercise = request.form.get("exercise", "no")
            water_intake = float(request.form.get("water_intake", 0))
            mood_level = int(request.form.get("mood_level", 5))
        except ValueError:
            flash("Please enter valid numeric values.", "danger")
            return render_template("predict.html")

        exercise_binary = 1 if exercise.lower() == "yes" else 0

        features = np.array(
            [
                [
                    sleep_hours,
                    study_hours,
                    screen_time,
                    exercise_binary,
                    water_intake,
                    mood_level,
                ]
            ]
        )

        stress_label = model.predict(features)[0]

        # Save prediction to DB
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO predictions (
                user_id, sleep_hours, study_hours, screen_time,
                exercise, water_intake, mood_level,
                stress_label, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                sleep_hours,
                study_hours,
                screen_time,
                exercise_binary,
                water_intake,
                mood_level,
                stress_label,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        conn.commit()
        conn.close()

        suggestions = get_suggestions(stress_label)

        return render_template(
            "result.html",
            stress_label=stress_label,
            suggestions=suggestions,
            sleep_hours=sleep_hours,
            study_hours=study_hours,
            screen_time=screen_time,
            exercise=exercise,
            water_intake=water_intake,
            mood_level=mood_level,
        )

    return render_template("predict.html")


# ------------------------------------
# Simple suggestion logic
# ------------------------------------
def get_suggestions(label):
    """Return a list of text suggestions based on stress level."""
    if label == "Low":
        return [
            "Keep maintaining a balanced routine.",
            "Continue regular sleep and hydration.",
            "Practice short mindfulness or breathing exercises.",
        ]
    elif label == "Medium":
        return [
            "Take short breaks between study sessions.",
            "Limit screen time before bed.",
            "Do light exercise or stretching for 15–20 minutes.",
        ]
    else:  # High
        return [
            "Talk to a trusted friend, family member, or counselor.",
            "Avoid all-nighters and try to get 7–8 hours of sleep.",
            "Consider guided relaxation, journaling, or meditation.",
        ]


# ------------------------------------
# Run app
# ------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
