import os
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "freshcart.db")

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "task#1", "templates")
)
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = True


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row

    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin','manager','cashier'))
        );

        CREATE TABLE IF NOT EXISTS staff (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            job_title TEXT NOT NULL,
            department TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            status TEXT NOT NULL
        );
    """)

    # Add session_version to existing databases
    columns = [
        row["name"]
        for row in db.execute("PRAGMA table_info(users)").fetchall()
    ]

    if "session_version" not in columns:
        db.execute(
            "ALTER TABLE users ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0"
        )

    users = [
        ("admin", "AdminDemo123!", "admin"),
        ("manager", "ManagerDemo123!", "manager"),
        ("cashier", "CashierDemo123!", "cashier"),
    ]

    for username, password, role in users:
        existing = db.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()

        if existing is None:
            db.execute(
                """INSERT INTO users
                (username, password_hash, role, session_version)
                VALUES (?, ?, ?, 0)""",
                (username, generate_password_hash(password), role)
            )

    if db.execute("SELECT COUNT(*) FROM staff").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO staff (name, job_title, department) VALUES (?, ?, ?)",
            [
                ("Sample Person A", "Store Manager", "Management"),
                ("Sample Person B", "Cashier", "Checkout"),
                ("Sample Person C", "Stock Assistant", "Inventory"),
            ]
        )

    if db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO orders (item, quantity, status) VALUES (?, ?, ?)",
            [
                ("Apples (sample)", 12, "Pending"),
                ("Milk (sample)", 6, "Processing"),
                ("Bread (sample)", 10, "Completed"),
            ]
        )

    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        saved_version = session.get("session_version")

        if user_id is None or saved_version is None:
            session.clear()
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))

        user = get_db().execute(
            "SELECT session_version FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None or user["session_version"] != saved_version:
            session.clear()
            flash("Your session has expired. Please log in again.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


def roles_required(*allowed_roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if session.get("role") not in allowed_roles:
                return render_template("403.html"), 403

            return view(*args, **kwargs)

        return wrapped

    return decorator


@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = get_db().execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["session_version"] = user["session_version"]

            return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


@app.route("/staff")
@roles_required("admin", "manager")
def staff():
    rows = get_db().execute(
        "SELECT * FROM staff ORDER BY id"
    ).fetchall()

    return render_template("staff.html", staff=rows)


@app.route("/staff/add", methods=["POST"])
@roles_required("admin")
def add_staff():
    name = request.form.get("name", "").strip()
    job_title = request.form.get("job_title", "").strip()
    department = request.form.get("department", "").strip()

    if not all([name, job_title, department]):
        flash("Please complete all staff fields.", "warning")
    else:
        get_db().execute(
            """INSERT INTO staff (name, job_title, department)
            VALUES (?, ?, ?)""",
            (name, job_title, department)
        )
        get_db().commit()
        flash("Sample staff record added.", "success")

    return redirect(url_for("staff"))


@app.route("/orders")
@login_required
def orders():
    rows = get_db().execute(
        "SELECT * FROM orders ORDER BY id"
    ).fetchall()

    return render_template("orders.html", orders=rows)


@app.route("/orders/<int:order_id>/status", methods=["POST"])
@roles_required("admin", "manager")
def update_order(order_id):
    status = request.form.get("status", "")
    allowed_statuses = {"Pending", "Processing", "Completed"}

    if status not in allowed_statuses:
        flash("Invalid order status.", "warning")
    else:
        result = get_db().execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order_id)
        )
        get_db().commit()

        if result.rowcount == 0:
            return "Order not found", 404

        flash("Order status updated.", "success")

    return redirect(url_for("orders"))


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    user_id = session.get("user_id")

    # Revoke all existing sessions for this user
    get_db().execute(
        """UPDATE users
        SET session_version = session_version + 1
        WHERE id = ?""",
        (user_id,)
    )
    get_db().commit()

    session.clear()

    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.errorhandler(403)
def forbidden(error):
    return render_template("403.html"), 403


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
