import logging
import os
import re
from functools import wraps

import mysql.connector
from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["FLASK_SECRET_KEY"]


# Set MYSQL_PASSWORD here for local use, or provide it as an environment variable.
DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "741878"),
    "database": os.environ["MYSQL_DATABASE"],
}

def get_db_connection():
    """Create one MySQL connection for the current Flask request."""
    if "db_connection" not in g:
        g.db_connection = mysql.connector.connect(**DB_CONFIG)
    return g.db_connection


@app.teardown_appcontext
def close_db_connection(_exception=None):
    """Close the request's database connection, if one was opened."""
    connection = g.pop("db_connection", None)
    if connection is not None and connection.is_connected():
        connection.close()


def login_required(view):
    """Redirect visitors who do not have a signed-in session."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return view(**kwargs)

    return wrapped_view


def role_required(role):
    """Keep each dashboard restricted to its matching account role."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped_view(**kwargs):
            if session.get("role") != role:
                return redirect(url_for("dashboard"))
            return view(**kwargs)

        return wrapped_view

    return decorator


def valid_registration(username, email, password):
    """Apply server-side checks; browser validation is only a convenience."""
    if not 3 <= len(username) <= 100:
        return "Username must be between 3 and 100 characters."
    if len(email) > 150 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Enter a valid email address (maximum 150 characters)."
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    return None


@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Enter both your username and password.", "error")
            return render_template("login.html")

        cursor = None
        try:
            cursor = get_db_connection().cursor(dictionary=True)
            cursor.execute(
                "SELECT id, username, password, role FROM users WHERE username = %s",
                (username,),
            )
            user = cursor.fetchone()
        except Error:
            app.logger.exception("Database error while looking up a user.")
            flash("Unable to log in right now. Please try again later.", "error")
            return render_template("login.html"), 503
        finally:
            if cursor is not None:
                cursor.close()

        if user is None or not check_password_hash(user["password"], password):
            flash("Invalid username or password.", "error")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        validation_error = valid_registration(username, email, password)
        if validation_error:
            flash(validation_error, "error")
            return render_template("register.html")

        cursor = None
        try:
            connection = get_db_connection()
            cursor = connection.cursor()
            cursor.execute(
                "SELECT id FROM users WHERE username = %s OR email = %s",
                (username, email),
            )
            if cursor.fetchone() is not None:
                flash("That username or email address is already registered.", "error")
                return render_template("register.html")

            cursor.execute(
                """
                INSERT INTO users (username, email, password, role)
                VALUES (%s, %s, %s, %s)
                """,
                (username, email, generate_password_hash(password), "user"),
            )
            connection.commit()
        except mysql.connector.IntegrityError:
            # Unique constraints also protect against two registrations arriving together.
            flash("That username or email address is already registered.", "error")
            return render_template("register.html")
        except Error:
            app.logger.exception("Database error while registering a user.")
            flash("Unable to register right now. Please try again later.", "error")
            return render_template("register.html"), 503
        finally:
            if cursor is not None:
                cursor.close()

        flash("Registration successful. You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("user_dashboard"))


@app.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():
    return render_template("dashboard.html", dashboard_title="Admin Dashboard")


@app.route("/user/dashboard")
@role_required("user")
def user_dashboard():
    return render_template("dashboard.html", dashboard_title="User Dashboard")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
