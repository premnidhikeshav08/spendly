import pytest
from werkzeug.security import check_password_hash

import database.db as db


def user_count():
    conn = db.get_db()
    try:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        conn.close()


def register(client, name="Asha Rao", email="asha@example.com",
             password="secret123", confirm_password=None, **kwargs):
    if confirm_password is None:
        confirm_password = password
    return client.post(
        "/register",
        data={
            "name": name,
            "email": email,
            "password": password,
            "confirm_password": confirm_password,
        },
        **kwargs,
    )


def test_get_register_shows_form(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert b"<form" in response.data
    assert b'name="email"' in response.data
    assert b'name="confirm_password"' in response.data


def test_valid_registration_creates_user_and_redirects(client):
    response = register(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    user = db.get_user_by_email("asha@example.com")
    assert user is not None
    assert user["name"] == "Asha Rao"
    assert user["password_hash"] != "secret123"
    assert check_password_hash(user["password_hash"], "secret123")


def test_email_is_trimmed_and_lowercased(client):
    register(client, email="  New@Example.COM ")
    assert db.get_user_by_email("new@example.com") is not None


def test_login_page_shows_success_message_after_register(client):
    response = register(client, follow_redirects=True)
    assert response.status_code == 200
    assert "Account created" in response.get_data(as_text=True)


def test_duplicate_email_is_rejected(client):
    before = user_count()
    response = register(client, email="demo@spendly.com")
    assert response.status_code == 200
    assert "An account with this email already exists." in response.get_data(as_text=True)
    assert user_count() == before


@pytest.mark.parametrize(
    "fields, message",
    [
        ({"password": "short"}, "Password must be at least 8 characters."),
        ({"email": "foo"}, "Please enter a valid email address."),
        ({"email": "foo@bar"}, "Please enter a valid email address."),
        ({"name": "   "}, "Please enter your name."),
    ],
)
def test_invalid_input_is_rejected(client, fields, message):
    before = user_count()
    response = register(client, **fields)
    assert response.status_code == 200
    assert message in response.get_data(as_text=True)
    assert user_count() == before


def test_mismatched_passwords_are_rejected(client):
    before = user_count()
    response = register(client, password="secret123", confirm_password="secret124")
    assert response.status_code == 200
    assert "Passwords do not match." in response.get_data(as_text=True)
    assert user_count() == before


def test_form_is_refilled_after_error_without_passwords(client):
    response = register(client, password="longsecret1", confirm_password="longsecret2")
    html = response.get_data(as_text=True)
    assert 'value="Asha Rao"' in html
    assert 'value="asha@example.com"' in html
    assert "longsecret1" not in html
    assert "longsecret2" not in html
