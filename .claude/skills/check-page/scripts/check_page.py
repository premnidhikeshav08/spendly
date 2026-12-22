"""Check a Spendly page as several users, at desktop and phone width.

Runs against a temporary database; spendly.db is never opened.
"""

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

WIDTHS = {"desktop": 1200, "phone": 375}
PLACEHOLDER = "{expense_id}"
HEX_COLOUR = re.compile(r"(?<!&)#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")

# Loads the page in a frame of the exact width, because headless browsers
# refuse windows narrower than about 500px, then measures the layout.
FRAME = """<!DOCTYPE html><meta charset="utf-8">
<body style="margin:0"><iframe id="f" src="%s" scrolling="no"
style="width:%dpx;height:900px;border:0;display:block"></iframe>
<pre id="report" hidden></pre><script>
const f = document.getElementById("f");
f.onload = () => setTimeout(() => {
  const d = f.contentDocument, view = f.contentWindow, w = d.documentElement.clientWidth;
  const label = e => e.tagName.toLowerCase() + (e.className && e.className.split ? "." + e.className.trim().split(/\\s+/).join(".") : "");
  const scrolls = e => ["auto", "scroll"].includes(view.getComputedStyle(e).overflowX);
  const contained = e => { for (let p = e.parentElement; p && p !== d.body; p = p.parentElement)
    if (view.getComputedStyle(p).overflowX !== "visible") return true; return false; };
  const all = [...d.body.querySelectorAll("*")];
  const height = d.documentElement.scrollHeight;
  document.getElementById("report").textContent = JSON.stringify({
    height, width: w, scrollWidth: d.documentElement.scrollWidth,
    wide: [...new Set(all.filter(e => e.getBoundingClientRect().right > w + 1 && !contained(e)).map(label))].slice(0, 5),
    inner: [...new Set(all.filter(e => scrolls(e) && e.scrollWidth > e.clientWidth + 1).map(label))]
  });
  f.style.height = height + "px";
}, 500);
</script>"""

problems = []
notes = []


def find_browser():
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    for path in (
        "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ):
        if Path(path).exists():
            return path
    return None


def create_users(db):
    """Return the test users, each with the text that identifies them."""
    today = date.today()
    demo = db.get_user_by_email("demo@spendly.com")
    second_id = db.create_user("Asha Rao", "asha.check@example.com", "check-pass-1")
    new_id = db.create_user(
        "Prem Nidhi Keshav", "new.user.check@example.com", "check-pass-2"
    )
    conn = db.get_db()
    conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description)"
        " VALUES (?, ?, ?, ?, ?)",
        [
            (second_id, 123456.50, "Bills", str(today - timedelta(days=40)),
             "Zebra annual insurance premium payment"),
            (second_id, 249.75, "Food", str(today - timedelta(days=3)), "Quokka cafe"),
            (second_id, 75.00, "Transport", str(today), None),
        ],
    )
    conn.commit()
    users = {
        "demo": (demo["id"], ["Demo User", "demo@spendly.com"]),
        "second-user": (second_id, ["Asha Rao", "asha.check@example.com"]),
        "new-user": (new_id, ["Prem Nidhi Keshav", "new.user.check@example.com"]),
    }
    result = {}
    for label, (user_id, markers) in users.items():
        rows = conn.execute(
            "SELECT id, description FROM expenses WHERE user_id = ? ORDER BY id",
            (user_id,),
        ).fetchall()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        result[label] = {
            "id": user_id,
            "name": user["name"],
            "hash": user["password_hash"],
            "markers": markers + [r["description"] for r in rows if r["description"]],
            "expense_ids": [r["id"] for r in rows],
        }
    conn.close()
    return result


def fetch(app, path, user=None):
    client = app.test_client()
    if user:
        with client.session_transaction() as session:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
    return client.get(path)


def check_signed_out(app, path, public):
    response = fetch(app, path)
    location = response.headers.get("Location", "")
    if public:
        if response.status_code != 200:
            problems.append(f"signed out: expected 200, got {response.status_code}")
    elif response.status_code != 302 or not location.endswith("/login"):
        problems.append(
            f"signed out: expected a redirect to /login, got {response.status_code} {location}"
        )


def check_content(label, page, users):
    for other, user in users.items():
        if user["hash"] in page:
            problems.append(f"{label}: the page contains a password hash")
        if other != label:
            leaked = [m for m in user["markers"] if html.escape(m) in page]
            if leaked:
                problems.append(f"{label}: shows data belonging to {other}: {leaked}")
    if re.search(r"\$\s?\d", page):
        problems.append(f"{label}: shows an amount in $")
    if re.search(r">\s*(None|nan|Undefined)\s*<", page):
        problems.append(f"{label}: shows a raw None, nan or Undefined value")


def check_other_users_expense(app, path, users):
    for label, user in users.items():
        for other, owner in users.items():
            if other == label or not owner["expense_ids"]:
                continue
            target = path.replace(PLACEHOLDER, str(owner["expense_ids"][0]))
            status = fetch(app, target, user).status_code
            if status not in (403, 404):
                problems.append(
                    f"{label}: opening {other}'s expense returned {status}, expected 403 or 404"
                )


def check_sources(templates, page):
    rules = [
        (r"\sstyle\s*=", "inline style attribute"),
        (r"<style\b", "inline <style> tag"),
        (r"""(?:href|action|src)\s*=\s*["']/(?!/)""", "hardcoded internal URL"),
        (r"\|\s*safe\b", "|safe filter"),
        (HEX_COLOUR.pattern, "hardcoded hex colour"),
    ]
    files = [ROOT / "templates" / name for name in sorted(templates)]
    for name in sorted(set(re.findall(r"/static/(css/[\w./-]+\.css)", page))):
        if name != "css/style.css":
            files.append(ROOT / "static" / name)
    for path in files:
        if path.suffix == ".css":
            active = rules[-1:]
        else:
            active = rules
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for pattern, message in active:
                if re.search(pattern, line):
                    notes.append(f"{path.relative_to(ROOT).as_posix()}:{number}: {message}")


def run_browser(browser, out, url, *args):
    return subprocess.run(
        [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--allow-file-access-from-files", f"--user-data-dir={out / 'browser'}",
         "--virtual-time-budget=5000", *args, url],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
    )


def check_layout(browser, out, label, page):
    page_file = out / f"{label}.html"
    page_file.write_text(page.replace('"/static/', '"static/'), encoding="utf-8")
    shots = []
    for size, width in WIDTHS.items():
        name = f"{label}-{size}"
        frame = out / f"{name}-frame.html"
        frame.write_text(FRAME % (page_file.name, width), encoding="utf-8")
        window = max(width, 520)
        dom = run_browser(browser, out, frame.as_uri(),
                          f"--window-size={window},1000", "--dump-dom").stdout
        match = re.search(r'<pre id="report"[^>]*>(\{.*?\})</pre>', dom, re.S)
        if not match:
            problems.append(f"{name}: the browser could not measure this page")
            continue
        report = json.loads(html.unescape(match.group(1)))
        if report["scrollWidth"] > report["width"] + 1:
            problems.append(
                f"{name}: page scrolls sideways ({report['scrollWidth']}px in a "
                f"{report['width']}px window), widest elements: {report['wide']}"
            )
        for element in report["inner"]:
            notes.append(f"{name}: {element} scrolls sideways, so some content starts hidden")
        shot = out / f"{name}.png"
        shot.unlink(missing_ok=True)
        run_browser(browser, out, frame.as_uri(),
                    f"--window-size={window},{min(report['height'], 4000)}",
                    f"--screenshot={shot}")
        if shot.exists():
            shots.append(shot)
        else:
            problems.append(f"{name}: no screenshot was produced")
    return shots


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="route to check, e.g. /profile")
    parser.add_argument("--out", help="folder for screenshots (default: a temporary folder)")
    parser.add_argument("--public", action="store_true", help="page is visible signed out")
    args = parser.parse_args()
    if not args.path.startswith("/") or re.match(r"^/?[A-Za-z]:", args.path):
        parser.error("path must be a route such as /profile "
                     "(in Git Bash, set MSYS_NO_PATHCONV=1)")

    out = Path(args.out or tempfile.mkdtemp(prefix="check-page-")).resolve()
    if out.is_relative_to(ROOT):
        parser.error("--out must be outside the project")
    out.mkdir(parents=True, exist_ok=True)

    # Point at the temporary database before importing app: importing it
    # creates and seeds whatever database DB_PATH names.
    import database.db as db

    database = out / "check.db"
    database.unlink(missing_ok=True)
    db.DB_PATH = str(database)
    from flask import template_rendered

    from app import app

    users = create_users(db)
    templates = set()

    def record(sender, template, context, **extra):
        templates.add(template.name)

    shutil.copytree(ROOT / "static", out / "static", dirs_exist_ok=True)
    browser = find_browser()
    if browser is None:
        problems.append("no Chrome, Chromium or Edge found: layout was NOT checked")

    first_expense = str(users["demo"]["expense_ids"][0])
    check_signed_out(app, args.path.replace(PLACEHOLDER, first_expense), args.public)

    shots = []
    last_page = ""
    for label, user in users.items():
        path = args.path
        if PLACEHOLDER in path:
            if not user["expense_ids"]:
                notes.append(f"{label}: skipped, has no expense of their own to open")
                continue
            path = path.replace(PLACEHOLDER, str(user["expense_ids"][0]))
        with template_rendered.connected_to(record, app):
            response = fetch(app, path, user)
        if response.status_code != 200:
            problems.append(f"{label}: expected 200, got {response.status_code} "
                            f"{response.headers.get('Location', '')}".rstrip())
            continue
        page = last_page = response.get_data(as_text=True)
        check_content(label, page, users)
        if browser:
            shots += check_layout(browser, out, label, page)

    if PLACEHOLDER in args.path:
        check_other_users_expense(app, args.path, users)
    if last_page and not templates:
        problems.append("no template was rendered: is this route still a stub?")
    check_sources(templates, last_page)

    print(f"Checked {args.path}: {len(problems)} problem(s), {len(notes)} note(s)")
    for title, items in (("PROBLEMS", problems), ("NOTES", notes), ("SCREENSHOTS", shots)):
        print(f"\n{title}")
        print("\n".join(f"- {item}" for item in items) or "- none")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
