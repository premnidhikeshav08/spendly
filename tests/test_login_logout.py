import pytest

import database.db as db

LOGIN_ERROR = "Invalid email or password."


def login(client, email="demo@spendly.com", password="demo123", **kwargs):
    return client.post(
        "/login", data={"email": email, "password": password}, **kwargs
    )


def register(client, email="asha@example.com", password="secret123"):
    return client.post(
        "/register",
        data={
            "name": "Asha Rao",
            "email": email,
            "password": password,
            "confirm_password": password,
        },
    )


def session_data(client):
    with client.session_transaction() as current_session:
        return dict(current_session)


def test_valid_login_starts_session_and_redirects(client):
    response = login(client)
    assert response.status_code == 302
    assert response.headers["Location"] == "/"

    user = db.get_user_by_email("demo@spendly.com")
    assert session_data(client) == {"user_id": user["id"], "user_name": "Demo User"}


def test_newly_registered_user_can_log_in(client):
    register(client)
    assert login(client, "asha@example.com", "secret123").status_code == 302
    assert session_data(client)["user_name"] == "Asha Rao"


def test_email_is_trimmed_and_lowercased(client):
    assert login(client, email="  Demo@Spendly.COM ").status_code == 302
    assert "user_id" in session_data(client)


@pytest.mark.parametrize(
    "email, password",
    [
        ("demo@spendly.com", "wrong-password"),
        ("nobody@example.com", "demo123"),
        ("", "demo123"),
        ("demo@spendly.com", ""),
        ("", ""),
        ("demo@spendly.com", " demo123 "),
    ],
)
def test_bad_credentials_are_rejected(client, email, password):
    response = login(client, email, password)
    assert response.status_code == 200
    assert LOGIN_ERROR in response.get_data(as_text=True)
    assert "user_id" not in session_data(client)


def test_missing_form_fields_are_rejected(client):
    response = client.post("/login", data={})
    assert response.status_code == 200
    assert LOGIN_ERROR in response.get_data(as_text=True)


def test_email_is_refilled_after_error_without_password(client):
    html = login(client, password="wrong-password").get_data(as_text=True)
    assert 'value="demo@spendly.com"' in html
    assert "wrong-password" not in html


def test_pages_when_signed_out(client):
    html = client.get("/").get_data(as_text=True)
    assert "Sign in" in html
    assert "Get started" in html
    assert "Sign out" not in html
    assert html.count("Create free account") == 2
    assert 'id="open-modal"' in html


def test_pages_when_signed_in(client):
    login(client)
    html = client.get("/").get_data(as_text=True)
    assert "Demo User" in html
    assert "Sign out" in html
    assert "Sign in" not in html
    assert "Get started" not in html
    assert "Create free account" not in html
    assert 'id="open-modal"' in html


def test_session_lasts_across_requests(client):
    login(client)
    for path in ("/", "/terms", "/privacy", "/"):
        assert "Sign out" in client.get(path).get_data(as_text=True)


@pytest.mark.parametrize("path", ["/login", "/register"])
def test_signed_in_user_is_redirected_from_auth_pages(client, path):
    login(client)
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_signed_in_user_cannot_register(client):
    login(client)
    response = register(client)
    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    assert db.get_user_by_email("asha@example.com") is None


def test_logout_clears_session_and_shows_message(client):
    login(client)
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
    assert "user_id" not in session_data(client)
    assert "user_name" not in session_data(client)

    html = client.get("/login").get_data(as_text=True)
    assert "You have been signed out." in html
    assert "Get started" in html
    assert "Sign out" not in html


def test_logout_when_signed_out_redirects_to_login(client):
    response = client.get("/logout")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_later_steps_are_still_stubs(client):
    login(client)
    assert "coming in Step 4" in client.get("/profile").get_data(as_text=True)
    assert "coming in Step 7" in client.get("/expenses/add").get_data(as_text=True)
    assert "coming in Step 8" in client.get("/expenses/1/edit").get_data(as_text=True)
    assert "coming in Step 9" in client.get("/expenses/1/delete").get_data(as_text=True)
