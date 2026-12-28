
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    session,
    redirect,
    url_for
)

from dotenv import load_dotenv
from sarvamai import SarvamAI
from pathlib import Path
from functools import wraps
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

import sqlite3
import os
import json
import math
import re

from datetime import datetime, date


# ==========================================
# CONFIGURATION
# ==========================================

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("FLASK_SECRET_KEY is missing from .env")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 7
)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "sakhi.db"


# ==========================================
# LANGUAGES
# ==========================================

LANGUAGES = [
    "en", "ta", "hi", "te",
    "kn", "ml", "bn", "mr"
]

LANGUAGE_CODES = {
    "en": "en-IN",
    "ta": "ta-IN",
    "hi": "hi-IN",
    "te": "te-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "bn": "bn-IN",
    "mr": "mr-IN"
}

LANGUAGE_NAMES = {
    "en": "English",
    "ta": "Tamil",
    "hi": "Hindi",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
    "bn": "Bengali",
    "mr": "Marathi"
}


# ==========================================
# SARVAM AI CONFIGURATION
# ==========================================

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")

sarvam_client = (
    SarvamAI(api_subscription_key=SARVAM_API_KEY)
    if SARVAM_API_KEY
    else None
)


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db():

    connection = sqlite3.connect(DATABASE)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    connection = get_db()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (

                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE,
                phone_number TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        user_columns = connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()

        user_column_names = [
            column["name"]
            for column in user_columns
        ]

        if "phone_number" not in user_column_names:

            connection.execute("""
                ALTER TABLE users
                ADD COLUMN phone_number TEXT
            """)

        if "profile_email" not in user_column_names:

            connection.execute("""
                ALTER TABLE users
                ADD COLUMN profile_email TEXT
            """)

        if "profile_date_of_birth" not in user_column_names:

            connection.execute("""
                ALTER TABLE users
                ADD COLUMN profile_date_of_birth TEXT
            """)

        if "profile_city" not in user_column_names:

            connection.execute("""
                ALTER TABLE users
                ADD COLUMN profile_city TEXT
            """)

        if "profile_occupation" not in user_column_names:

            connection.execute("""
                ALTER TABLE users
                ADD COLUMN profile_occupation TEXT
            """)

        connection.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_users_phone
            ON users(phone_number)
        """)

        # TRANSACTIONS TABLE

        connection.execute("""
            CREATE TABLE IF NOT EXISTS transactions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

            )
        """)

        transaction_columns = connection.execute(
            "PRAGMA table_info(transactions)"
        ).fetchall()

        transaction_column_names = [
            column["name"]
            for column in transaction_columns
        ]

        if "user_id" not in transaction_column_names:

            connection.execute("""
                ALTER TABLE transactions
                ADD COLUMN user_id INTEGER REFERENCES users(id)
            """)

        # SAVINGS GOALS TABLE

        connection.execute("""
            CREATE TABLE IF NOT EXISTS savings_goals (

                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                goal_name TEXT NOT NULL,
                target_amount REAL NOT NULL,
                saved_amount REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                REFERENCES users(id)

            )
        """)

        # INDEXES

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_transactions_user
            ON transactions(user_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_goals_user
            ON savings_goals(user_id)
        """)

        connection.commit()

    finally:

        connection.close()


initialize_database()


# ==========================================
# MOBILE NUMBER VALIDATION
# ==========================================

def normalize_indian_mobile(value):

    if not isinstance(value, str):
        return None

    digits = re.sub(r"\D", "", value)

    if len(digits) == 12 and digits.startswith("91"):

        digits = digits[2:]

    if (
        len(digits) == 10
        and digits[0] in "6789"
    ):

        return digits

    return None


# ==========================================
# AUTHENTICATION HELPERS
# ==========================================

def get_current_user():

    user_id = session.get("user_id")

    if not user_id:
        return None

    connection = get_db()

    try:

        user = connection.execute("""
            SELECT
                id,
                name,
                phone_number,
                created_at,
                profile_email,
                profile_date_of_birth,
                profile_city,
                profile_occupation
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        return user

    finally:

        connection.close()


def login_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:

            if request.path.startswith("/api/"):

                return jsonify({
                    "success": False,
                    "message": "Please log in to continue."
                }), 401

            return redirect(url_for("login"))

        user = get_current_user()

        if not user:

            session.clear()

            if request.path.startswith("/api/"):

                return jsonify({
                    "success": False,
                    "message": "Your session is no longer valid."
                }), 401

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return decorated_function


# ==========================================
# ACCOUNT PAGE RENDER HELPER
# ==========================================

def render_account_page(success=None, error=None):

    user = get_current_user()

    if not user:

        session.clear()

        return redirect(url_for("login"))

    profile = {
        "email": user["profile_email"] or "",
        "date_of_birth": user["profile_date_of_birth"] or "",
        "city": user["profile_city"] or "",
        "occupation": user["profile_occupation"] or ""
    }

    return render_template(
        "account.html",
        user=user,
        user_name=user["name"],
        phone_number=user["phone_number"],
        created_at=user["created_at"],
        profile=profile,
        language=session.get("language", "en"),
        success=success,
        error=error
    )


# ==========================================
# TRANSACTION SUMMARY
# ==========================================

def get_transaction_summary(user_id):

    connection = get_db()

    try:

        rows = connection.execute("""
            SELECT
                type,
                COALESCE(SUM(amount), 0) AS total
            FROM transactions
            WHERE user_id = ?
            GROUP BY type
        """, (user_id,)).fetchall()

    finally:

        connection.close()

    income = 0
    expenses = 0

    for row in rows:

        if row["type"] == "income":
            income = row["total"]

        elif row["type"] == "expense":
            expenses = row["total"]

    return {
        "income": income,
        "expenses": expenses,
        "balance": income - expenses
    }


# ==========================================
# ROOT PAGE
# ==========================================

@app.route("/")
def home():

    return redirect(url_for("home_page"))


# ==========================================
# SAKHI HOME PAGE
# ==========================================

@app.route("/home")
def home_page():

    user = get_current_user()

    return render_template(
        "index.html",
        language=session.get("language", "en"),
        user_name=user["name"] if user else None
    )


# ==========================================
# REGISTRATION
# ==========================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        phone_input = request.form.get(
            "phone_number", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        phone_number = normalize_indian_mobile(
            phone_input
        )

        if not name or len(name) > 80:

            return render_template(
                "register.html",
                error="Please enter a valid name.",
                name=name,
                phone_number=phone_input
            )

        if not phone_number:

            return render_template(
                "register.html",
                error="Enter a valid 10-digit Indian mobile number.",
                name=name,
                phone_number=phone_input
            )

        if len(password) < 8 or len(password) > 128:

            return render_template(
                "register.html",
                error="Password must contain 8 to 128 characters.",
                name=name,
                phone_number=phone_input
            )

        if password != confirm_password:

            return render_template(
                "register.html",
                error="Passwords do not match.",
                name=name,
                phone_number=phone_input
            )

        password_hash = generate_password_hash(password)

        connection = get_db()

        try:

            internal_email = (
                phone_number + "@phone.sakhi.local"
            )

            cursor = connection.execute("""

                INSERT INTO users (
                    name,
                    email,
                    phone_number,
                    password_hash
                )

                VALUES (?, ?, ?, ?)

            """, (
                name,
                internal_email,
                phone_number,
                password_hash
            ))

            new_user_id = cursor.lastrowid

            connection.commit()

        except sqlite3.IntegrityError:

            return render_template(
                "register.html",
                error="This mobile number is already registered.",
                name=name,
                phone_number=phone_input
            )

        finally:

            connection.close()

        session.clear()

        session["user_id"] = new_user_id
        session["user_name"] = name
        session["language"] = "en"

        session.permanent = True

        return redirect(url_for("home_page"))

    return render_template("register.html")


# ==========================================
# LOGIN
# ==========================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        phone_input = request.form.get(
            "phone_number", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        phone_number = normalize_indian_mobile(
            phone_input
        )

        if not phone_number:

            return render_template(
                "login.html",
                error="Please enter a valid mobile number.",
                phone_number=phone_input
            )

        connection = get_db()

        try:

            user = connection.execute("""
                SELECT
                    id,
                    name,
                    phone_number,
                    password_hash
                FROM users
                WHERE phone_number = ?
            """, (phone_number,)).fetchone()

        finally:

            connection.close()

        if (
            user
            and check_password_hash(
                user["password_hash"],
                password
            )
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["language"] = "en"

            session.permanent = True

            return redirect(url_for("home_page"))

        return render_template(
            "login.html",
            error="Incorrect mobile number or password.",
            phone_number=phone_input
        )

    return render_template("login.html")


# ==========================================
# ACCOUNT CENTER
# ==========================================

@app.route("/account", methods=["GET"])
@login_required
def account():

    return render_account_page()


# ==========================================
# UPDATE PERSONAL PROFILE
# ==========================================

@app.route("/account/update-profile", methods=["POST"])
@login_required
def update_profile():

    user_id = session["user_id"]

    email = request.form.get(
        "email", ""
    ).strip()

    date_of_birth = request.form.get(
        "date_of_birth", ""
    ).strip()

    city = request.form.get(
        "city", ""
    ).strip()

    occupation = request.form.get(
        "occupation", ""
    ).strip()

    if len(email) > 254:

        return render_account_page(
            error="Email address is too long."
        )

    if email:

        email_pattern = (
            r"^[A-Za-z0-9._%+-]+@"
            r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
        )

        if not re.match(email_pattern, email):

            return render_account_page(
                error="Please enter a valid email address."
            )

    if date_of_birth:

        try:

            birth_date = datetime.strptime(
                date_of_birth,
                "%Y-%m-%d"
            ).date()

            if birth_date > date.today():

                return render_account_page(
                    error="Date of birth cannot be in the future."
                )

        except ValueError:

            return render_account_page(
                error="Please enter a valid date of birth."
            )

    if len(city) > 100:

        return render_account_page(
            error="City name must be under 100 characters."
        )

    if len(occupation) > 100:

        return render_account_page(
            error="Occupation must be under 100 characters."
        )

    connection = get_db()

    try:

        connection.execute("""

            UPDATE users

            SET
                profile_email = ?,
                profile_date_of_birth = ?,
                profile_city = ?,
                profile_occupation = ?

            WHERE id = ?

        """, (
            email or None,
            date_of_birth or None,
            city or None,
            occupation or None,
            user_id
        ))

        connection.commit()

    except sqlite3.Error:

        connection.rollback()

        app.logger.exception("Profile update error")

        return render_account_page(
            error="Unable to save your profile. Please try again."
        )

    finally:

        connection.close()

    return render_account_page(
        success="Your profile has been updated successfully."
    )


# ==========================================
# CHANGE PASSWORD
# ==========================================

@app.route("/account/change-password", methods=["POST"])
@login_required
def change_password():

    current_password = request.form.get(
        "current_password", ""
    )

    new_password = request.form.get(
        "new_password", ""
    )

    confirm_password = request.form.get(
        "confirm_password", ""
    )

    user_id = session["user_id"]

    if (
        not current_password
        or not new_password
        or not confirm_password
    ):

        return render_account_page(
            error="Please fill in all password fields."
        )

    if len(new_password) < 8 or len(new_password) > 128:

        return render_account_page(
            error="Your new password must contain 8 to 128 characters."
        )

    if new_password != confirm_password:

        return render_account_page(
            error="The new passwords do not match."
        )

    if current_password == new_password:

        return render_account_page(
            error="Your new password must be different from your current password."
        )

    connection = get_db()

    try:

        user = connection.execute("""
            SELECT password_hash
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        if not user:

            session.clear()

            return redirect(url_for("login"))

        if not check_password_hash(
            user["password_hash"],
            current_password
        ):

            return render_account_page(
                error="Your current password is incorrect."
            )

        updated_password_hash = generate_password_hash(
            new_password
        )

        connection.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
        """, (
            updated_password_hash,
            user_id
        ))

        connection.commit()

    except sqlite3.Error:

        connection.rollback()

        app.logger.exception("Password update error")

        return render_account_page(
            error="Unable to update your password. Please try again."
        )

    finally:

        connection.close()

    return render_account_page(
        success="Your password has been updated successfully."
    )


# ==========================================
# LOGOUT
# ==========================================

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return redirect(url_for("login"))


# ==========================================
# LANGUAGE SELECTION
# ==========================================

@app.route("/set-language", methods=["POST"])
def set_language():

    data = request.get_json(silent=True) or {}

    language = data.get("language")

    if language not in LANGUAGES:

        return jsonify({
            "success": False,
            "message": "Unsupported language."
        }), 400

    session["language"] = language

    return jsonify({
        "success": True,
        "language": language
    })


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/dashboard")
@login_required
def dashboard():

    user = get_current_user()

    language = session.get("language", "en")

    return render_template(
        "dashboard.html",
        language=language,
        user_name=user["name"]
    )


# ==========================================
# ADD TRANSACTION
# ==========================================

@app.route("/api/transactions", methods=["POST"])
@login_required
def add_transaction():

    user_id = session["user_id"]

    data = request.get_json(silent=True) or {}

    transaction_type = data.get("type")
    amount = data.get("amount")
    description = data.get("description", "")

    if transaction_type not in ["income", "expense"]:

        return jsonify({
            "success": False,
            "message": "Invalid transaction type."
        }), 400

    try:

        if isinstance(amount, bool):
            raise ValueError()

        amount = float(amount)

        if not math.isfinite(amount) or amount <= 0:
            raise ValueError()

    except (TypeError, ValueError):

        return jsonify({
            "success": False,
            "message": "Please enter a valid amount."
        }), 400

    if not isinstance(description, str):
        description = ""

    description = description.strip()[:200]

    connection = get_db()

    try:

        cursor = connection.execute("""

            INSERT INTO transactions (
                user_id,
                type,
                amount,
                description
            )

            VALUES (?, ?, ?, ?)

        """, (
            user_id,
            transaction_type,
            amount,
            description
        ))

        transaction_id = cursor.lastrowid

        connection.commit()

    finally:

        connection.close()

    return jsonify({
        "success": True,
        "message": "Transaction saved successfully.",
        "transaction_id": transaction_id,
        "summary": get_transaction_summary(user_id)
    })


# ==========================================
# GET USER TRANSACTIONS
# ==========================================

@app.route("/api/transactions", methods=["GET"])
@login_required
def get_transactions():

    user_id = session["user_id"]

    connection = get_db()

    try:

        rows = connection.execute("""

            SELECT
                id,
                type,
                amount,
                description,
                created_at

            FROM transactions

            WHERE user_id = ?

            ORDER BY id DESC

        """, (user_id,)).fetchall()

    finally:

        connection.close()

    transactions = [
        {
            "id": row["id"],
            "type": row["type"],
            "amount": row["amount"],
            "description": row["description"],
            "created_at": row["created_at"]
        }
        for row in rows
    ]

    return jsonify({
        "success": True,
        "transactions": transactions,
        "summary": get_transaction_summary(user_id)
    })


# ==========================================
# GET SAVINGS GOALS
# ==========================================

@app.route("/api/savings-goals", methods=["GET"])
@login_required
def get_savings_goals():

    user_id = session["user_id"]

    connection = get_db()

    try:

        rows = connection.execute("""

            SELECT
                id,
                goal_name,
                target_amount,
                saved_amount,
                created_at

            FROM savings_goals

            WHERE user_id = ?

            ORDER BY id DESC

        """, (user_id,)).fetchall()

    finally:

        connection.close()

    goals = [
        {
            "id": row["id"],
            "goal_name": row["goal_name"],
            "target_amount": row["target_amount"],
            "saved_amount": row["saved_amount"],
            "created_at": row["created_at"]
        }
        for row in rows
    ]

    return jsonify({
        "success": True,
        "goals": goals
    })


# ==========================================
# CREATE SAVINGS GOAL
# ==========================================

@app.route("/api/savings-goals", methods=["POST"])
@login_required
def add_savings_goal():

    user_id = session["user_id"]

    data = request.get_json(silent=True) or {}

    goal_name = data.get("goal_name", "")
    target_amount = data.get("target_amount")
    saved_amount = data.get("saved_amount", 0)

    if (
        not isinstance(goal_name, str)
        or not goal_name.strip()
    ):

        return jsonify({
            "success": False,
            "message": "Please enter a goal name."
        }), 400

    goal_name = goal_name.strip()[:100]

    try:

        if (
            isinstance(target_amount, bool)
            or isinstance(saved_amount, bool)
        ):
            raise ValueError()

        target_amount = float(target_amount)
        saved_amount = float(saved_amount)

        if (
            not math.isfinite(target_amount)
            or not math.isfinite(saved_amount)
            or target_amount <= 0
            or saved_amount < 0
            or saved_amount > target_amount
        ):
            raise ValueError()

    except (TypeError, ValueError):

        return jsonify({
            "success": False,
            "message": "Please enter valid goal amounts."
        }), 400

    connection = get_db()

    try:

        cursor = connection.execute("""

            INSERT INTO savings_goals (
                user_id,
                goal_name,
                target_amount,
                saved_amount
            )

            VALUES (?, ?, ?, ?)

        """, (
            user_id,
            goal_name,
            target_amount,
            saved_amount
        ))

        goal_id = cursor.lastrowid

        connection.commit()

    finally:

        connection.close()

    return jsonify({
        "success": True,
        "message": "Savings goal saved successfully.",
        "goal_id": goal_id
    })


# ==========================================
# SARVAM AI TRANSLATION
# ==========================================

@app.route("/translate", methods=["POST"])
def translate_text():

    if not sarvam_client:

        return jsonify({
            "success": False,
            "message": "Sarvam API key is not configured."
        }), 503

    data = request.get_json(silent=True) or {}

    text = data.get("text", "")

    language = data.get(
        "language",
        session.get("language", "en")
    )

    if not isinstance(text, str) or not text.strip():

        return jsonify({
            "success": False,
            "message": "Please provide text to translate."
        }), 400

    text = text.strip()

    if len(text) > 1000:

        return jsonify({
            "success": False,
            "message": "Please keep the text under 1,000 characters."
        }), 400

    if language not in LANGUAGE_CODES:

        return jsonify({
            "success": False,
            "message": "Unsupported language."
        }), 400

    if language == "en":

        return jsonify({
            "success": True,
            "language": language,
            "translated_text": text
        })

    try:

        response = sarvam_client.text.translate(
            input=text,
            source_language_code="en-IN",
            target_language_code=LANGUAGE_CODES[language],
            model="mayura:v1",
            mode="formal"
        )

        return jsonify({
            "success": True,
            "language": language,
            "translated_text": response.translated_text
        })

    except Exception:

        app.logger.exception("Sarvam translation error")

        return jsonify({
            "success": False,
            "message": "Translation failed. Please try again."
        }), 502


# ==========================================
# SAKHI AI MENTOR
# ==========================================

SAKHI_MENTOR_PROMPT = """
You are Sakhi, a friendly and supportive everyday
financial literacy mentor.

Your purpose is to teach people about money in
simple, clear and practical language.

You can explain:

- What money is
- Income and expenses
- Saving habits
- Budgeting
- Emergency funds
- Savings goals
- Banking basics
- Digital payment safety
- Financial planning basics
- Responsible spending

LANGUAGE:

The user's selected language is provided below.

Always respond in that language.

Supported languages:

English, Tamil, Hindi, Telugu, Kannada,
Malayalam, Bengali and Marathi.

Use simple words and short sentences.

Use examples in Indian Rupees (₹).

Be encouraging, respectful and easy to understand.

SAFETY:

- Never ask for PINs, OTPs or passwords.
- Never request bank account credentials.
- Never promise financial returns.
- Do not provide personalized investment recommendations.
- Explain financial concepts for educational purposes.
- If a question is unrelated to money, politely guide
  the conversation back to everyday money learning.

Keep answers concise and beginner-friendly.
Use bullet points when they make an explanation clearer.
"""


@app.route("/api/mentor-chat", methods=["POST"])
@login_required
def mentor_chat():

    if not sarvam_client:

        return jsonify({
            "success": False,
            "message": "The Sakhi AI service is not configured. Please check your Sarvam API key."
        }), 503

    data = request.get_json(silent=True) or {}

    message = data.get("message", "")

    language = data.get(
        "language",
        session.get("language", "en")
    )

    history = data.get("history", [])

    if not isinstance(message, str) or not message.strip():

        return jsonify({
            "success": False,
            "message": "Please enter a question."
        }), 400

    message = message.strip()

    if len(message) > 1000:

        return jsonify({
            "success": False,
            "message": "Please keep your question under 1,000 characters."
        }), 400

    if language not in LANGUAGE_CODES:

        return jsonify({
            "success": False,
            "message": "Unsupported language."
        }), 400

    if not isinstance(history, list):
        history = []

    messages = [
        {
            "role": "system",
            "content": (
                SAKHI_MENTOR_PROMPT
                + "\n\nSelected response language: "
                + LANGUAGE_NAMES[language]
            )
        }
    ]

    # Keep only the latest eight conversation messages.

    for item in history[-8:]:

        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if (
            role in ["user", "assistant"]
            and isinstance(content, str)
            and content.strip()
        ):

            messages.append({
                "role": role,
                "content": content.strip()[:1000]
            })

    messages.append({
        "role": "user",
        "content": message
    })

    try:

        response = sarvam_client.chat.completions_v2(
            model="sarvam-105b-conversations",
            messages=messages,
            temperature=0.5,
            max_tokens=500
        )

        answer = response.choices[0].message.content

        if not answer or not answer.strip():
            raise ValueError("Empty mentor response.")

        return jsonify({
            "success": True,
            "reply": answer.strip(),
            "language": language
        })

    except Exception:

        app.logger.exception("Sakhi AI Mentor error")

        return jsonify({
            "success": False,
            "message": "The Sakhi mentor could not respond right now. Please try again."
        }), 502


# ==========================================
# SAKHI MULTILINGUAL NLP PROMPT
# ==========================================

SAKHI_NLP_PROMPT = """
You are Sakhi, a multilingual natural-language
understanding assistant for everyday personal money records.

Understand these eight languages:

English, Tamil, Hindi, Telugu, Kannada,
Malayalam, Bengali and Marathi.

Understand:

- Native scripts.
- Romanized Indian languages.
- Regional slang and dialects.
- Informal grammar.
- Mixed-language sentences.
- Common Indian currency expressions.

Tamil currency examples:
ரூபாய், ரூவா, ரூபா, roobai, roova, rooba.

Hindi currency examples:
रुपया, रुपये, rupaya, rupaye.

Telugu:
రూపాయి, రూపాయలు.

Kannada:
ರೂಪಾಯಿ, ರೂಪಾಯಿಗಳು.

Malayalam:
രൂപ, രൂപാ, രൂപകൾ.

Bengali:
টাকা.

Marathi:
रुपया, रुपये.

IDENTIFY ONLY COMPLETED TRANSACTIONS.

INCOME:
Money actually received.

EXPENSE:
Money actually spent or paid.

Do not classify questions, future plans, intentions,
or statements about money currently owned as transactions.

Examples:

"I spent 200 on groceries."

"நான் மளிகைப் பொருட்களுக்கு 200 ரூபாய் செலவு செய்தேன்."

"நான் 500 ரூபாய் சம்பளம் வாங்கினேன்."

Extract the actual amount.

Understand amounts written as digits or words.

Do not invent missing details.

DESCRIPTION LANGUAGE:

Return the description in the selected language.

If selected language is Tamil, return the description in Tamil.

If selected language is Hindi, return the description in Hindi.

Follow the same rule for all supported languages.

If the description cannot be understood,
return an empty string.

If transaction type is uncertain, return null.

If amount is uncertain, return null.

Return ONLY valid JSON.

Example:

{
    "type": "expense",
    "amount": 200,
    "description": "மளிகைப் பொருட்கள்"
}

Allowed type: income, expense, or null.

Amount: positive number or null.

Description: short string.

Never save transactions yourself.

Never return explanations or Markdown.
"""


# ==========================================
# MULTILINGUAL NLP INTERPRETATION
# ==========================================

@app.route("/api/interpret-transaction", methods=["POST"])
@login_required
def interpret_transaction():

    if not sarvam_client:

        return jsonify({
            "success": False,
            "message": "Sarvam API key is not configured."
        }), 503

    data = request.get_json(silent=True) or {}

    transcript = data.get("text", "")

    language = data.get(
        "language",
        session.get("language", "en")
    )

    if not isinstance(transcript, str) or not transcript.strip():

        return jsonify({
            "success": False,
            "message": "Please provide a voice transcript."
        }), 400

    transcript = transcript.strip()

    if len(transcript) > 1000:

        return jsonify({
            "success": False,
            "message": "Please keep your voice entry under 1,000 characters."
        }), 400

    if language not in LANGUAGE_CODES:

        return jsonify({
            "success": False,
            "message": "Unsupported language."
        }), 400

    try:

        response = sarvam_client.chat.completions_v2(
            model="sarvam-105b-conversations",
            messages=[
                {
                    "role": "system",
                    "content": (
                        SAKHI_NLP_PROMPT
                        + "\n\nSelected output language: "
                        + LANGUAGE_NAMES[language]
                    )
                },
                {
                    "role": "user",
                    "content": (
                        "Selected language: "
                        + LANGUAGE_NAMES[language]
                        + "\n\nRecognized speech:\n"
                        + transcript
                    )
                }
            ],
            response_format={
                "type": "json_object"
            },
            temperature=0.1,
            max_tokens=250
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("Empty AI response.")

        result = json.loads(content)

        if not isinstance(result, dict):
            raise ValueError("Invalid AI response.")

        transaction_type = result.get("type")
        amount = result.get("amount")
        description = result.get("description", "")

        if transaction_type not in [
            "income",
            "expense",
            None
        ]:
            transaction_type = None

        try:

            if isinstance(amount, bool):
                raise ValueError()

            amount = (
                float(amount)
                if amount is not None
                else None
            )

            if amount is not None:

                if (
                    not math.isfinite(amount)
                    or amount <= 0
                ):
                    amount = None

        except (TypeError, ValueError):

            amount = None

        if not isinstance(description, str):
            description = ""

        description = description.strip()[:200]

        return jsonify({
            "success": True,
            "original": transcript,
            "language": language,
            "type": transaction_type,
            "amount": amount,
            "description": description
        })

    except Exception:

        app.logger.exception("Sakhi multilingual NLP error")

        return jsonify({
            "success": False,
            "message": (
                "Unable to understand the sentence. "
                "Please try again or enter the details manually."
            )
        }), 502


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(debug=True)
