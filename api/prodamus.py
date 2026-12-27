"""
Vercel Serverless Function: Prodamus payment webhook -> Telegram 1-time invite link.

Required Environment Variables in Vercel:
- PRODAMUS_SECRET_KEY : Secret key from Prodamus cabinet
- BOT_TOKEN           : Telegram bot token (@Mr_Romakaifa_Bot)
- WORKSHOP_GROUP_ID   : Numeric ID of private workshop group/channel (e.g. -100xxxxxxxxxx)
- ADMIN_ID            : Admin Telegram ID for sale notifications (optional, e.g. 472884106)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler
from typing import Any, Dict, List


def _parse_php_qs(raw_body: str) -> Dict[str, Any]:
    """Parse PHP-style x-www-form-urlencoded keys like products[0][name]=foo into nested dicts/lists."""
    pairs = urllib.parse.parse_qsl(raw_body, keep_blank_values=True)
    root: Dict[str, Any] = {}

    for key, val in pairs:
        if "[" not in key:
            root[key] = val
            continue
        parts = re.findall(r"[^\[\]]+", key)
        if not parts:
            continue
        cur: Any = root
        for idx, part in enumerate(parts[:-1]):
            next_part = parts[idx + 1]
            is_next_list = next_part.isdigit()
            if isinstance(cur, list):
                p_idx = int(part)
                while len(cur) <= p_idx:
                    cur.append([] if is_next_list else {})
                cur = cur[p_idx]
            else:
                if part not in cur:
                    cur[part] = [] if is_next_list else {}
                cur = cur[part]
        last = parts[-1]
        if isinstance(cur, list):
            p_idx = int(last)
            while len(cur) <= p_idx:
                cur.append("")
            cur[p_idx] = val
        else:
            cur[last] = val
    return root


def _normalize_for_sign(obj: Any) -> Any:
    """Recursively cast scalars to str and sort dict keys (matching PHP Prodamus Hmac::create)."""
    if isinstance(obj, dict):
        return {str(k): _normalize_for_sign(v) for k, v in sorted(obj.items(), key=lambda x: str(x[0]))}
    if isinstance(obj, list):
        return [_normalize_for_sign(v) for v in obj]
    if obj is None:
        return ""
    return str(obj)


def verify_prodamus_sign(data: Dict[str, Any], received_sign: str, secret_key: str) -> bool:
    if not received_sign or not secret_key:
        return False
    clean = {k: v for k, v in data.items() if k.lower() != "sign"}
    normalized = _normalize_for_sign(clean)
    payload = json.dumps(normalized, ensure_ascii=False, separators=(",", ":")).replace("/", "\\/")
    expected = hmac.new(secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.lower(), received_sign.strip().lower())


def tg_api(bot_token: str, method: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = f"https://api.telegram.org/bot{bot_token}/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def create_one_time_invite(bot_token: str, chat_id: str, order_id: str) -> str:
    res = tg_api(
        bot_token,
        "createChatInviteLink",
        {
            "chat_id": int(chat_id) if chat_id.lstrip("-").isdigit() else chat_id,
            "member_limit": 1,
            "name": f"Order #{order_id}"[:32],
        },
    )
    if not res.get("ok"):
        raise RuntimeError(f"Telegram createChatInviteLink failed: {res}")
    return str(res["result"]["invite_link"])


def send_tg_message(bot_token: str, chat_id: Any, text: str) -> None:
    tg_api(
        bot_token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
    )


def extract_tg_user_id(data: Dict[str, Any]) -> int | None:
    for field in ("customer_extra", "order_num", "_param_tg_id"):
        raw = str(data.get(field) or "")
        m = re.search(r"tg[_:]?(\d{5,15})", raw)
        if m:
            return int(m.group(1))
    return None


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "service": "prodamus-webhook"}).encode("utf-8"))

    def do_POST(self) -> None:
        secret_key = os.environ.get("PRODAMUS_SECRET_KEY", "").strip()
        bot_token = os.environ.get("BOT_TOKEN", "").strip()
        group_id = os.environ.get("WORKSHOP_GROUP_ID", "").strip()
        admin_id = os.environ.get("ADMIN_ID", "").strip()

        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length).decode("utf-8", errors="replace")
        content_type = (self.headers.get("Content-Type") or "").lower()

        if "application/json" in content_type:
            try:
                data = json.loads(raw_body)
            except Exception:
                data = {}
        else:
            data = _parse_php_qs(raw_body)

        received_sign = self.headers.get("Sign") or self.headers.get("sign") or str(data.get("sign") or "")
        if not verify_prodamus_sign(data, received_sign, secret_key):
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b"Invalid signature")
            return

        status = str(data.get("payment_status") or "").lower()
        order_id = str(data.get("order_id") or data.get("order_num") or "unknown")
        amount = str(data.get("sum") or "")
        email = str(data.get("customer_email") or "")
        phone = str(data.get("customer_phone") or "")

        if status != "success":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK (ignored status)")
            return

        tg_uid = extract_tg_user_id(data)
        invite_link = ""
        error_note = ""

        if bot_token and group_id:
            try:
                invite_link = create_one_time_invite(bot_token, group_id, order_id)
                if tg_uid:
                    send_tg_message(
                        bot_token,
                        tg_uid,
                        "<b>Оплата прошла успешно! Добро пожаловать на воркшоп 🔥</b>\n\n"
                        f"Вот твоя персональная одноразовая ссылка в закрытую группу:\n{invite_link}\n\n"
                        "<i>Ссылка сработает ровно 1 раз — заходи прямо сейчас и начинай с первого урока.</i>",
                    )
            except Exception as exc:
                error_note = f"\n⚠️ Ошибка Telegram API: {exc}"

        if bot_token and admin_id and admin_id.isdigit():
            try:
                buyer_info = f"TG ID: <code>{tg_uid}</code> (ссылка отправлена в ЛС)" if tg_uid else "Покупка с сайта (без TG ID)"
                send_tg_message(
                    bot_token,
                    int(admin_id),
                    f"<b>💰 Новая оплата воркшопа!</b>\n"
                    f"Заказ: <code>#{order_id}</code> | Сумма: <b>{amount} ₽</b>\n"
                    f"{buyer_info}\n"
                    f"Email: <code>{email or '—'}</code> | Тел: <code>{phone or '—'}</code>\n"
                    f"Одноразовая ссылка: {invite_link or '—'}{error_note}",
                )
            except Exception:
                pass

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
