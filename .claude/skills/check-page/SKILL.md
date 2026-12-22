---
name: check-page
description: Check a Spendly page in a real browser as several users (demo user, second user with expenses, new user with none, and signed out) at desktop and phone width. Finds other users' data leaking in, broken empty states, sideways scrolling and hardcoded styles or URLs. Use after creating or changing a page, template or stylesheet, before calling page work finished, or when asked to check, test or verify a page such as /profile.
argument-hint: "<path, e.g. /profile>"
---

# Check a page

Input: $ARGUMENTS (a route path). If it is empty, use the page being worked on
in this conversation. If that is unclear, ask which page.

This skill only checks. Report problems; do not fix them unless the user asked
for fixes.

## 1. Run the script

From the project root, with the project's virtual environment:

```bash
venv/Scripts/python .claude/skills/check-page/scripts/check_page.py /profile --out "<scratchpad>/check-page"
```

On macOS or Linux use `venv/bin/python`. In Git Bash, prefix the command with
`MSYS_NO_PATHCONV=1`, or `/profile` is rewritten as a Windows path.

- Put `--out` in the session scratchpad, never inside the project
- For a page about one expense, write `{expense_id}` in the path, e.g.
  `"/expenses/{expense_id}/edit"`. The script uses each user's own expense, and
  also checks that they cannot open someone else's
- For a page that is meant to be visible signed out, add `--public`

The script creates its own temporary database, so `spendly.db` is never read or
changed, and the dev server does not need to be running.

## 2. Look at the screenshots

The script cannot judge appearance. Read every screenshot it lists and check:

- **Right user**: the name, figures and rows match the user in the file name
- **Totals**: figures agree with the rows shown
- **Empty state** (`new-user`): a clear message, not a blank area, `None` or an
  error
- **Phone**: text is readable, nothing overlaps or touches, and important
  values such as amounts are not hidden off to the side
- **Consistency**: fonts, colours and spacing match the rest of Spendly

## 3. Compare with the spec

If a spec in `.claude/specs/` covers this page, go through its "Definition of
done". Mark each item as passed, failed or not checked.

## 4. Report

Start with the verdict: ready, or the number of problems found. Then:

- **Problems**, most serious first, each with the user, the width, what is wrong
  and the likely file. Another user's data being visible is always first
- **Notes**: minor points from the script or the screenshots
- **Not checked**: always include Firefox and Safari, form submission, and
  anything the script skipped

Never describe the page as checked if the script failed to run or the
screenshots were not viewed.
