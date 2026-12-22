---
description: Create a spec file and feature branch for the next Spendly step
argument-hint: "Step number and feature name e.g. 2 registration"
allowed-tools: Read, Write, Glob, Grep, Bash(git:*)
disable-model-invocation: true
---

You are a senior developer spinning up a new feature for the
Spendly expense tracker. Always follow the rules in CLAUDE.md.

User input: $ARGUMENTS

## Step 1 — Check working directory is clean
Run `git status` and check for uncommitted, unstaged, or
untracked files. If any exist, stop immediately and tell
the user to commit or stash changes before proceeding.
DO NOT CONTINUE until the working directory is clean.

## Step 2 — Parse the arguments
From $ARGUMENTS extract:

1. `step_number` — zero-padded to 2 digits: 2 → 02, 11 → 11

2. `feature_title` — human readable title in Title Case
   - Example: "Registration" or "Login and Logout"

3. `feature_slug` — git and file safe slug
   - Lowercase, kebab-case
   - Only a-z, 0-9 and -
   - Maximum 40 characters
   - Example: registration, login-logout

4. `branch_name` — format: `feature/<feature_slug>`
   - Example: `feature/registration`

If you cannot infer these from $ARGUMENTS, ask the user
to clarify before proceeding.

## Step 3 — Research the codebase
Do this BEFORE touching any branches. Read:
- `CLAUDE.md` — conventions, constraints, route status table
- `app.py` — existing routes and structure
- `database/db.py` — existing schema and functions
- All files in `.claude/specs/` — avoid duplicating existing specs

Confirm the requested step is not already done. Treat it as
done if any of these is true:
- `CLAUDE.md` marks it as implemented or complete
- A spec for the same step number or feature already exists
  in `.claude/specs/`
- `app.py` / `database/db.py` already implement it (e.g. the
  route renders a template instead of returning a stub string)

If it is already done, warn the user and stop. No branch has
been created at this point, so nothing needs cleaning up.

## Step 4 — Switch to main and pull latest
Run:
```
git checkout main
git pull --ff-only origin main
```

## Step 5 — Check branch name is not taken
Check both local and remote branches:
```
git branch -a
git ls-remote --heads origin <branch_name>
```
If `branch_name` already exists locally or on `origin`, append
a number: `feature/registration-01`, `feature/registration-02` etc.

## Step 6 — Create and switch to the feature branch
Run:
```
git checkout -b <branch_name>
```

## Step 7 — Write the spec
Generate a spec document with this exact structure:

---
# Spec: <feature_title>

## Overview
One paragraph describing what this feature does and why
it exists at this stage of the Spendly roadmap.

## Depends on
Which previous steps this feature requires to be complete.

## Routes
Every new route needed:
- `METHOD /path` — description — access level (public/logged-in)

If no new routes: state "No new routes".

## Database changes
Any new tables, columns, or constraints needed.
Always verify against `database/db.py` before writing this.
If none: state "No database changes".

## Templates
- **Create:** list new templates with their path
- **Modify:** list existing templates and what changes

## Files to change
Every file that will be modified.

## Files to create
Every new file that will be created.

## New dependencies
Any new pip packages. If none: state "No new dependencies".

## Rules for implementation
Specific constraints Claude must follow. Always include:
- No SQLAlchemy or ORMs
- Parameterised queries only (`?` placeholders, never f-strings in SQL)
- DB logic lives in `database/db.py` only — never inline in routes
- Passwords hashed with werkzeug
- All templates extend `base.html`
- Use `url_for()` for every internal link — never hardcode URLs
- Use `abort()` for HTTP errors — never return bare error strings
- Use CSS variables — never hardcode hex values
- Page-specific styles go in their own `.css` file — no inline `<style>` tags
- Vanilla JS only — no frameworks or npm packages
- Show all money in Indian Rupees (₹), never `$`
- App runs on port 5001 — do not change it

## Definition of done
A specific testable checklist. Each item must be
something that can be verified by running the app.
---

## Step 8 — Save the spec
Save to: `.claude/specs/<step_number>-<feature_slug>.md`

## Step 9 — Report to the user
Print a short summary in this exact format:
```
Branch:    <branch_name>
Spec file: .claude/specs/<step_number>-<feature_slug>.md
Title:     <feature_title>
```

Then tell the user:
"Review the spec at `.claude/specs/<step_number>-<feature_slug>.md`
then press Shift+Tab until the mode indicator shows plan mode
to begin implementation."

Do not print the full spec in chat unless explicitly asked.
