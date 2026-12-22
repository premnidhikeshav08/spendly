# Spec: Profile Page

## Overview
This feature replaces the `/profile` stub with a fully designed profile page and makes it the page users land on after signing in. The user info card shows the account that is actually signed in, read from the `users` table. The rest of the page — summary stats, transaction history table and category breakdown — shows that same user's own expenses, read from the `expenses` table. A user with no expenses sees an empty state instead. No figures on the page are hardcoded. This brings the expense queries originally planned for Step 5 into this step.

## Depends on
- Step 1: Database setup (schema must exist)
- Step 2: Registration (user accounts must be creatable)
- Step 3: Login + Logout (session must be set; `/profile` must be a protected route)

## Routes
- GET /profile — render the profile page — logged-in only (redirect to /login if not authenticated)
- POST /login — on success, redirect to `/profile` instead of the landing page — public
- GET /login, GET/POST /register — a user who is already signed in is redirected to `/profile` instead of the landing page — public

## Database changes
No database changes. The existing `users` and `expenses` tables are sufficient: each expense already belongs to a user through the foreign key `expenses.user_id` → `users.id`, so no mapping table or new column is needed.

New helpers in `database/db.py`:
- `get_user_by_id(user_id)` — returns `id`, `name`, `email` and `created_at` for that user, or `None`. It must not select `password_hash`
- `get_expenses_by_user(user_id)` — returns all of that user's expenses (`id`, `date`, `description`, `category`, `amount`), newest first: `WHERE user_id = ? ORDER BY date DESC, id DESC`
- `get_category_totals(user_id)` — returns `category` and `total` (`SUM(amount)`) for that user, grouped by category, highest total first, ties alphabetical

Each helper opens its own connection with `get_db()` and closes it in `try/finally`, like the existing helpers

## Templates
- Create: `templates/profile.html` — full profile page extending `base.html`; contains four sections:
  1. **User info card** — avatar initials, name, email, member-since date (all from the signed-in user's row in `users`)
  2. **Summary stats row** — total spent, number of transactions, top category (calculated from the user's expenses)
  3. **Transaction history table** — list of recent expenses with date, description, category badge, amount (the user's rows in `expenses`, newest first)
  4. **Category breakdown** — per-category totals displayed as a simple list or progress-bar rows (the user's expenses grouped by category)

  When the user has no expenses: total spent is `₹0.00`, transactions is `0`, top category is `—`, and sections 3 and 4 each show "No expenses yet." instead of an empty table or list. The "Sample data" note is removed
- Modify: `templates/base.html` — make the signed-in user's name in the navbar a link to `url_for('profile')`, keeping `class="nav-user"`

## Files to change
- `app.py` — replace the `/profile` stub with a real view function that:
  - Redirects unauthenticated users to `/login`
  - Loads the signed-in user with `get_user_by_id(session["user_id"])` and passes their details to `profile.html`
  - Loads that user's expenses with `get_expenses_by_user()` and `get_category_totals()`, and passes stats, transactions and categories to `profile.html`
  - Contains no hardcoded user or expense data
- `app.py` — add small helpers for the summary stats and date format, and an `inr` template filter for money
- `app.py` — in `login()` and `register()`, change the signed-in redirects from `landing` to `profile`
- `database/db.py` — add `get_user_by_id()`, `get_expenses_by_user()` and `get_category_totals()`
- `templates/base.html` — see Templates
- `static/css/style.css` — keep the navbar name visible at widths up to 600px, where links without `nav-cta` are hidden
- `tests/test_login_logout.py` — expect `/profile` after sign-in; remove the `/profile` stub assertion
- `CLAUDE.md` — update the `/profile` row in the route table

## Files to create
- `templates/profile.html`
- `static/css/profile.css` — styles used only by the profile page
- `tests/test_profile.py`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — use raw sqlite3 via `get_db()` if any DB call is ever needed
- Parameterised queries only — never string-format SQL
- Passwords hashed with werkzeug (no changes to auth in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Authentication guard: check `session.get("user_id")`; if absent, `redirect(url_for("login"))`
- The user's name, initials, email and member-since date must come from the database, never from hardcoded values
- Take the user id only from `session["user_id"]`, never from the URL or a form, so nobody can open another user's profile
- If the session's user no longer exists in the database, call `session.clear()` and redirect to `/login`
- Initials are the first letters of the first and last words of the name, uppercased: "Prem Nidhi Keshav" → "PK", "Asha" → "A"
- Member since shows the month and year of `created_at`, e.g. "December 2026"
- Stats, transactions and categories must come from the `expenses` table, never from hardcoded values
- Every query on `expenses` must filter with `WHERE user_id = ?`, using the signed-in user's id
- Derive the total, count and top category from the same query results as the table and breakdown, so the sections always agree
- Show dates as "11 Apr 2026"; they are stored as `YYYY-MM-DD`
- Show an empty description as `—` (`description` can be null)
- Show money with two decimals and Indian digit grouping: `5500` → `₹5,500.00`, `123456.5` → `₹1,23,456.50`. Do not use the `locale` module, whose results depend on the machine
- Do not add, edit or delete expenses in this step; those routes stay as stubs
- DB logic lives in `database/db.py` only — never inline in routes
- Category badges must use a CSS class, not inline colour styles

## Definition of done
- [ ] Visiting `/profile` without being logged in redirects to `/login`
- [ ] Visiting `/profile` while logged in returns HTTP 200
- [ ] Signing in goes straight to `/profile`, without typing the URL
- [ ] Opening `/login` or `/register` while signed in redirects to `/profile`
- [ ] The user info card shows the name, initials, email and member-since date of the account used to sign in
- [ ] Signing in as a user other than the demo user shows that user's details, and "Demo User" and "demo@spendly.com" appear nowhere on the page
- [ ] Signing out and in as a different user shows the second user's details
- [ ] If the signed-in user's row is deleted, `/profile` redirects to `/login`
- [ ] The page source contains no password hash
- [ ] The "Sample data" note is gone
- [ ] Signing in as `demo@spendly.com` on a freshly seeded database shows 8 transactions, a total of `₹5,500.00` and "Shopping" as the top category
- [ ] Signing in as another user with expenses shows only that user's transactions, totals and categories, and none of the demo user's
- [ ] A user with no expenses sees `₹0.00`, `0`, `—` and "No expenses yet.", with no errors
- [ ] Adding a row to `expenses` for the signed-in user (e.g. with `/seed-expense`) and refreshing updates the table, stats and breakdown
- [ ] The transaction amounts and the category totals both add up to "Total spent"
- [ ] The page displays at least three summary stat values (e.g. total spent, transaction count, top category)
- [ ] The page displays a transaction history table listing the signed-in user's expenses, newest first
- [ ] The page displays a category breakdown section with one row for each category the user has spent in
- [ ] The navbar shows the logged-in state (username + logout link), and the username links to `/profile`, including at mobile widths
- [ ] No hex colour values appear in `profile.html` — only CSS variables
