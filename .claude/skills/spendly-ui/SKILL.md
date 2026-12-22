---
name: spendly-ui
description: Spendly's UI conventions for pages, templates and CSS. Use when creating, restyling, planning or reviewing any page, template, form, table, card or stylesheet in this project (anything in templates/ or static/), including the add and edit expense pages. Covers colour variables, layout, existing classes to reuse, category badges, rupee and date formatting, empty states and mobile rules.
---

# Spendly UI

Follow these conventions so every page looks like the same app. `CLAUDE.md`
still applies, and the active spec wins if it conflicts with this skill.

Before writing any CSS, read `:root` in `static/css/style.css`, and
`templates/profile.html` with `static/css/profile.css`, which are the reference
for a signed-in page.

## Page skeleton

```html
{% extends "base.html" %}

{% block title %}Page name — Spendly{% endblock %}

{% block head %}
<link rel="stylesheet" href="{{ url_for('static', filename='css/page_name.css') }}">
{% endblock %}

{% block content %}
...
{% endblock %}
```

- One `<h1>` per page, `<h2>` for each panel
- Page-specific styles go in `static/css/<page>.css`; leave out the `head` block
  if the page needs none
- Page-specific JavaScript goes in `{% block scripts %}`, vanilla only

## Where a style belongs

| Used by | Put it in |
|---|---|
| One page | `static/css/<page>.css` |
| Two or more pages | `static/css/style.css` |

When a second page needs a class that lives in `profile.css` (badges, panels,
stat cards, tables, `.empty-note`), **move** it to `style.css`. Do not copy it,
and do not load `profile.css` on another page.

## Colour, type and shape

- Use the CSS variables for every colour. No hex values, even where older rules
  in `style.css` have them. If no variable fits, ask before adding one
- Text: `--ink` for headings and values, `--ink-soft` for body, `--ink-muted`
  for labels and secondary text. Use `--ink-faint` only for placeholders, as it
  is too light to read comfortably
- Surfaces: `--paper` for the page, `--paper-card` for cards
- Meaning: `--accent` for primary and positive, `--accent-2` for highlights,
  `--danger` for errors and destructive actions. Each has a `-light` background
- Headings and large figures use `--font-display` at `font-weight: 400`;
  everything else inherits `--font-body`
- Radius: `--radius-sm` for inputs, buttons and notices; `--radius-md` for cards
- Flat design: 1px `--border` around cards, no shadows on new components

## Reuse before you create

| Need | Use |
|---|---|
| Buttons | `.btn-primary`, `.btn-ghost`, `.btn-submit` (full width, in forms) |
| Form fields | `.form-group` containing a `<label for>` and `.form-input` |
| Centred form page | `.auth-section` > `.auth-container` > `.auth-header` + `.auth-card` |
| Error or success message | `.auth-error`, `.auth-success` |
| Flashed messages | `<div class="auth-{{ category }}">`, as in `login.html` |
| Card with a heading | `.profile-panel` with `.panel-title` |
| Row of figures | `.stats-row` > `.stat-card` > `.stat-label` + `.stat-value` |
| Table | `.table-scroll` > `.transactions-table`, amounts in `.amount-cell` |
| Category label | `.badge badge-<category>` |
| Nothing to show | `.empty-note` |

Check that a class still exists before using it.

## Forms

- `method="POST"` with `action="{{ url_for(...) }}"`
- After a validation error, refill every field except passwords:
  `value="{{ amount or '' }}"`. Show the message above the form
- `required` and similar attributes are a convenience; the server must validate too
- Select fields use `.form-input` too

## Showing data

| Data | Write | Result |
|---|---|---|
| Money | `{{ amount\|inr }}` | ₹1,23,456.50 |
| Date | `{{ date\|short_date }}` | 11 Apr 2026 |
| Missing text | `{{ description or "—" }}` | — |

- `inr` already adds the ₹. Never use `$`, and never format money by hand
- Categories are fixed: Food, Transport, Bills, Health, Entertainment, Shopping,
  Other. Badge: `<span class="badge badge-{{ category|lower }}">{{ category }}</span>`
- Never hardcode users or figures. If a spec asks for sample data, label it
  visibly as sample data and mention it in your report
- Every list, table or chart needs an `{% else %}` empty state
- Proportional bars use `<progress>` with `.category-bar`, because a `<div>` bar
  would need an inline width
- Leave autoescaping on; no `|safe`

## Mobile

Breakpoints: 900px and 600px, using `max-width`.

- At 600px, multi-column grids become one column and section padding drops from
  `3rem 2rem` to `2rem 1rem`
- The page must never scroll sideways at 375px. A wide table scrolls inside
  `.table-scroll`
- Names, emails and descriptions can be long: use `overflow-wrap: anywhere`,
  plus `min-width: 0` on flex children
- At 600px the navbar hides links without `.nav-cta` or `.nav-user`. A new
  navbar link needs a deliberate choice about mobile

## Accessibility

- Every input has a `<label>`; every `<progress>` has an `aria-label`
- Tables use `<th scope="col">`; decorative elements get `aria-hidden="true"`
- Never rely on colour alone: badges always include the category name
- `.form-input` removes the browser outline, so keep its `:focus` border. Any
  new control needs a visible focus style

## Before you finish

1. Search the files you changed for `style=`, `<style`, hex colours, `$` used as
   currency, and hardcoded paths such as `href="/`. There should be none
2. Render the page with data, with no data, and with a long name such as
   "Prem Nidhi Keshav", at desktop width and 375px. Use a temporary database,
   never `spendly.db`
3. On pages showing personal data, check as two different users that each sees
   only their own
4. Run `pytest`
5. Report what you checked and anything you could not check
