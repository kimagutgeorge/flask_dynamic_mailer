"""
MailForge - Dynamic Email Sending Service
Accepts JSON payloads from remote origins and sends beautifully formatted emails.
"""

import smtplib
import os
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime
from functools import wraps

from flask import Flask, request, jsonify
from flask_cors import CORS

from template_engine import build_email_html

# ──────────────────────────────────────────────
# App Setup
# ──────────────────────────────────────────────
app = Flask(__name__)

# CORS: allow all origins by default; restrict via ALLOWED_ORIGINS env var
allowed_origins = os.getenv("ALLOWED_ORIGINS", "*")
if allowed_origins != "*":
    allowed_origins = [o.strip() for o in allowed_origins.split(",")]

CORS(app, resources={
    r"/api/*": {
        "origins": allowed_origins,
        "methods": ["POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-API-Key"],
    }
})

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Config (environment variables)
# ──────────────────────────────────────────────
SMTP_HOST     = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT     = int(os.getenv("SMTP_PORT", 587))
SMTP_USER     = os.getenv("SMTP_USER", "")          # your sending address
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")      # app password / SMTP cred
SMTP_FROM     = os.getenv("SMTP_FROM", SMTP_USER)   # display From address
API_KEY       = os.getenv("API_KEY", "")            # optional shared secret

# ──────────────────────────────────────────────
# Auth middleware (optional API key guard)
# ──────────────────────────────────────────────
def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if API_KEY:
            key = request.headers.get("X-API-Key") or request.headers.get("Authorization", "").replace("Bearer ", "")
            if key != API_KEY:
                return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated

# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────
def send_email(to: str, subject: str, html_body: str, plain_body: str = "") -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = SMTP_FROM
    msg["To"]      = to

    if plain_body:
        msg.attach(MIMEText(plain_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(SMTP_FROM, [to], msg.as_string())

# ──────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────
@app.route("/api/send", methods=["POST", "OPTIONS"])
@require_api_key
def send():
    """
    Universal email endpoint.

    Required fields:
        recipient_email  – where to send
        sender_name      – displayed name of the person/form submitting
        sender_email     – reply-to address
        subject          – email subject

    Optional fields (all dynamic):
        message          – plain text / HTML message body
        template         – "contact" | "order" | "inquiry" | "newsletter" (default: auto-detect)
        company          – sender's company name
        phone            – sender's phone
        cart_items       – list of { name, qty, price, image_url? }
        subtotal         – order subtotal
        discount         – discount amount
        shipping         – shipping cost
        total            – grand total
        order_id         – order reference
        currency         – "USD", "KES", etc. (default: "USD")
        metadata         – dict of any extra key/value pairs to display
        brand            – { name, logo_url, color, website }
    """
    if request.method == "OPTIONS":
        return jsonify({}), 200

    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "JSON body required"}), 400

    # Validate required
    required = ["recipient_email", "sender_name", "sender_email", "subject"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 422

    recipient = data["recipient_email"]
    subject   = data["subject"]

    try:
        html_body  = build_email_html(data)
        plain_body = _build_plain(data)
        send_email(recipient, subject, html_body, plain_body)
        log.info("Email sent → %s | subject: %s", recipient, subject)
        return jsonify({"success": True, "message": "Email sent successfully"}), 200

    except smtplib.SMTPAuthenticationError:
        log.error("SMTP authentication failed")
        return jsonify({"error": "SMTP authentication failed. Check SMTP_USER and SMTP_PASSWORD."}), 500
    except smtplib.SMTPException as e:
        log.error("SMTP error: %s", e)
        return jsonify({"error": f"SMTP error: {str(e)}"}), 500
    except Exception as e:
        log.exception("Unexpected error")
        return jsonify({"error": f"Server error: {str(e)}"}), 500


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "MailForge", "time": datetime.utcnow().isoformat()}), 200


# ──────────────────────────────────────────────
# Plain text fallback
# ──────────────────────────────────────────────
def _build_plain(data: dict) -> str:
    lines = [
        f"From: {data['sender_name']} <{data['sender_email']}>",
        f"Subject: {data['subject']}",
        "",
    ]
    if data.get("message"):
        lines += [data["message"], ""]
    if data.get("cart_items"):
        lines.append("ORDER ITEMS:")
        currency = data.get("currency", "USD")
        for item in data["cart_items"]:
            lines.append(f"  • {item.get('name')} x{item.get('qty', 1)} — {currency} {item.get('price', 0)}")
        if data.get("total"):
            lines.append(f"\nTotal: {currency} {data['total']}")
    if data.get("metadata"):
        lines.append("\nADDITIONAL INFO:")
        for k, v in data["metadata"].items():
            lines.append(f"  {k}: {v}")
    return "\n".join(lines)


if __name__ == "__main__":
    app.run(debug=True, port=5000)