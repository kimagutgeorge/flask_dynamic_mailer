"""
template_engine.py
Builds beautiful, responsive HTML emails from a dynamic payload dict.
Auto-detects template type or uses the caller-specified one.
"""

from datetime import datetime


# ──────────────────────────────────────────────
# Public entry point
# ──────────────────────────────────────────────
def build_email_html(data: dict) -> str:
    template = data.get("template") or _detect_template(data)
    brand    = data.get("brand", {})

    if template == "order":
        body = _order_body(data)
    elif template == "inquiry":
        body = _inquiry_body(data)
    elif template == "newsletter":
        body = _newsletter_body(data)
    else:
        body = _contact_body(data)

    return _wrap(body, brand, data)


# ──────────────────────────────────────────────
# Template auto-detection
# ──────────────────────────────────────────────
def _detect_template(data: dict) -> str:
    if data.get("cart_items") or data.get("order_id") or data.get("total"):
        return "order"
    if data.get("metadata") and len(data["metadata"]) > 2:
        return "inquiry"
    return "contact"


# ──────────────────────────────────────────────
# Template bodies
# ──────────────────────────────────────────────
def _contact_body(data: dict) -> str:
    message = data.get("message", "No message provided.")
    phone   = data.get("phone", "")
    company = data.get("company", "")

    meta_rows = ""
    if phone:
        meta_rows += _meta_row("📞 Phone", phone)
    if company:
        meta_rows += _meta_row("🏢 Company", company)
    if data.get("metadata"):
        for k, v in data["metadata"].items():
            meta_rows += _meta_row(k, str(v))

    return f"""
    <div class="greeting">
        <p>You have received a new message.</p>
    </div>

    <div class="sender-card">
        <div class="avatar">{data['sender_name'][0].upper()}</div>
        <div class="sender-info">
            <strong>{_esc(data['sender_name'])}</strong>
            <a href="mailto:{_esc(data['sender_email'])}">{_esc(data['sender_email'])}</a>
        </div>
    </div>

    <div class="section-label">Message</div>
    <div class="message-box">
        {_esc(message).replace(chr(10), "<br>")}
    </div>

    {"<div class='section-label'>Details</div><table class='meta-table'>" + meta_rows + "</table>" if meta_rows else ""}

    <div class="reply-btn-wrap">
        <a href="mailto:{_esc(data['sender_email'])}?subject=Re: {_esc(data['subject'])}" class="cta-btn">
            Reply to {_esc(data['sender_name'])}
        </a>
    </div>
    """


def _order_body(data: dict) -> str:
    currency   = data.get("currency", "USD")
    order_id   = data.get("order_id", "")
    cart_items = data.get("cart_items", [])
    subtotal   = data.get("subtotal")
    discount   = data.get("discount")
    shipping   = data.get("shipping")
    total      = data.get("total")
    message    = data.get("message", "")
    phone      = data.get("phone", "")
    company    = data.get("company", "")

    order_header = ""
    if order_id:
        order_header = f'<div class="order-id">Order <span>#{_esc(str(order_id))}</span></div>'

    items_html = ""
    for item in cart_items:
        img_html = ""
        if item.get("image_url"):
            img_html = f'<img src="{_esc(item["image_url"])}" alt="{_esc(item.get("name",""))}" class="item-img">'
        else:
            img_html = f'<div class="item-img-placeholder">{_esc(item.get("name","?"))[0].upper()}</div>'

        qty   = item.get("qty", 1)
        price = item.get("price", 0)
        try:
            line_total = float(qty) * float(price)
            line_str   = f"{currency} {line_total:,.2f}"
            price_str  = f"{currency} {float(price):,.2f}"
        except Exception:
            line_str  = str(price)
            price_str = str(price)

        items_html += f"""
        <tr class="item-row">
            <td class="item-img-cell">{img_html}</td>
            <td class="item-name-cell">
                <strong>{_esc(item.get('name', 'Item'))}</strong>
                {"<span class='item-variant'>" + _esc(str(item['variant'])) + "</span>" if item.get('variant') else ""}
            </td>
            <td class="item-qty-cell">×{qty}</td>
            <td class="item-price-cell">{price_str}</td>
            <td class="item-total-cell">{line_str}</td>
        </tr>"""

    totals_html = ""
    if subtotal is not None:
        totals_html += _total_row("Subtotal", f"{currency} {float(subtotal):,.2f}")
    if discount is not None:
        totals_html += _total_row("Discount", f"− {currency} {float(discount):,.2f}", cls="discount")
    if shipping is not None:
        totals_html += _total_row("Shipping", f"{currency} {float(shipping):,.2f}")
    if total is not None:
        totals_html += _total_row("Total", f"{currency} {float(total):,.2f}", cls="grand-total")

    sender_meta = ""
    if phone:
        sender_meta += f"<span>📞 {_esc(phone)}</span>"
    if company:
        sender_meta += f"<span>🏢 {_esc(company)}</span>"
    if data.get("metadata"):
        for k, v in data["metadata"].items():
            sender_meta += f"<span>• {_esc(k)}: {_esc(str(v))}</span>"

    msg_section = ""
    if message:
        msg_section = f"""
        <div class="section-label">Note from customer</div>
        <div class="message-box">{_esc(message).replace(chr(10), "<br>")}</div>"""

    return f"""
    <div class="greeting">
        <p>A new order has been placed. Here's the summary.</p>
    </div>

    <div class="sender-card">
        <div class="avatar">{data['sender_name'][0].upper()}</div>
        <div class="sender-info">
            <strong>{_esc(data['sender_name'])}</strong>
            <a href="mailto:{_esc(data['sender_email'])}">{_esc(data['sender_email'])}</a>
            {"<div class='sender-meta'>" + sender_meta + "</div>" if sender_meta else ""}
        </div>
    </div>

    {order_header}

    {"<div class='section-label'>Order Items</div>" if items_html else ""}
    {f"""
    <div class="cart-table-wrap">
        <table class="cart-table">
            <thead>
                <tr>
                    <th colspan="2">Product</th>
                    <th>Qty</th>
                    <th>Price</th>
                    <th>Total</th>
                </tr>
            </thead>
            <tbody>{items_html}</tbody>
        </table>
    </div>""" if items_html else ""}

    {f"""
    <table class="totals-table">
        {totals_html}
    </table>""" if totals_html else ""}

    {msg_section}

    <div class="reply-btn-wrap">
        <a href="mailto:{_esc(data['sender_email'])}?subject=Re: {_esc(data['subject'])}" class="cta-btn">
            Contact Customer
        </a>
    </div>
    """


def _inquiry_body(data: dict) -> str:
    message = data.get("message", "")
    phone   = data.get("phone", "")
    company = data.get("company", "")

    meta_rows = ""
    if phone:
        meta_rows += _meta_row("📞 Phone", phone)
    if company:
        meta_rows += _meta_row("🏢 Company", company)
    if data.get("metadata"):
        for k, v in data["metadata"].items():
            meta_rows += _meta_row(k, str(v))

    return f"""
    <div class="greeting">
        <p>You have received a new inquiry.</p>
    </div>

    <div class="sender-card">
        <div class="avatar">{data['sender_name'][0].upper()}</div>
        <div class="sender-info">
            <strong>{_esc(data['sender_name'])}</strong>
            <a href="mailto:{_esc(data['sender_email'])}">{_esc(data['sender_email'])}</a>
        </div>
    </div>

    {"<div class='section-label'>Inquiry Details</div><table class='meta-table'>" + meta_rows + "</table>" if meta_rows else ""}

    {"<div class='section-label'>Message</div><div class='message-box'>" + _esc(message).replace(chr(10),"<br>") + "</div>" if message else ""}

    <div class="reply-btn-wrap">
        <a href="mailto:{_esc(data['sender_email'])}?subject=Re: {_esc(data['subject'])}" class="cta-btn">
            Respond to Inquiry
        </a>
    </div>
    """


def _newsletter_body(data: dict) -> str:
    message = data.get("message", "No content.")
    return f"""
    <div class="newsletter-body">
        {message}
    </div>
    """


# ──────────────────────────────────────────────
# Global HTML wrapper (header + footer + CSS)
# ──────────────────────────────────────────────
def _wrap(body: str, brand: dict, data: dict) -> str:
    brand_name    = _esc(brand.get("name", "MailForge"))
    brand_color   = brand.get("color", "#1a1a2e")
    brand_website = brand.get("website", "#")
    brand_logo    = brand.get("logo_url", "")
    year          = datetime.utcnow().year

    logo_html = (f'<img src="{_esc(brand_logo)}" alt="{brand_name}" class="brand-logo">'
                 if brand_logo else f'<span class="brand-text">{brand_name}</span>')

    accent_light = _lighten(brand_color)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_esc(data.get('subject', 'Email'))}</title>
<style>
  /* ── Reset ── */
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #f0f2f5; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
         color: #1a1a2e; -webkit-font-smoothing: antialiased; }}

  /* ── Outer wrapper ── */
  .email-outer {{ padding: 32px 16px; background: #f0f2f5; }}
  .email-container {{ max-width: 620px; margin: 0 auto; background: #ffffff;
                      border-radius: 16px; overflow: hidden;
                      box-shadow: 0 4px 24px rgba(0,0,0,0.10); }}

  /* ── Header ── */
  .email-header {{ background: {brand_color}; padding: 32px 40px; text-align: center;
                   position: relative; overflow: hidden; }}
  .email-header::before {{ content: ''; position: absolute; top: -40px; right: -40px;
                            width: 160px; height: 160px; border-radius: 50%;
                            background: rgba(255,255,255,0.07); }}
  .email-header::after  {{ content: ''; position: absolute; bottom: -30px; left: -30px;
                            width: 120px; height: 120px; border-radius: 50%;
                            background: rgba(255,255,255,0.05); }}
  .brand-logo  {{ max-height: 48px; max-width: 200px; object-fit: contain; }}
  .brand-text  {{ font-size: 24px; font-weight: 700; color: #fff; letter-spacing: 1px; }}
  .email-subject {{ margin-top: 14px; color: rgba(255,255,255,0.88); font-size: 15px;
                    font-weight: 400; letter-spacing: 0.3px; }}

  /* ── Body ── */
  .email-body {{ padding: 36px 40px; }}

  /* ── Greeting ── */
  .greeting p {{ font-size: 15px; color: #555; line-height: 1.6; margin-bottom: 24px; }}

  /* ── Sender card ── */
  .sender-card {{ display: flex; align-items: center; gap: 16px;
                  background: {accent_light}; border-radius: 12px;
                  padding: 16px 20px; margin-bottom: 28px;
                  border-left: 4px solid {brand_color}; }}
  .avatar {{ width: 46px; height: 46px; border-radius: 50%; background: {brand_color};
             color: #fff; display: flex; align-items: center; justify-content: center;
             font-size: 20px; font-weight: 700; flex-shrink: 0; }}
  .sender-info {{ display: flex; flex-direction: column; gap: 3px; }}
  .sender-info strong {{ font-size: 16px; color: #1a1a2e; }}
  .sender-info a {{ font-size: 13px; color: {brand_color}; text-decoration: none; }}
  .sender-meta {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }}
  .sender-meta span {{ font-size: 12px; color: #666; background: rgba(0,0,0,0.06);
                        padding: 2px 8px; border-radius: 20px; }}

  /* ── Order ID ── */
  .order-id {{ font-size: 13px; color: #888; margin-bottom: 16px; }}
  .order-id span {{ font-weight: 700; color: {brand_color}; font-size: 15px; }}

  /* ── Section label ── */
  .section-label {{ font-size: 11px; font-weight: 700; letter-spacing: 1.2px;
                    text-transform: uppercase; color: #999; margin: 24px 0 10px; }}

  /* ── Message box ── */
  .message-box {{ background: #f8f9fc; border-radius: 10px; padding: 18px 20px;
                  font-size: 14.5px; line-height: 1.75; color: #333;
                  border: 1px solid #e8eaf0; margin-bottom: 4px; }}

  /* ── Meta table ── */
  .meta-table {{ width: 100%; border-collapse: collapse; margin-bottom: 4px; }}
  .meta-table tr {{ border-bottom: 1px solid #f0f0f0; }}
  .meta-table tr:last-child {{ border-bottom: none; }}
  .meta-table td {{ padding: 10px 4px; font-size: 14px; }}
  .meta-table .meta-key {{ color: #888; font-weight: 600; width: 38%; padding-right: 12px; }}
  .meta-table .meta-val {{ color: #222; }}

  /* ── Cart table ── */
  .cart-table-wrap {{ overflow-x: auto; border-radius: 10px; border: 1px solid #e8eaf0; margin-bottom: 4px; }}
  .cart-table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  .cart-table thead tr {{ background: {brand_color}; color: #fff; }}
  .cart-table thead th {{ padding: 12px 14px; text-align: left; font-weight: 600;
                          font-size: 12px; letter-spacing: 0.5px; white-space: nowrap; }}
  .cart-table tbody .item-row {{ border-bottom: 1px solid #f0f2f5; }}
  .cart-table tbody .item-row:last-child {{ border-bottom: none; }}
  .cart-table tbody .item-row:nth-child(even) {{ background: #fafbfd; }}
  .item-img-cell {{ padding: 12px 10px 12px 14px; width: 52px; }}
  .item-img   {{ width: 42px; height: 42px; border-radius: 8px; object-fit: cover;
                  border: 1px solid #eee; }}
  .item-img-placeholder {{ width: 42px; height: 42px; border-radius: 8px;
                            background: {accent_light}; color: {brand_color};
                            display: flex; align-items: center; justify-content: center;
                            font-weight: 700; font-size: 16px; border: 1px solid #dde; }}
  .item-name-cell {{ padding: 12px 10px; }}
  .item-name-cell strong {{ display: block; color: #1a1a2e; }}
  .item-variant {{ font-size: 12px; color: #999; }}
  .item-qty-cell, .item-price-cell, .item-total-cell {{ padding: 12px 14px;
                                                          white-space: nowrap; color: #444; }}
  .item-total-cell {{ font-weight: 600; color: #1a1a2e; }}

  /* ── Totals table ── */
  .totals-table {{ width: 100%; border-collapse: collapse; margin: 20px 0 4px; }}
  .totals-table td {{ padding: 8px 4px; font-size: 14px; }}
  .totals-table .t-label {{ color: #888; }}
  .totals-table .t-value {{ text-align: right; font-weight: 500; color: #333; }}
  .totals-table .discount .t-value {{ color: #22a55a; }}
  .totals-table .grand-total td {{ border-top: 2px solid {brand_color};
                                    padding-top: 12px; font-size: 16px;
                                    font-weight: 700; color: {brand_color}; }}

  /* ── CTA button ── */
  .reply-btn-wrap {{ text-align: center; margin-top: 32px; }}
  .cta-btn {{ display: inline-block; background: {brand_color}; color: #fff !important;
               padding: 13px 32px; border-radius: 30px; font-size: 14px; font-weight: 600;
               text-decoration: none; letter-spacing: 0.4px;
               box-shadow: 0 4px 14px rgba(0,0,0,0.18); transition: opacity 0.2s; }}

  /* ── Newsletter body ── */
  .newsletter-body {{ font-size: 15px; line-height: 1.8; color: #333; }}

  /* ── Footer ── */
  .email-footer {{ background: #1a1a2e; padding: 24px 40px; text-align: center; }}
  .email-footer p {{ font-size: 12px; color: rgba(255,255,255,0.45); line-height: 1.7; }}
  .email-footer a {{ color: rgba(255,255,255,0.65); text-decoration: none; }}

  /* ── Responsive ── */
  @media (max-width: 480px) {{
    .email-body {{ padding: 24px 20px; }}
    .email-header {{ padding: 24px 20px; }}
    .sender-card {{ flex-direction: column; align-items: flex-start; }}
    .cart-table thead th:nth-child(4),
    .cart-table tbody td:nth-child(4) {{ display: none; }}
  }}
</style>
</head>
<body>
<div class="email-outer">
  <div class="email-container">

    <!-- Header -->
    <div class="email-header">
      {logo_html}
      <div class="email-subject">{_esc(data.get('subject', ''))}</div>
    </div>

    <!-- Body -->
    <div class="email-body">
      {body}
    </div>

    <!-- Footer -->
    <div class="email-footer">
      <p>
        Sent via <a href="{brand_website}">{brand_name}</a> &nbsp;·&nbsp;
        {year} &nbsp;·&nbsp; This email was generated automatically.
      </p>
    </div>

  </div>
</div>
</body>
</html>"""


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────
def _esc(s: str) -> str:
    """HTML-escape a value."""
    return (str(s)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;"))


def _meta_row(key: str, val: str) -> str:
    return f'<tr><td class="meta-key">{_esc(key)}</td><td class="meta-val">{_esc(val)}</td></tr>'


def _total_row(label: str, value: str, cls: str = "") -> str:
    return f'<tr class="{cls}"><td class="t-label">{label}</td><td class="t-value">{value}</td></tr>'


def _lighten(hex_color: str) -> str:
    """Return a very light tint of the brand color for backgrounds."""
    try:
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r = int(r + (255 - r) * 0.92)
        g = int(g + (255 - g) * 0.92)
        b = int(b + (255 - b) * 0.92)
        return f"#{r:02x}{g:02x}{b:02x}"
    except Exception:
        return "#f0f4ff"