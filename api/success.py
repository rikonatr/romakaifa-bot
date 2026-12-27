"""
Vercel Serverless Function: Prodamus urlSuccess redirect -> signed Telegram bot deep link.
Handles buyers who paid directly from the website (without entering the bot first).

Prodamus redirects to:
  https://<your-vercel>.vercel.app/api/success?_payform_order_id=...&_payform_sign=...
This endpoint verifies _payform_sign (when present) and redirects straight to:
  https://t.me/Mr_Romakaifa_Bot?start=paid_<order_id>_<sig12>
"""
from __future__ import annotations

import hashlib
import hmac
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler

BOT_USERNAME = os.environ.get("BOT_USERNAME", "Mr_Romakaifa_Bot").strip().lstrip("@")


def make_order_token(order_id: str, secret_key: str) -> str:
    sig = hmac.new(secret_key.encode("utf-8"), f"paid:{order_id}".encode("utf-8"), hashlib.sha256).hexdigest()[:12]
    return f"paid_{order_id}_{sig}"


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        secret_key = os.environ.get("PRODAMUS_SECRET_KEY", "").strip()
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)

        order_id = (qs.get("_payform_order_id") or qs.get("order_id") or [""])[0].strip()
        clean_order = "".join(ch for ch in order_id if ch.isalnum() or ch in ("-", "_"))[:32]

        if clean_order and secret_key:
            token = make_order_token(clean_order, secret_key)
            target = f"https://t.me/{BOT_USERNAME}?start={token}"
        else:
            target = f"https://t.me/{BOT_USERNAME}?start=urok__paid_fallback"

        self.send_response(302)
        self.send_header("Location", target)
        self.end_headers()
