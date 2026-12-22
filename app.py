import os
import re
import sqlite3
from datetime import date

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import (
    create_user,
    get_category_totals,
    get_db,
    get_expenses_by_user,
    get_user_by_email,
    get_user_by_id,
    init_db,
    seed_db,
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

def validate_registration(name, email, password, confirm_password):
    if not name:
        return "Please enter your name."
    local, at, domain = email.partition("@")
    if not local or not at or "." not in domain:
        return "Please enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if password != confirm_password:
        return "Passwords do not match."
    return None


def authenticate(email, password):
    user = get_user_by_email(email)
    if user is not None and check_password_hash(user["password_hash"], password):
        return user
    return None


def get_initials(name):
    words = name.split()
    initials = [word[0] for word in words[:1] + words[1:][-1:]]
    return "".join(initials).upper()


def format_member_since(created_at):
    return date.fromisoformat(created_at[:10]).strftime("%B %Y")


def build_stats(transactions, categories):
    return {
        "total_spent": sum(row["total"] for row in categories),
        "transaction_count": len(transactions),
        "top_category": categories[0]["category"] if categories else "—",
    }


@app.template_filter("inr")
def format_inr(amount):
    # Indian grouping: the last three digits, then pairs (1,23,456.50).
    grouped = re.sub(r"(?<=\d)(?=(?:\d\d)*\d{3}\.)", ",", f"{amount:.2f}")
    return f"₹{grouped}"


@app.template_filter("short_date")
def format_short_date(value):
    return date.fromisoformat(value).strftime("%d %b %Y")


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    error = validate_registration(name, email, password, confirm_password)
    if error is None and get_user_by_email(email) is not None:
        error = "An account with this email already exists."

    if error is None:
        try:
            create_user(name, email, password)
        except sqlite3.IntegrityError:
            error = "An account with this email already exists."

    if error:
        return render_template("register.html", error=error, name=name, email=email)

    flash("Account created — please sign in.", "success")
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = authenticate(email, password)
    if user is None:
        return render_template(
            "login.html", error="Invalid email or password.", email=email
        )

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/logout")
def logout():
    # Flashed messages live in the session, so clear it before flashing.
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    account = get_user_by_id(session["user_id"])
    if account is None:
        # Clear first, or /login would redirect straight back here.
        session.clear()
        return redirect(url_for("login"))

    user = {
        "name": account["name"],
        "initials": get_initials(account["name"]),
        "email": account["email"],
        "member_since": format_member_since(account["created_at"]),
    }
    transactions = get_expenses_by_user(account["id"])
    categories = get_category_totals(account["id"])
    return render_template(
        "profile.html",
        user=user,
        stats=build_stats(transactions, categories),
        transactions=transactions,
        categories=categories,
    )


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


with app.app_context():
    init_db()
    seed_db()


if __name__ == "__main__":
    app.run(debug=True, port=5001)
