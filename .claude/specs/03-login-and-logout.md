# Spec: Login and Logout

## Overview
This step lets registered users sign in to Spendly and sign out again.
`GET /login` already renders `login.html`, but submitting the form fails
because the route does not accept POST, and `GET /logout` is a stub string.
This step adds `POST /login`, which checks the email and password against the
`users` table and stores the user in Flask's signed session cookie, and
implements `GET /logout`, which clears that session. The navbar changes to
reflect whether someone is signed in. It follows registration (Step 2) because
it needs real accounts, and comes before profile (Step 4) and the expense
routes (Steps 7–9) because they all need to know who the current user is.
Protecting those later routes (e.g. a `login_required` helper), "remember me"
and password reset are **out of scope** here.

## Depends on
- **Step 1 — Database setup**: the `users` table, `get_db()` and the seeded
  demo user (`demo@spendly.com` / `demo123`)
- **Step 2 — Registration**: `get_user_by_email()`, `app.secret_key`, flashed
  messages on the login page, and accounts with werkzeug password hashes

## Routes
- `GET /login` — renders the sign-in form (exists); if already signed in,
  redirects to `url_for('landing')` — public
- `POST /login` — checks the credentials; on success starts the session and
  redirects to `url_for('landing')`, on failure re-renders `login.html` with
  an error and the email filled in — public
- `GET /logout` — clears the session, flashes "You have been signed out." and
  redirects to `url_for('login')`; does the same without error when nobody is
  signed in — public
- `GET /register`, `POST /register` — changed only so that a signed-in user is
  redirected to `url_for('landing')` — public

Implement login with `@app.route("/login", methods=["GET", "POST"])` on the
existing `login()` function. The redirect after login goes to the landing page
because `/profile` is still a stub; Step 4 may change the destination.

## Database changes
No database changes. The existing `users` table has everything needed, and
`get_user_by_email(email)` in `database/db.py` already does the only lookup.

## Templates
- **Create:** none
- **Modify:**
  - `templates/login.html` — fill the email back in after an error with
    `value="{{ email or '' }}"`; never refill the password
  - `templates/base.html` — make the navbar links depend on `session.user_id`:
    - signed out: "Sign in" and "Get started" (unchanged)
    - signed in: the user's name in a `<span class="nav-user">`, and a
      "Sign out" link to `url_for('logout')` with `class="nav-cta"`
  - `templates/landing.html` — show the two "Create free account" links only
    when signed out, since `/register` redirects signed-in users

## Files to change
- `app.py` — import `session` and `check_password_hash`; set
  `SESSION_COOKIE_SAMESITE` to `"Lax"`; make `login()` handle GET and POST;
  implement `logout()` and move it out of the placeholder section; redirect
  signed-in users away from `register()`
- `templates/login.html` — see Templates
- `templates/base.html` — see Templates
- `templates/landing.html` — see Templates
- `static/css/style.css` — add a `.nav-user` style using existing CSS variables;
  it belongs here because the navbar is shared by every page
- `CLAUDE.md` — mark `GET/POST /login` and `GET /logout` as implemented in the
  route table

## Files to create
- `tests/test_login_logout.py` — pytest tests for the flow (see Definition of done)

## New dependencies
No new dependencies. Uses `flask` and `werkzeug.security`, which are already
in `requirements.txt`.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only (`?` placeholders, never f-strings in SQL)
- DB logic lives in `database/db.py` only — never inline in routes
- Passwords hashed with werkzeug; compare them with `check_password_hash`,
  never by comparing strings, and never log the plain-text password
- All templates extend `base.html`
- Use `url_for()` for every internal link — never hardcode URLs
- Use `abort()` for HTTP errors — never return bare error strings
- Use CSS variables — never hardcode hex values
- Page-specific styles go in their own `.css` file — no inline `<style>` tags
- Vanilla JS only — no frameworks or npm packages
- Show all money in Indian Rupees (₹), never `$`
- App runs on port 5001 — do not change it
- Strip and lowercase the email before the lookup, as registration does; do
  not strip the password
- Use one message, "Invalid email or password.", for an unknown email, a wrong
  password and empty fields, so the form never reveals which emails exist
- Do not apply the 8-character password rule at login: the demo user's
  password (`demo123`) has 7 characters
- Failed logins re-render the form (status 200), matching registration. They
  are not `abort()` cases
- On success call `session.clear()` first, then set only `session["user_id"]`
  and `session["user_name"]`; never store the email or password hash, because
  the session cookie is signed but not encrypted
- "Sign out" must use `nav-cta`: at mobile widths `style.css` hides every
  navbar link without that class
- Do not implement `/profile` or any expense route; they stay as stubs

## Definition of done
- [ ] `python app.py` starts on port 5001 without errors
- [ ] Signing in as `demo@spendly.com` / `demo123` redirects to the landing page
- [ ] A newly registered user can sign in with the password they chose
- [ ] Signing in works with extra spaces and capitals in the email
      (`  Demo@Spendly.com `)
- [ ] A wrong password, an unknown email and empty fields each show
      "Invalid email or password." and do not start a session
- [ ] After a failed login the email stays filled in and the password is empty
- [ ] When signed in, the navbar shows the user's name and "Sign out", and
      "Sign in" and "Get started" are gone
- [ ] When signed in, the landing page has no "Create free account" links
- [ ] "Sign out" is visible and works at a mobile screen width
- [ ] When signed in, opening `/login` or `/register` redirects to the landing page
- [ ] Refreshing or moving between pages keeps the user signed in
- [ ] "Sign out" redirects to `/login`, shows "You have been signed out.", and
      the navbar goes back to "Sign in" and "Get started"
- [ ] Opening `/logout` when signed out redirects to `/login` without an error
- [ ] `/profile` and the expense routes still return their stub text
- [ ] `pytest` passes, including the existing registration tests and
      `tests/test_login_logout.py`, which covers: successful login and session
      contents, email normalisation, wrong password, unknown email, empty
      fields, email refill, navbar in both states, redirects for signed-in
      users, and logout when signed in and signed out
