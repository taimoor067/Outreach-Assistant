import os
import sqlite3
from datetime import date, datetime, timezone
from urllib.parse import urlparse, quote

from flask import Flask, render_template, request, jsonify, g, redirect, url_for

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outreach.db")

# ----------------------------------------------------------------------------
# DATABASE
# ----------------------------------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS sites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_name TEXT NOT NULL,
            url TEXT NOT NULL,
            editor_name TEXT,
            editor_email TEXT,
            ab_version TEXT NOT NULL DEFAULT 'A',
            status TEXT NOT NULL DEFAULT 'New',
            sent_date TEXT,
            followup_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
        """
    )
    db.commit()
    db.close()


# ----------------------------------------------------------------------------
# TEMPLATES  (template-driven only -- no scraping, no topic/niche detection)
# ----------------------------------------------------------------------------
# Placeholders: {greeting} -> "Hi John," or "Hi,"   {site_name} -> derived site name
# Subjects are not specified in the original brief; reasonable defaults are
# provided below and can be edited freely in this dict.

EMAIL_TEMPLATES = {
    "direct_intent": {
        "label": "Direct Intent",
        "A": {
            "subject": "Content collaboration with {site_name}",
            "body": (
                "{greeting}\n\n"
                "Straight to it — we are actively sourcing quality SaaS sites for content collaborations.\n\n"
                "Does {site_name} accept guest articles or placements within existing content? If yes, your rates and any guidelines would be a great next step.\n\n"
                "Looking forward to hearing from you.\n\n"
                "Taimoor"
            ),
        },
        "B": {
            "subject": "Quick question for {site_name}",
            "body": (
                "{greeting}\n\n"
                "Quick one.\n\n"
                "We’re currently working with SaaS platforms on content collaborations and editorial placements.\n\n"
                "Is {site_name} open to guest contributions or paid placements? If yes, please share your guidelines and rates.\n\n"
                "Best,\n"
                "Taimoor"
            ),
        },
        "C": {
            "subject": "Expanding our SaaS content partnerships — {site_name}",
            "body": (
                "{greeting}\n\n"
                "Reaching out because we’re expanding our SaaS content partnerships this month.\n\n"
                "Would {site_name} consider hosting a guest post or sponsored placement within an existing article? Happy to follow your editorial process.\n\n"
                "Talk soon,\n"
                "Taimoor"
            ),
        },
        "D": {
            "subject": "{site_name} — guest content & placements",
            "body": (
                "{greeting}\n\n"
                "Short note — we partner with SaaS sites on guest content and placements as part of our outreach this quarter.\n\n"
                "If {site_name} is open to either, send over your rates and any submission guidelines and we’ll take it from there.\n\n"
                "Taimoor"
            ),
        },
    },
    "simple_inquiry": {
        "label": "Simple Inquiry",
        "A": {
            "subject": "Guest content question — {site_name}",
            "body": (
                "{greeting}\n\n"
                "No long pitch here.\n\n"
                "We are looking for SaaS publishers open to contributed content or editorial placements. Does {site_name} offer either of these?\n\n"
                "If so, drop me your pricing and we can go from there.\n\n"
                "Taimoor"
            ),
        },
        "B": {
            "subject": "Quick question about contributing to {site_name}",
            "body": (
                "{greeting}\n\n"
                "Quick question.\n\n"
                "Are you currently accepting guest posts or editorial contributions on {site_name}?\n\n"
                "If yes, could you share your pricing and submission guidelines?\n\n"
                "Thanks,\n"
                "Taimoor"
            ),
        },
        "C": {
            "subject": "{site_name} — quick yes/no on guest content",
            "body": (
                "{greeting}\n\n"
                "Keeping this brief.\n\n"
                "We work with SaaS sites that accept contributed articles or paid placements. Is {site_name} one of them?\n\n"
                "If so, happy to hear your pricing.\n\n"
                "Taimoor"
            ),
        },
        "D": {
            "subject": "One question about {site_name}",
            "body": (
                "{greeting}\n\n"
                "One question for you.\n\n"
                "Does {site_name} currently take guest posts or sponsored mentions in existing content?\n\n"
                "A quick yes/no and your rates would be perfect.\n\n"
                "Best,\n"
                "Taimoor"
            ),
        },
    },
    "partnership": {
        "label": "Partnership Style",
        "A": {
            "subject": "Partnership opportunity with {site_name}",
            "body": (
                "{greeting}\n\n"
                "One quick question.\n\n"
                "Do you accept guest posts or allow additions to existing articles on {site_name}?\n\n"
                "If yes, what are your rates and requirements?\n\n"
                "Taimoor"
            ),
        },
        "B": {
            "subject": "Content partnership — {site_name}",
            "body": (
                "{greeting}\n\n"
                "We’re connecting with SaaS publishers for editorial collaborations.\n\n"
                "Is {site_name} open to content partnerships or guest contributions?\n\n"
                "If yes, I’d love to know your process and pricing.\n\n"
                "Best,\n"
                "Taimoor"
            ),
        },
        "C": {
            "subject": "Looking for SaaS partners — {site_name}",
            "body": (
                "{greeting}\n\n"
                "We’re building out a small group of SaaS partners for ongoing content collaboration.\n\n"
                "Would {site_name} be open to a guest post or content partnership? Let me know your process and any costs involved.\n\n"
                "Taimoor"
            ),
        },
        "D": {
            "subject": "Quick partnership question — {site_name}",
            "body": (
                "{greeting}\n\n"
                "Quick partnership question.\n\n"
                "Is {site_name} open to trading content, guest posts, or paid placements with other SaaS companies?\n\n"
                "If so, I’d love to hear how that usually works on your end.\n\n"
                "Best,\n"
                "Taimoor"
            ),
        },
    },
}

FOLLOWUP_TEMPLATES = {
    1: {
        "label": "Follow-up 1 (bump)",
        "subject": "Following up — {site_name}",
        "body": (
            "Hi,\n\n"
            "I know your inbox is busy so I will keep this short.\n\n"
            "We are still looking to collaborate with quality SaaS publishers and {site_name} remains on our list.\n\n"
            "Would love to hear back when you get a chance.\n\n"
            "Taimoor"
        ),
        "min_days": 3,
    },
    2: {
        "label": "Follow-up 2 (soft reminder)",
        "subject": "Re: collaboration with {site_name}",
        "body": (
            "Hi,\n\n"
            "Just following up — we’re still actively partnering with SaaS publishers for content collaborations.\n\n"
            "Let me know if {site_name} is open to guest contributions or placements.\n\n"
            "Thanks,\n"
            "Taimoor"
        ),
        "min_days": 6,
    },
    3: {
        "label": "Follow-up 3 (close loop)",
        "subject": "Closing the loop — {site_name}",
        "body": (
            "Hi,\n\n"
            "No worries if this isn’t relevant right now — just closing the loop from my side.\n\n"
            "Happy to reconnect later if things change.\n\n"
            "Taimoor"
        ),
        "min_days": 10,
    },
}

GMAIL_ACCOUNTS = [0, 1, 2, 3, 4]
STATUS_OPTIONS = ["New", "Sent", "Replied", "Closed"]
VERSION_POOL = ["A", "B", "C", "D"]  # rotates in this order, then loops back to A


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------

def derive_site_name(url: str) -> str:
    """Turn a raw URL/domain into a display name. Template-only, no scraping."""
    raw = url.strip()
    if not raw:
        return ""
    if "://" not in raw:
        raw = "http://" + raw
    host = urlparse(raw).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    host = host.split(":")[0]  # drop port if present
    parts = [p for p in host.split(".") if p]
    if len(parts) >= 2:
        name = parts[-2]
    elif parts:
        name = parts[0]
    else:
        name = raw
    return name.capitalize()


def build_greeting(first_name: str) -> str:
    first_name = (first_name or "").strip()
    if first_name:
        return f"Hi {first_name},"
    return "Hi,"


def generate_site_emails(site_name: str, first_name: str, ab_version: str):
    greeting = build_greeting(first_name)
    emails = []
    for key, variants in EMAIL_TEMPLATES.items():
        variant = variants[ab_version]
        emails.append(
            {
                "type_key": key,
                "type_label": variants["label"],
                "subject": variant["subject"].format(site_name=site_name),
                "body": variant["body"].format(greeting=greeting, site_name=site_name),
            }
        )
    return emails


def generate_followup_email(number: int, site_name: str):
    tpl = FOLLOWUP_TEMPLATES[number]
    return {
        "label": tpl["label"],
        "subject": tpl["subject"].format(site_name=site_name),
        "body": tpl["body"].format(site_name=site_name),
    }


def gmail_url(account, to_email, subject, body):
    account = account if account in GMAIL_ACCOUNTS else 0
    base = f"https://mail.google.com/mail/u/{account}/?view=cm&fs=1"
    params = f"&su={quote(subject)}&body={quote(body)}"
    if to_email:
        params = f"&to={quote(to_email)}" + params
    return base + params


def parse_bulk_text(text: str):
    """Parse 'url | first name | email' lines, all fields after url optional."""
    entries = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split("|")]
        url = parts[0] if len(parts) > 0 else ""
        first_name = parts[1] if len(parts) > 1 else ""
        email = parts[2] if len(parts) > 2 else ""
        if url:
            entries.append((url, first_name, email))
    return entries


def next_ab_version(db) -> str:
    count = db.execute("SELECT COUNT(*) AS c FROM sites").fetchone()["c"]
    return VERSION_POOL[count % len(VERSION_POOL)]


def followup_status(site_row):
    """Determine the next eligible follow-up (if any) for a site row."""
    status = site_row["status"]
    followup_count = site_row["followup_count"]
    sent_date = site_row["sent_date"]

    if status in ("Replied", "Closed"):
        return {"available": False, "reason": status, "next_number": None}

    if not sent_date:
        return {"available": False, "reason": "not_sent", "next_number": None}

    if followup_count >= 3:
        return {"available": False, "reason": "exhausted", "next_number": None}

    next_number = followup_count + 1
    min_days = FOLLOWUP_TEMPLATES[next_number]["min_days"]
    days_elapsed = (date.today() - date.fromisoformat(sent_date)).days

    if days_elapsed >= min_days:
        return {
            "available": True,
            "next_number": next_number,
            "days_elapsed": days_elapsed,
        }
    else:
        return {
            "available": False,
            "reason": "waiting",
            "next_number": next_number,
            "days_remaining": min_days - days_elapsed,
            "days_elapsed": days_elapsed,
        }


def serialize_site(row):
    site = dict(row)
    site["emails"] = generate_site_emails(
        site["site_name"], site["editor_name"], site["ab_version"]
    )
    fu = followup_status(row)
    site["followup"] = fu
    if fu.get("next_number"):
        site["followup_email"] = generate_followup_email(
            fu["next_number"], site["site_name"]
        )
    else:
        site["followup_email"] = None
    return site


# ----------------------------------------------------------------------------
# ROUTES
# ----------------------------------------------------------------------------

@app.route("/")
def index():
    db = get_db()
    rows = db.execute("SELECT * FROM sites ORDER BY id DESC").fetchall()
    sites = [serialize_site(r) for r in rows]

    total = len(sites)
    sent_count = sum(1 for s in sites if s["status"] in ("Sent", "Replied", "Closed"))
    replied_count = sum(1 for s in sites if s["status"] == "Replied")
    closed_count = sum(1 for s in sites if s["status"] == "Closed")

    return render_template(
        "index.html",
        sites=sites,
        gmail_accounts=GMAIL_ACCOUNTS,
        status_options=STATUS_OPTIONS,
        stats={
            "total": total,
            "sent": sent_count,
            "replied": replied_count,
            "closed": closed_count,
        },
    )


@app.route("/add", methods=["POST"])
def add_sites():
    db = get_db()
    mode = request.form.get("mode", "single")
    entries = []

    if mode == "bulk":
        text = request.form.get("bulk_text", "")
        entries = parse_bulk_text(text)
    else:
        url = request.form.get("url", "").strip()
        first_name = request.form.get("first_name", "").strip()
        email = request.form.get("editor_email", "").strip()
        if url:
            entries.append((url, first_name, email))

    now = datetime.now(timezone.utc).isoformat()
    for url, first_name, email in entries:
        site_name = derive_site_name(url)
        ab = next_ab_version(db)
        db.execute(
            """INSERT INTO sites (site_name, url, editor_name, editor_email, ab_version, status, created_at)
               VALUES (?, ?, ?, ?, ?, 'New', ?)""",
            (site_name, url, first_name, email, ab, now),
        )
        db.commit()  # commit per row so ab rotation count updates correctly

    return redirect_back()


@app.route("/status/<int:site_id>", methods=["POST"])
def update_status(site_id):
    db = get_db()
    new_status = request.json.get("status") if request.is_json else request.form.get("status")
    if new_status not in STATUS_OPTIONS:
        return jsonify({"ok": False, "error": "invalid status"}), 400

    row = db.execute("SELECT * FROM sites WHERE id = ?", (site_id,)).fetchone()
    if not row:
        return jsonify({"ok": False, "error": "not found"}), 404

    sent_date = row["sent_date"]
    if new_status == "Sent" and not sent_date:
        sent_date = date.today().isoformat()

    db.execute(
        "UPDATE sites SET status = ?, sent_date = ? WHERE id = ?",
        (new_status, sent_date, site_id),
    )
    db.commit()

    row = db.execute("SELECT * FROM sites WHERE id = ?", (site_id,)).fetchone()
    return jsonify({"ok": True, "site": serialize_site(row)})


@app.route("/followup/<int:site_id>/mark", methods=["POST"])
def mark_followup_sent(site_id):
    db = get_db()
    row = db.execute("SELECT * FROM sites WHERE id = ?", (site_id,)).fetchone()
    if not row:
        return jsonify({"ok": False, "error": "not found"}), 404

    fu = followup_status(row)
    if not fu.get("available"):
        return jsonify({"ok": False, "error": "follow-up not yet available"}), 400

    db.execute(
        "UPDATE sites SET followup_count = followup_count + 1 WHERE id = ?",
        (site_id,),
    )
    db.commit()

    row = db.execute("SELECT * FROM sites WHERE id = ?", (site_id,)).fetchone()
    return jsonify({"ok": True, "site": serialize_site(row)})


@app.route("/delete/<int:site_id>", methods=["POST"])
def delete_site(site_id):
    db = get_db()
    db.execute("DELETE FROM sites WHERE id = ?", (site_id,))
    db.commit()
    return redirect_back()


@app.route("/gmail-url")
def gmail_url_endpoint():
    """Builds a Gmail compose URL on demand (used by the frontend for the account picker)."""
    account = request.args.get("account", "0")
    try:
        account = int(account)
    except ValueError:
        account = 0
    to_email = request.args.get("to", "")
    subject = request.args.get("subject", "")
    body = request.args.get("body", "")
    return jsonify({"url": gmail_url(account, to_email, subject, body)})


def redirect_back():
    return redirect(url_for("index"))


# ----------------------------------------------------------------------------

init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
