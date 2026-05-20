# MailForge 📬

A dynamic, production-ready Python email sending service built with Flask.
Accepts JSON from any remote origin, renders beautiful HTML emails, and delivers them via SMTP.

---

## Why Python over PHP?

| Concern | Python (Flask) | PHP |
|---|---|---|
| CORS handling | `flask-cors` one-liner | Manual headers every request |
| JSON parsing | `request.get_json()` | `json_decode(file_get_contents('php://input'))` |
| Email libraries | stdlib `smtplib` + `email.mime` | PHPMailer (external dep) |
| Maintainability | Clean, modern, typed | Verbose, error-prone |
| Deployment | Gunicorn + any cloud | Apache/Nginx + PHP-FPM |
| Async future | FastAPI migration trivial | Full rewrite needed |

---

## Quick Start

```bash
# 1. Clone / copy files
cd mail-service

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env with your SMTP credentials

# 4. Run (development)
python app.py

# 5. Run (production)
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## API Reference

### `POST /api/send`

Send an email. All field detection is automatic — just include what you have.

**Headers**
```
Content-Type: application/json
X-API-Key: your-api-key        (if API_KEY is set in .env)
```

---

### Required Fields

| Field | Type | Description |
|---|---|---|
| `recipient_email` | string | Where to deliver the email |
| `sender_name` | string | Display name of the sender |
| `sender_email` | string | Reply-to address |
| `subject` | string | Email subject line |

---

### Optional Fields

| Field | Type | Description |
|---|---|---|
| `message` | string | Body text or HTML content |
| `template` | string | `"contact"` / `"order"` / `"inquiry"` / `"newsletter"` |
| `company` | string | Sender's company |
| `phone` | string | Sender's phone number |
| `order_id` | string/number | Order reference number |
| `currency` | string | e.g. `"KES"`, `"USD"`, `"EUR"` (default: `"USD"`) |
| `cart_items` | array | See cart items schema below |
| `subtotal` | number | Cart subtotal |
| `discount` | number | Discount amount |
| `shipping` | number | Shipping cost |
| `total` | number | Grand total |
| `metadata` | object | Any extra key/value pairs to display |
| `brand` | object | Branding overrides (name, color, logo, website) |

---

### Cart Item Schema

```json
{
  "name": "Product Name",
  "qty": 2,
  "price": 1500.00,
  "image_url": "https://...",    // optional
  "variant": "Size: L / Red"     // optional
}
```

---

### Brand Schema

```json
{
  "name": "My Store",
  "color": "#2563eb",
  "logo_url": "https://mystore.com/logo.png",
  "website": "https://mystore.com"
}
```

---

## Example Payloads

### 1. Simple Contact Form

```json
{
  "recipient_email": "admin@yoursite.com",
  "sender_name": "Alice Mwangi",
  "sender_email": "alice@example.com",
  "subject": "Hello from your website",
  "message": "Hi! I wanted to reach out about your services."
}
```

---

### 2. Order Confirmation (with cart)

```json
{
  "recipient_email": "orders@yourstore.com",
  "sender_name": "Brian Otieno",
  "sender_email": "brian@example.com",
  "subject": "New Order #1042",
  "order_id": "1042",
  "currency": "KES",
  "phone": "+254 712 345 678",
  "cart_items": [
    { "name": "Leather Sneakers", "qty": 1, "price": 4500, "variant": "Size 42" },
    { "name": "Canvas Tote Bag",  "qty": 2, "price": 1200 }
  ],
  "subtotal": 6900,
  "discount": 500,
  "shipping": 300,
  "total": 6700,
  "brand": {
    "name": "UrbanKicks",
    "color": "#0f172a",
    "website": "https://urbankicks.co.ke"
  }
}
```

---

### 3. Detailed Inquiry (custom metadata)

```json
{
  "recipient_email": "sales@yourcompany.com",
  "sender_name": "Carol Njeri",
  "sender_email": "carol@corp.com",
  "subject": "Enterprise Plan Inquiry",
  "company": "Acme Corp",
  "phone": "+254 700 111 222",
  "message": "We need a solution for 500 users.",
  "metadata": {
    "Team Size": "500",
    "Industry": "Finance",
    "Budget": "KES 2M/year",
    "Timeline": "Q3 2026"
  }
}
```

---

### 4. JavaScript / Fetch Usage

```javascript
const response = await fetch("https://your-api.com/api/send", {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "X-API-Key": "your-api-key"
  },
  body: JSON.stringify({
    recipient_email: "admin@shop.com",
    sender_name: form.name,
    sender_email: form.email,
    subject: "New Order",
    cart_items: cartItems,
    total: cartTotal,
    currency: "KES"
  })
});

const result = await response.json();
// { "success": true, "message": "Email sent successfully" }
```

---

## CORS Configuration

Set `ALLOWED_ORIGINS` in your `.env`:

```env
# Allow everything (development only)
ALLOWED_ORIGINS=*

# Restrict to specific origins (production)
ALLOWED_ORIGINS=https://myapp.com,https://shop.myapp.com
```

The service also correctly handles `OPTIONS` preflight requests automatically.

---

## Health Check

```
GET /api/health
→ { "status": "ok", "service": "MailForge", "time": "2026-05-20T10:00:00" }
```

---

## SMTP Provider Examples

| Provider | SMTP_HOST | SMTP_PORT |
|---|---|---|
| Gmail | smtp.gmail.com | 587 |
| Outlook/Hotmail | smtp-mail.outlook.com | 587 |
| SendGrid | smtp.sendgrid.net | 587 |
| Mailgun | smtp.mailgun.org | 587 |
| Amazon SES | email-smtp.us-east-1.amazonaws.com | 587 |

> **Gmail users**: Enable 2FA then generate an [App Password](https://myaccount.google.com/apppasswords). Never use your real password.

---

## Production Deployment (Ubuntu + Nginx)

```bash
# Install
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 127.0.0.1:5000 app:app

# Nginx config snippet
location /api/ {
    proxy_pass http://127.0.0.1:5000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

Or deploy to **Railway**, **Render**, **Heroku**, or **Fly.io** — all support Python/Flask natively.