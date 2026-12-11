
import os
import re
import sqlite3
import secrets
from datetime import datetime, timedelta, timezone

from flask import (
    Flask,
    render_template,
    request,
    session,
    redirect,
    url_for
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# =================================
# APP CONFIGURATION
# =================================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "WAVY_SECRET_KEY",
    "change-this-secret-key-before-deployment"
)

DATABASE = os.path.join(app.root_path, "database.db")


# =================================
# PASSWORD RESET TOKEN GENERATOR
# =================================

def generate_reset_token():

    token = secrets.token_urlsafe(32)
    token_hash = generate_password_hash(token)

    return token, token_hash


# =================================
# PASSWORD VALIDATION
# =================================

def validate_password(password):

    password_rules = [
        len(password) >= 8,
        re.search(r"[A-Z]", password),
        re.search(r"[a-z]", password),
        re.search(r"[0-9]", password),
        re.search(r"[^A-Za-z0-9\s]", password)
    ]

    return all(password_rules)


# =================================
# DATABASE CONNECTION
# =================================

def get_db_connection():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():

    connection = get_db_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fullname TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        connection.commit()

    finally:

        connection.close()


# =================================
# HOME / REGISTRATION PAGE
# =================================

@app.route("/")
def home():

    return render_template("index.html")


# =================================
# USER REGISTRATION
# =================================

@app.route("/register", methods=["POST"])
def register():

    fullname = request.form.get("fullname", "").strip()
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    # Full name validation

    if not fullname or not re.fullmatch(
        r"[^\W\d_]+(?:[ '-][^\W\d_]+)*",
        fullname,
        flags=re.UNICODE
    ):

        return "Invalid full name.", 400

    # Username validation

    if not re.fullmatch(r"[A-Za-z0-9_.]{3,20}", username):

        return "Invalid username.", 400

    if (
        username.startswith(".")
        or username.endswith(".")
        or ".." in username
    ):

        return "Invalid username format.", 400

    # Email validation

    email_pattern = (
        r"^[^\s@]+@[A-Za-z0-9]"
        r"(?:[A-Za-z0-9-]*[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$"
    )

    if not re.fullmatch(email_pattern, email):

        return "Invalid email address.", 400

    # Password validation

    if not validate_password(password):

        return "Password does not meet security requirements.", 400

    # Hash password

    password_hash = generate_password_hash(password)

    connection = get_db_connection()

    try:

        connection.execute("""
            INSERT INTO users (
                fullname,
                username,
                email,
                password_hash
            )
            VALUES (?, ?, ?, ?)
        """, (
            fullname,
            username,
            email,
            password_hash
        ))

        connection.commit()

    except sqlite3.IntegrityError:

        return "This username or email is already registered.", 409

    finally:

        connection.close()

    return render_template("success.html")


# =================================
# LOGIN AUTHENTICATION
# =================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:

            return render_template(
                "login.html",
                login_error="Enter your email and password."
            )

        connection = get_db_connection()

        try:

            user = connection.execute("""
                SELECT *
                FROM users
                WHERE email = ?
            """, (email,)).fetchone()

        finally:

            connection.close()

        # Verify email and password

        if user and check_password_hash(
            user["password_hash"],
            password
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]

            return render_template(
                "login.html",
                login_success=True,
                username=user["username"]
            )

        return render_template(
            "login.html",
            login_error="Invalid email or password."
        )

    return render_template("login.html")


# =================================
# LOGOUT
# =================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# =================================
# FORGOT PASSWORD
# =================================

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        connection = get_db_connection()

        try:

            user = connection.execute(
                "SELECT id FROM users WHERE email = ?",
                (email,)
            ).fetchone()

            if user:

                token, token_hash = generate_reset_token()

                expires_at = (
                    datetime.now(timezone.utc)
                    + timedelta(minutes=30)
                ).isoformat()

                # Remove previous reset requests

                connection.execute(
                    "DELETE FROM password_resets WHERE user_id = ?",
                    (user["id"],)
                )

                # Save new token hash

                connection.execute("""
                    INSERT INTO password_resets (
                        user_id,
                        token_hash,
                        expires_at
                    )
                    VALUES (?, ?, ?)
                """, (
                    user["id"],
                    token_hash,
                    expires_at
                ))

                connection.commit()

                # Generate reset link

                reset_link = url_for(
                    "reset_password",
                    token=token,
                    _external=True
                )

                print("\nWAVY PASSWORD RESET LINK:")
                print(reset_link)
                print("Link expires in 30 minutes.\n")

        finally:

            connection.close()

        return render_template(
            "forget password.html",
            message="If your account exists, a reset link has been generated."
        )

    return render_template("forget password.html")


# =================================
# RESET PASSWORD
# =================================

@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    connection = get_db_connection()

    try:

        # Find unused reset tokens

        reset_records = connection.execute("""
            SELECT *
            FROM password_resets
            WHERE used = 0
        """).fetchall()

        valid_record = None

        # Verify token hash

        for record in reset_records:

            if check_password_hash(record["token_hash"], token):

                valid_record = record
                break

        if not valid_record:

            return "Invalid or already used reset link.", 400

        # Check expiry

        expires_at = datetime.fromisoformat(
            valid_record["expires_at"]
        )

        if datetime.now(timezone.utc) >= expires_at:

            return "This reset link has expired.", 400

        # Process password form

        if request.method == "POST":

            password = request.form.get("password", "")

            confirm_password = request.form.get(
                "confirm_password",
                ""
            )

            # Check matching passwords

            if password != confirm_password:

                return render_template(
                    "reset password.html",
                    error_message="Passwords do not match."
                ), 400

            # Validate new password

            if not validate_password(password):

                return render_template(
                    "reset password.html",
                    error_message=(
                        "Please complete all password requirements."
                    )
                ), 400

            # Hash new password

            new_password_hash = generate_password_hash(password)

            # Update user password

            connection.execute("""
                UPDATE users
                SET password_hash = ?
                WHERE id = ?
            """, (
                new_password_hash,
                valid_record["user_id"]
            ))

            # Mark reset token as used

            connection.execute("""
                UPDATE password_resets
                SET used = 1
                WHERE id = ?
            """, (valid_record["id"],))

            connection.commit()

            return render_template("reset success.html")

        # Display reset password form

        return render_template("reset password.html")

    finally:

        connection.close()


# =================================
# RUN APPLICATION
# =================================

if __name__ == "__main__":

    initialize_database()

    app.run(debug=True)
