import re
from pathlib import Path

import pytest

import database.db as db
from app import format_inr, format_member_since, format_short_date, get_initials

ROOT = Path(__file__).resolve().parent.parent


def login(client, email="demo@spendly.com", password="demo123", **kwargs):
    return client.post(
        "/login", data={"email": email, "password": password}, **kwargs
    )


def register_and_login(client, name="Prem Nidhi Keshav", email="prem@example.com"):
    client.post(
        "/register",
        data={
            "name": name,
            "email": email,
            "password": "secret123",
            "confirm_password": "secret123",
        },
    )
    return login(client, email, "secret123")


def add_expense(user_id, amount, category, date, description="Test expense"):
    conn = db.get_db()
    conn.execute(
        "INSERT INTO expenses (user_id, amount, category, date, description)"
        " VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, category, date, description),
    )
    conn.commit()
    conn.close()


def get_stats(html):
    return re.findall(r'<p class="stat-value">(.*?)</p>', html)


@pytest.fixture
def new_user_id(client):
    register_and_login(client)
    return db.get_user_by_email("prem@example.com")["id"]


@pytest.fixture
def profile_html(client):
    login(client)
    response = client.get("/profile")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_signed_out_user_is_redirected_to_login(client):
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_page_is_no_longer_a_stub(profile_html):
    assert "coming in Step 4" not in profile_html


def test_user_info_card(profile_html):
    assert '<h1 class="profile-name">Demo User</h1>' in profile_html
    assert "demo@spendly.com" in profile_html
    assert "Member since" in profile_html


def test_summary_stats(profile_html):
    values = re.findall(r'<p class="stat-value">(.*?)</p>', profile_html)
    assert values == ["₹5,500.00", "8", "Shopping"]


def test_transaction_history(profile_html):
    body = profile_html.split("<tbody>")[1].split("</tbody>")[0]
    assert body.count("<tr>") >= 3
    assert "badge-food" in body


def test_category_breakdown(profile_html):
    assert profile_html.count("<progress") >= 3


def test_figures_add_up(profile_html):
    body = profile_html.split("<tbody>")[1].split("</tbody>")[0]
    breakdown = profile_html.split("Category breakdown")[1]
    for section in (body, breakdown):
        amounts = re.findall(r"₹([\d,.]+)", section)
        assert sum(float(a.replace(",", "")) for a in amounts) == 5500


def test_navbar_shows_signed_in_state(profile_html):
    assert '<a href="/profile" class="nav-user">Demo User</a>' in profile_html
    assert "Sign out" in profile_html
    assert "Get started" not in profile_html


def test_no_inline_styles_or_dollar_amounts(profile_html):
    assert "style=" not in profile_html
    assert "$" not in profile_html


@pytest.mark.parametrize(
    "path", ["templates/profile.html", "static/css/profile.css"]
)
def test_no_hardcoded_hex_colours(path):
    source = (ROOT / path).read_text(encoding="utf-8")
    assert re.search(r"#[0-9a-fA-F]{3,8}\b", source) is None


def test_every_badge_has_a_style(profile_html):
    css = (ROOT / "static/css/profile.css").read_text(encoding="utf-8")
    for badge in set(re.findall(r"badge-[a-z]+", profile_html)):
        assert f".{badge} " in css


def test_signing_in_opens_the_profile(client):
    response = login(client, follow_redirects=True)
    assert response.request.path == "/profile"
    assert response.status_code == 200


def test_profile_shows_the_account_that_signed_in(client):
    register_and_login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert '<h1 class="profile-name">Prem Nidhi Keshav</h1>' in html
    assert "prem@example.com" in html
    assert ">PK</div>" in html
    created_at = db.get_user_by_email("prem@example.com")["created_at"]
    assert f"Member since {format_member_since(created_at)}" in html
    assert "Demo User" not in html
    assert "demo@spendly.com" not in html


def test_switching_accounts_switches_the_profile(client):
    login(client)
    client.get("/logout")
    register_and_login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert "Prem Nidhi Keshav" in html
    assert "Demo User" not in html


def test_user_id_in_the_url_is_ignored(client):
    register_and_login(client)
    html = client.get("/profile?user_id=1").get_data(as_text=True)
    assert "Prem Nidhi Keshav" in html
    assert "Demo User" not in html


def test_deleted_user_is_signed_out_without_a_redirect_loop(client):
    register_and_login(client)
    conn = db.get_db()
    conn.execute("DELETE FROM users WHERE email = ?", ("prem@example.com",))
    conn.commit()
    conn.close()

    response = client.get("/profile")
    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
    with client.session_transaction() as current_session:
        assert not current_session
    assert client.get("/login").status_code == 200


def test_password_hash_is_never_exposed(client, profile_html):
    user = db.get_user_by_email("demo@spendly.com")
    assert user["password_hash"] not in profile_html
    assert "password_hash" not in db.get_user_by_id(user["id"]).keys()


def test_get_user_by_id_returns_none_for_unknown_id(client):
    assert db.get_user_by_id(9999) is None


def test_name_is_escaped(client):
    register_and_login(client, name="<b>Test</b>")
    html = client.get("/profile").get_data(as_text=True)
    assert "<b>Test</b>" not in html
    assert "&lt;b&gt;Test&lt;/b&gt;" in html


def test_sample_data_note_is_gone(profile_html):
    assert "Sample data" not in profile_html


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Prem Nidhi Keshav", "PK"),
        ("Asha", "A"),
        ("asha rao", "AR"),
        ("  Asha   Rao  ", "AR"),
    ],
)
def test_get_initials(name, expected):
    assert get_initials(name) == expected


def test_format_member_since():
    assert format_member_since("2026-12-22 13:54:06") == "December 2026"


def test_user_without_expenses_sees_empty_state(client, new_user_id):
    html = client.get("/profile").get_data(as_text=True)
    assert get_stats(html) == ["₹0.00", "0", "—"]
    assert html.count("No expenses yet.") == 2
    assert "<table" not in html
    assert "<progress" not in html


def test_users_see_only_their_own_expenses(client, new_user_id):
    add_expense(new_user_id, 300, "Food", "2026-12-01", "Masala dosa")
    add_expense(new_user_id, 150.5, "Transport", "2026-12-02", "Metro card")

    html = client.get("/profile").get_data(as_text=True)
    assert get_stats(html) == ["₹450.50", "2", "Food"]
    assert "Masala dosa" in html
    assert "Metro card" in html
    assert "New shirt" not in html
    assert "Shopping" not in html
    assert html.count("<progress") == 2

    client.get("/logout")
    login(client)
    html = client.get("/profile").get_data(as_text=True)
    assert get_stats(html) == ["₹5,500.00", "8", "Shopping"]
    assert "Masala dosa" not in html


def test_new_expense_appears_on_refresh(client, new_user_id):
    assert "No expenses yet." in client.get("/profile").get_data(as_text=True)
    add_expense(new_user_id, 999, "Health", "2026-12-05", "Dentist")
    html = client.get("/profile").get_data(as_text=True)
    assert "No expenses yet." not in html
    assert get_stats(html) == ["₹999.00", "1", "Health"]
    assert "Dentist" in html
    assert "05 Dec 2026" in html


def test_expenses_are_listed_newest_first(client, new_user_id):
    add_expense(new_user_id, 10, "Food", "2026-12-02", "Second")
    add_expense(new_user_id, 10, "Food", "2026-11-30", "Oldest")
    add_expense(new_user_id, 10, "Food", "2026-12-02", "Third")
    rows = db.get_expenses_by_user(new_user_id)
    assert [row["description"] for row in rows] == ["Third", "Second", "Oldest"]


def test_top_category_tie_is_alphabetical(client, new_user_id):
    add_expense(new_user_id, 100, "Transport", "2026-12-01")
    add_expense(new_user_id, 100, "Bills", "2026-12-02")
    html = client.get("/profile").get_data(as_text=True)
    assert get_stats(html)[2] == "Bills"


def test_missing_description_shows_a_dash(client, new_user_id):
    add_expense(new_user_id, 100, "Food", "2026-12-01", None)
    html = client.get("/profile").get_data(as_text=True)
    assert "<td>—</td>" in html


def test_description_is_escaped(client, new_user_id):
    add_expense(new_user_id, 100, "Food", "2026-12-01", "<script>x</script>")
    html = client.get("/profile").get_data(as_text=True)
    assert "<script>x" not in html
    assert "&lt;script&gt;x" in html


@pytest.mark.parametrize(
    "amount, expected",
    [
        (0, "₹0.00"),
        (500, "₹500.00"),
        (5500, "₹5,500.00"),
        (100000, "₹1,00,000.00"),
        (123456.5, "₹1,23,456.50"),
        (12345678, "₹1,23,45,678.00"),
    ],
)
def test_format_inr(amount, expected):
    assert format_inr(amount) == expected


def test_format_short_date():
    assert format_short_date("2026-04-01") == "01 Apr 2026"
