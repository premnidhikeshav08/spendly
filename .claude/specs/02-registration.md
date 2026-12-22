# Spec: Registration

## Overview
This step turns the existing registration form into a working sign-up flow.
`GET /register` already renders `register.html`, but nothing handles the
submitted form. This step adds `POST /register`: it validates the name, email,
password and a matching "Confirm password" field, hashes the password with werkzeug, inserts a new row into the
`users` table, and redirects the new user to the login page with a success
message. Registration comes first in the auth roadmap because login (Step 3)
and profile (Step 4) need real user accounts to exist. Logging the user in
automatically, and session handling in general, are **out of scope** here and
belong to Step 3.

## Depends on
- **Step 1 — Database setup**: the `users` table, `get_db()` with
  `PRAGMA foreign_keys = ON`, and `init_db()` / `seed_db()` running at startup.

## Routes
- `GET /register` — renders the registration form (exists; unchanged apart
  from sharing a view function with POST) — public
- `POST /register` — validates the form, creates the user, and redirects to
  `url_for('login')` with a flash message on success; on failure re-renders
  `register.html` with an error and the name and email already filled in — public

Implement both with `@app.route("/register", methods=["GET", "POST"])` on the
existing `register()` function.

## Database changes
No database changes. The existing `users` table (`id`, `name`, `email UNIQUE`,
`password_hash`, `created_at`) already supports registration.

New helpers in `database/db.py`:
- `get_user_by_email(email)` — returns the matching `sqlite3.Row` or `None`
- `create_user(name, email, password)` — hashes the password with
  `generate_password_hash`, inserts the row with a parameterised query, and
  returns the new user's `id`. Raises `sqlite3.IntegrityError` on a duplicate
  email; the route catches it so a race between check and insert is still
  handled.

Both helpers must open their own connection with `get_db()` and close it,
including when an error is raised (use `try/finally`).

## Templates
- **Create:** none
- **Modify:**
  - `templates/register.html`
    - change `action="/register"` to `action="{{ url_for('register') }}"`
    - fill the inputs back in on error: `value="{{ name or '' }}"` for name
      and `value="{{ email or '' }}"` for email (never the password or
      the confirm password)
    - add `minlength="8"` to the password input
    - add a **Confirm password** field after Password: label "Confirm password",
      `type="password"`, `id`/`name` `confirm_password`, `class="form-input"`,
      placeholder "Re-enter your password", `minlength="8"`, `required`, no
      `value` attribute
  - `templates/login.html` — show flashed messages (e.g. "Account created —
    please sign in") above the form, using `get_flashed_messages(with_categories=true)`
  - `templates/base.html` — out of scope for behaviour, but replace the hardcoded
    `/terms` and `/privacy` footer links with `url_for('terms')` /
    `url_for('privacy')` to meet the CLAUDE.md rule

## Files to change
- `app.py` — set `app.secret_key` (needed for `flash`), import `request`,
  `redirect`, `url_for`, `flash`, and the new db helpers; make `register()`
  handle GET and POST
- `database/db.py` — add `get_user_by_email()` and `create_user()`
- `templates/register.html` — see Templates
- `templates/login.html` — see Templates
- `templates/base.html` — see Templates
- `static/css/style.css` — add an `.auth-success` style next to `.auth-error`,
  using `--accent` / `--accent-light` variables (only if no suitable class exists)
- `CLAUDE.md` — note `POST /register` as implemented in the route table

## Files to create
- `tests/test_registration.py` — pytest tests for the flow (see Definition of done)

## New dependencies
No new dependencies. Uses `flask` and `werkzeug.security`, which are already
in `requirements.txt`.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only (`?` placeholders, never f-strings in SQL)
- DB logic lives in `database/db.py` only — never inline in routes
- Passwords hashed with werkzeug (`generate_password_hash`); never store or log
  the plain-text password
- All templates extend `base.html`
- Use `url_for()` for every internal link — never hardcode URLs
- Use `abort()` for HTTP errors — never return bare error strings
- Use CSS variables — never hardcode hex values
- Page-specific styles go in their own `.css` file — no inline `<style>` tags
- Vanilla JS only — no frameworks or npm packages
- Show all money in Indian Rupees (₹), never `$`
- App runs on port 5001 — do not change it
- Validation happens on the server even though the HTML has `required` /
  `minlength`:
  - strip whitespace from `name` and `email`, and lowercase `email`
  - `name` must not be empty
  - `email` must not be empty and must contain `@` and a `.` after it
  - `password` must be at least 8 characters
  - `confirm_password` must equal `password` → otherwise "Passwords do not match."
    (checked after the length rule; only the one password is hashed and stored)
  - duplicate email → "An account with this email already exists."
- Validation failures re-render the form (status 200) with an error message.
  They are not `abort()` cases
- `secret_key`: read from the `SECRET_KEY` environment variable, falling back
  to a dev-only default string; no new packages such as python-dotenv
- Password matching is enforced on the server only; no client-side JS check
  in this step
- Do not implement login, logout or sessions; those are Step 3

## Definition of done
- [ ] `python app.py` starts on port 5001 without errors
- [ ] `GET /register` shows the form with Full name, Email, Password and
      Confirm password fields, and its `action` is generated by `url_for`
- [ ] Submitting a valid name, email and matching 8+ character password and
      confirm password creates a row in `users` and redirects to `/login`
- [ ] The login page shows a "please sign in" success message after registering
- [ ] The stored `password_hash` is a werkzeug hash, not the plain password
- [ ] The email is saved lowercased and trimmed (`  Foo@Bar.com ` → `foo@bar.com`)
- [ ] Registering with an existing email (e.g. `demo@spendly.com`) re-renders the
      form with "An account with this email already exists." and adds no row
- [ ] An empty name, an invalid email or a password under 8 characters each
      re-render the form with a clear error
- [ ] A confirm password that differs from the password re-renders the form
      with "Passwords do not match." and adds no row
- [ ] After an error the name and email fields stay filled in; the password
      and confirm password fields are empty
- [ ] No hardcoded internal URLs are left in `register.html`, `login.html` or `base.html`
- [ ] `pytest` passes, including `tests/test_registration.py`, which covers:
      success and redirect, duplicate email, short password, invalid email,
      empty name, mismatched confirm password
