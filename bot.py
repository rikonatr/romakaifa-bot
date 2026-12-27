#!/usr/bin/env python3
"""
Telegram funnel bot + built-in Mini App web server for «Дядя Рома».
Features:
- UTM deep links: ?start=<magnet>__<video_slug> (e.g. ?start=agent__video1)
- Codeword fallback when user sends bare /start
- Real Telegram channel subscription gate (getChatMember)
- Per-video PDF/file delivery
- Automatic VSL teaser with Telegram Mini App button (24h timer + video + Tilda payment link)
- SQLite analytics (/stats for admin: leads, subscriptions, PDFs, Mini App opens, buy clicks per video)
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatMemberStatus, ParseMode
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "funnel.db"
CONFIG_PATH = BASE_DIR / "config.json"
MINIAPP_HTML = BASE_DIR / "miniapp" / "index.html"

load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("dyadyaroma_bot")

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID_RAW = os.environ.get("CHANNEL_ID", "").strip()
WORKSHOP_GROUP_ID_RAW = os.environ.get("WORKSHOP_GROUP_ID", "").strip()
PRODAMUS_SECRET_KEY = os.environ.get("PRODAMUS_SECRET_KEY", "").strip()
MINIAPP_URL = os.environ.get("MINIAPP_URL", "").strip()
PORT = int(os.environ.get("PORT", "8080"))
ADMIN_IDS = {
    int(x.strip())
    for x in os.environ.get("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}


def load_config() -> Dict[str, Any]:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                first_source TEXT,
                last_magnet TEXT,
                last_source TEXT,
                subscribed INTEGER DEFAULT 0,
                blocked INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Safe migration for existing databases
        cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
        if "blocked" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN blocked INTEGER DEFAULT 0")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                event TEXT,
                magnet TEXT,
                source TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS claimed_orders (
                order_id TEXT PRIMARY KEY,
                user_id INTEGER,
                invite_link TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def upsert_user(
    user_id: int,
    username: Optional[str],
    first_name: Optional[str],
    magnet: Optional[str] = None,
    source: Optional[str] = None,
    subscribed: Optional[int] = None,
) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            conn.execute(
                """
                INSERT INTO users (user_id, username, first_name, first_source, last_magnet, last_source, subscribed)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, username, first_name, source or "direct", magnet, source or "direct", subscribed or 0),
            )
        else:
            conn.execute(
                """
                UPDATE users
                SET username = COALESCE(?, username),
                    first_name = COALESCE(?, first_name),
                    last_magnet = COALESCE(?, last_magnet),
                    last_source = COALESCE(?, last_source),
                    subscribed = COALESCE(?, subscribed),
                    blocked = 0,
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
                """,
                (username, first_name, magnet, source, subscribed, user_id),
            )
        conn.commit()


def mark_user_blocked(user_id: int) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE users SET blocked = 1, updated_at = CURRENT_TIMESTAMP WHERE user_id = ?", (user_id,))
        conn.commit()


def get_broadcast_recipients(only_subscribed: bool = False) -> List[int]:
    with sqlite3.connect(DB_PATH) as conn:
        if only_subscribed:
            rows = conn.execute("SELECT user_id FROM users WHERE blocked = 0 AND subscribed = 1").fetchall()
        else:
            rows = conn.execute("SELECT user_id FROM users WHERE blocked = 0").fetchall()
    return [r[0] for r in rows]


def log_event(user_id: int, event: str, magnet: str = "", source: str = "") -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO events (user_id, event, magnet, source) VALUES (?, ?, ?, ?)",
            (user_id, event, magnet, source),
        )
        conn.commit()


def parse_start_payload(payload: Optional[str], cfg: Dict[str, Any]) -> Tuple[Optional[str], str]:
    """Parse ?start=magnet__video_slug or ?start=magnet into (magnet_key, source_slug)."""
    if not payload:
        return None, "direct"
    raw = payload.strip()
    if "__" in raw:
        m_key, src = raw.split("__", 1)
    else:
        m_key, src = raw, raw
    m_key = m_key.lower()
    if m_key in cfg["magnets"]:
        return m_key, src
    # Try matching codeword
    for k, m in cfg["magnets"].items():
        if m_key in [cw.lower() for cw in m.get("codewords", [])]:
            return k, src
    return None, src


def match_codeword(text: str, cfg: Dict[str, Any]) -> Optional[str]:
    clean = text.strip().lower()
    for k, m in cfg["magnets"].items():
        if clean == k.lower() or clean in [cw.lower() for cw in m.get("codewords", [])]:
            return k
    return None


async def is_user_subscribed(bot: Bot, user_id: int) -> bool:
    if not CHANNEL_ID_RAW or CHANNEL_ID_RAW == "-1000000000000":
        # Channel gate disabled until CHANNEL_ID is configured
        return True
    chat_id: Any = int(CHANNEL_ID_RAW) if CHANNEL_ID_RAW.lstrip("-").isdigit() else CHANNEL_ID_RAW
    try:
        member = await bot.get_chat_member(chat_id=chat_id, user_id=user_id)
        return member.status in (
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.CREATOR,
        )
    except Exception as exc:
        log.warning("get_chat_member failed for chat=%s user=%s: %s", chat_id, user_id, exc)
        return False


def build_gate_keyboard(magnet_key: str, source: str, cfg: Dict[str, Any]) -> InlineKeyboardMarkup:
    cb_data = f"chk:{magnet_key}:{source[:35]}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Да, подписан", callback_data=cb_data)],
            [InlineKeyboardButton(text="Нет, подписываюсь", url=cfg["channel_invite_url"])],
        ]
    )


def build_vsl_keyboard(user_id: int, source: str, cfg: Dict[str, Any]) -> InlineKeyboardMarkup:
    btn_text = cfg["vsl_teaser"]["button_text"]
    if MINIAPP_URL:
        sep = "&" if "?" in MINIAPP_URL else "?"
        app_url = f"{MINIAPP_URL}{sep}{urlencode({'uid': user_id, 'src': source})}"
        return InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text=btn_text, web_app=WebAppInfo(url=app_url))]]
        )
    # Fallback if MINIAPP_URL not set yet
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=btn_text, url=cfg["workshop"]["payment_url"])]]
    )


async def deliver_magnet_and_vsl(
    bot: Bot,
    chat_id: int,
    user_id: int,
    magnet_key: str,
    source: str,
    cfg: Dict[str, Any],
    show_thanks: bool = False,
) -> None:
    magnet = cfg["magnets"].get(magnet_key)
    if not magnet:
        await bot.send_message(chat_id, cfg["welcome_no_param"])
        return

    pdf_rel = magnet.get("pdf_file", "").strip()
    if pdf_rel:
        if show_thanks:
            await bot.send_message(chat_id, cfg["gate_subscribed_thanks"])
        pdf_path = BASE_DIR / pdf_rel
        if pdf_path.is_file():
            await bot.send_document(
                chat_id=chat_id,
                document=FSInputFile(pdf_path),
                caption=magnet.get("caption", ""),
            )
            log_event(user_id, "pdf_sent", magnet_key, source)
        else:
            await bot.send_message(chat_id, magnet.get("caption", "Файл скоро будет добавлен!"))

    for extra in magnet.get("extra_files", []):
        if isinstance(extra, dict):
            extra_rel = str(extra.get("file", "")).strip()
            extra_caption = str(extra.get("caption", "")).strip()
        else:
            extra_rel = str(extra).strip()
            extra_caption = ""
        extra_path = BASE_DIR / extra_rel if extra_rel else None
        if extra_path and extra_path.is_file():
            await bot.send_document(
                chat_id=chat_id,
                document=FSInputFile(extra_path),
                caption=extra_caption or None,
            )

    if magnet.get("send_vsl") and cfg["vsl_teaser"].get("enabled"):
        delay = int(cfg["vsl_teaser"].get("delay_seconds", 3)) if pdf_rel else 0
        if delay > 0:
            await asyncio.sleep(delay)
        kb = build_vsl_keyboard(user_id, source, cfg)
        media_rel = cfg["vsl_teaser"].get("media_file", "").strip()
        media_path = (BASE_DIR / media_rel) if media_rel else None
        text = cfg["vsl_teaser"]["text"]
        if media_path and media_path.is_file():
            ext = media_path.suffix.lower()
            if ext in (".mp4", ".gif"):
                await bot.send_animation(chat_id, FSInputFile(media_path), caption=text, reply_markup=kb)
            else:
                await bot.send_photo(chat_id, FSInputFile(media_path), caption=text, reply_markup=kb)
        else:
            await bot.send_message(chat_id, text, reply_markup=kb)
        log_event(user_id, "vsl_shown", magnet_key, source)


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, bot: Bot) -> None:
    cfg = load_config()
    u = message.from_user
    if not u:
        return
    raw_args = (command.args or "").strip()
    if raw_args.startswith("paid_"):
        parts = raw_args.split("_")
        if len(parts) >= 3 and PRODAMUS_SECRET_KEY and WORKSHOP_GROUP_ID_RAW:
            sig = parts[-1]
            order_id = "_".join(parts[1:-1])
            expected = hmac.new(
                PRODAMUS_SECRET_KEY.encode("utf-8"),
                f"paid:{order_id}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()[:12]
            if hmac.compare_digest(expected, sig):
                with sqlite3.connect(DB_PATH) as conn:
                    existing = conn.execute(
                        "SELECT user_id, invite_link FROM claimed_orders WHERE order_id = ?",
                        (order_id,),
                    ).fetchone()
                if existing:
                    if existing[0] == u.id:
                        await message.answer(
                            f"Доступ по заказу <code>#{order_id}</code> уже выдан — вот твоя ссылка в закрытую группу:\n{existing[1]}"
                        )
                    else:
                        await message.answer(
                            "Ссылка по этому заказу уже была активирована другим аккаунтом. "
                            "Если произошла ошибка — напиши Роману в личку: https://t.me/RomaKaifa"
                        )
                    return
                try:
                    chat_id: Any = (
                        int(WORKSHOP_GROUP_ID_RAW)
                        if WORKSHOP_GROUP_ID_RAW.lstrip("-").isdigit()
                        else WORKSHOP_GROUP_ID_RAW
                    )
                    invite = await bot.create_chat_invite_link(
                        chat_id=chat_id,
                        member_limit=1,
                        name=f"Order #{order_id}"[:32],
                    )
                    with sqlite3.connect(DB_PATH) as conn:
                        conn.execute(
                            "INSERT INTO claimed_orders (order_id, user_id, invite_link) VALUES (?, ?, ?)",
                            (order_id, u.id, invite.invite_link),
                        )
                        conn.commit()
                    log_event(u.id, "paid_access", "workshop", f"order_{order_id}")
                    await message.answer(
                        "<b>Оплата подтверждена! Добро пожаловать на воркшоп 🔥</b>\n\n"
                        f"Вот твоя персональная одноразовая ссылка в закрытую группу:\n{invite.invite_link}\n\n"
                        "<i>Ссылка сработает ровно 1 раз — заходи прямо сейчас и начинай с первого урока.</i>"
                    )
                except Exception as exc:
                    log.error("Failed to create workshop invite link: %s", exc)
                    await message.answer(
                        f"Оплата по заказу <code>#{order_id}</code> видна, но не удалось выдать ссылку автоматически. "
                        "Перешли это сообщение Роману: https://t.me/RomaKaifa"
                    )
                return

    magnet_key, source = parse_start_payload(command.args, cfg)
    upsert_user(u.id, u.username, u.first_name, magnet=magnet_key, source=source)
    log_event(u.id, "start", magnet_key or "", source)

    if not magnet_key:
        await message.answer(cfg["welcome_no_param"])
        return

    if await is_user_subscribed(bot, u.id):
        upsert_user(u.id, u.username, u.first_name, subscribed=1)
        await deliver_magnet_and_vsl(bot, message.chat.id, u.id, magnet_key, source, cfg, show_thanks=False)
    else:
        await message.answer(
            cfg["gate_prompt"],
            reply_markup=build_gate_keyboard(magnet_key, source, cfg),
        )


@dp.callback_query(F.data.startswith("chk:"))
async def cb_check_sub(callback: CallbackQuery, bot: Bot) -> None:
    cfg = load_config()
    u = callback.from_user
    parts = (callback.data or "").split(":", 2)
    magnet_key = parts[1] if len(parts) > 1 else "agent"
    source = parts[2] if len(parts) > 2 else "direct"

    if await is_user_subscribed(bot, u.id):
        await callback.answer("Подписка подтверждена!")
        upsert_user(u.id, u.username, u.first_name, subscribed=1)
        log_event(u.id, "subscribed", magnet_key, source)
        if callback.message:
            await deliver_magnet_and_vsl(
                bot, callback.message.chat.id, u.id, magnet_key, source, cfg, show_thanks=True
            )
    else:
        await callback.answer("Пока не вижу подписку в канале", show_alert=False)
        if callback.message:
            await callback.message.answer(
                cfg["gate_not_subscribed"],
                reply_markup=build_gate_keyboard(magnet_key, source, cfg),
            )


@dp.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    u = message.from_user
    if not u or (ADMIN_IDS and u.id not in ADMIN_IDS):
        return
    with sqlite3.connect(DB_PATH) as conn:
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active_users = conn.execute("SELECT COUNT(*) FROM users WHERE blocked = 0").fetchone()[0]
        sub_users = conn.execute("SELECT COUNT(*) FROM users WHERE blocked = 0 AND subscribed = 1").fetchone()[0]
        by_src = conn.execute(
            """
            SELECT source,
                   SUM(CASE WHEN event='start' THEN 1 ELSE 0 END) AS starts,
                   SUM(CASE WHEN event='pdf_sent' THEN 1 ELSE 0 END) AS pdfs,
                   SUM(CASE WHEN event='miniapp_open' THEN 1 ELSE 0 END) AS opens,
                   SUM(CASE WHEN event='buy_click' THEN 1 ELSE 0 END) AS buys,
                   SUM(CASE WHEN event='dm_click' THEN 1 ELSE 0 END) AS dms
            FROM events
            GROUP BY source
            ORDER BY starts DESC
            LIMIT 15
            """
        ).fetchall()

    lines = [
        "<b>📊 Статистика воронки</b>",
        f"Всего в базе: <b>{total_users}</b> | живых: <b>{active_users}</b> | подписаны на ТГ: <b>{sub_users}</b>",
        "",
        "<b>По источникам (роликам):</b>",
    ]
    for src, st, pdf, op, buy, dm in by_src:
        lines.append(f"• <code>{src or 'direct'}</code>: старт {st} | PDF {pdf} | урок {op} | оплата {buy} | личка {dm}")
    await message.answer("\n".join(lines))


# --- Admin Broadcast (/send via Reply) ---

PENDING_BROADCASTS: Dict[str, Dict[str, Any]] = {}


@dp.message(Command("admin"))
async def cmd_admin_help(message: Message) -> None:
    u = message.from_user
    if not u or (ADMIN_IDS and u.id not in ADMIN_IDS):
        return
    await message.answer(
        "<b>🛠 Команды админа</b>\n\n"
        "• <code>/stats</code> — статистика по базе и роликам\n"
        "• <code>/send</code> — ответь (Reply) на любое сообщение (текст, фото, видео, кружок, голосовое, PDF), чтобы сделать рассылку\n"
        "• <code>/send Текст кнопки | https://ссылка</code> — рассылка с URL-кнопкой\n"
        "• <code>/send Смотреть урок | miniapp</code> — рассылка с кнопкой открытия Mini App"
    )


def _parse_broadcast_button(args: Optional[str]) -> Optional[Tuple[str, str]]:
    if not args or "|" not in args:
        return None
    label, target = args.split("|", 1)
    label, target = label.strip(), target.strip()
    if not label or not target:
        return None
    return label, target


def _build_broadcast_markup(btn: Optional[Tuple[str, str]], user_id: int) -> Optional[InlineKeyboardMarkup]:
    if not btn:
        return None
    label, target = btn
    if target.lower() == "miniapp" and MINIAPP_URL:
        sep = "&" if "?" in MINIAPP_URL else "?"
        url = f"{MINIAPP_URL}{sep}{urlencode({'uid': user_id, 'src': 'broadcast'})}"
        return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=label, web_app=WebAppInfo(url=url))]])
    if target.startswith(("http://", "https://", "tg://")):
        return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=label, url=target)]])
    return None


@dp.message(Command("send"))
async def cmd_send(message: Message, command: CommandObject) -> None:
    u = message.from_user
    if not u or (ADMIN_IDS and u.id not in ADMIN_IDS):
        return
    src_msg = message.reply_to_message
    if not src_msg:
        await message.answer(
            "Чтобы сделать рассылку:\n"
            "1) Сначала отправь сюда готовый пост (текст, фото, видео, кружок, голосовое или файл).\n"
            "2) Ответь на него (Reply) командой <code>/send</code>\n\n"
            "Если нужна кнопка под постом:\n"
            "<code>/send Забрать воркшоп | https://dydya-roma.ru/neiroduo</code>\n"
            "или для Mini App:\n"
            "<code>/send Смотреть урок | miniapp</code>"
        )
        return

    btn = _parse_broadcast_button(command.args)
    if command.args and not btn:
        await message.answer(
            "Не понял формат кнопки. Пиши через вертикальную черту:\n"
            "<code>/send Текст кнопки | https://ссылка</code> (или <code>miniapp</code> вместо ссылки)."
        )
        return

    all_cnt = len(get_broadcast_recipients(only_subscribed=False))
    sub_cnt = len(get_broadcast_recipients(only_subscribed=True))
    token = uuid.uuid4().hex[:10]
    PENDING_BROADCASTS[token] = {
        "from_chat_id": src_msg.chat.id,
        "message_id": src_msg.message_id,
        "button": btn,
        "admin_id": u.id,
    }

    btn_info = f"\nКнопка: <b>{btn[0]}</b> → <code>{btn[1]}</code>" if btn else ""
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"✅ Отправить всем ({all_cnt} чел.)", callback_data=f"bc:all:{token}")],
            [InlineKeyboardButton(text=f"✅ Только подписчикам ТГ ({sub_cnt} чел.)", callback_data=f"bc:sub:{token}")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data=f"bc:cancel:{token}")],
        ]
    )
    await message.answer(
        f"<b>📣 Подтверди рассылку</b>{btn_info}\n\n"
        f"Пост будет отправлен 1 в 1 (со всеми медиа и форматированием).\nКому отправляем?",
        reply_markup=kb,
    )


@dp.callback_query(F.data.startswith("bc:"))
async def cb_broadcast(callback: CallbackQuery, bot: Bot) -> None:
    u = callback.from_user
    if ADMIN_IDS and u.id not in ADMIN_IDS:
        await callback.answer("Нет доступа", show_alert=True)
        return
    parts = (callback.data or "").split(":", 2)
    if len(parts) != 3:
        return
    action, token = parts[1], parts[2]
    job = PENDING_BROADCASTS.pop(token, None)

    if action == "cancel":
        await callback.answer("Отменено")
        if callback.message:
            await callback.message.edit_text("❌ Рассылка отменена.")
        return

    if not job:
        await callback.answer("Рассылка уже запущена или устарела", show_alert=True)
        return

    only_sub = action == "sub"
    recipients = get_broadcast_recipients(only_subscribed=only_sub)
    await callback.answer("Запускаю рассылку...")
    if callback.message:
        await callback.message.edit_text(f"🚀 Запустил рассылку на <b>{len(recipients)}</b> чел...")

    sent = 0
    blocked = 0
    failed = 0
    for uid in recipients:
        markup = _build_broadcast_markup(job["button"], uid)
        try:
            await bot.copy_message(
                chat_id=uid,
                from_chat_id=job["from_chat_id"],
                message_id=job["message_id"],
                reply_markup=markup,
            )
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(float(e.retry_after) + 0.5)
            try:
                await bot.copy_message(
                    chat_id=uid,
                    from_chat_id=job["from_chat_id"],
                    message_id=job["message_id"],
                    reply_markup=markup,
                )
                sent += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            blocked += 1
            mark_user_blocked(uid)
        except Exception as exc:
            log.warning("Broadcast error for user %s: %s", uid, exc)
            failed += 1
        await asyncio.sleep(0.05)

    log_event(u.id, "broadcast_done", "sub" if only_sub else "all", f"sent={sent},blocked={blocked}")
    report = (
        "<b>✅ Рассылка завершена</b>\n"
        f"Доставлено: <b>{sent}</b>\n"
        f"Заблокировали бота: <b>{blocked}</b>\n"
        f"Ошибок: <b>{failed}</b>"
    )
    if callback.message:
        await callback.message.edit_text(report)


@dp.message(F.text)
async def handle_codeword(message: Message, bot: Bot) -> None:
    cfg = load_config()
    u = message.from_user
    if not u or not message.text:
        return
    magnet_key = match_codeword(message.text, cfg)
    if not magnet_key:
        await message.answer(
            "Не узнал это кодовое слово 🤔\nНапиши слово из ролика — например: <b>АГЕНТ</b>, <b>РИЛС</b> или <b>УРОК</b>."
        )
        return

    source = f"codeword_{magnet_key}"
    upsert_user(u.id, u.username, u.first_name, magnet=magnet_key, source=source)
    log_event(u.id, "codeword", magnet_key, source)

    if await is_user_subscribed(bot, u.id):
        upsert_user(u.id, u.username, u.first_name, subscribed=1)
        await deliver_magnet_and_vsl(bot, message.chat.id, u.id, magnet_key, source, cfg, show_thanks=False)
    else:
        await message.answer(
            cfg["gate_prompt"],
            reply_markup=build_gate_keyboard(magnet_key, source, cfg),
        )


# --- Built-in Mini App web server (aiohttp) ---

async def handle_health(_: web.Request) -> web.Response:
    return web.json_response({"ok": True})


async def handle_miniapp(_: web.Request) -> web.Response:
    html = MINIAPP_HTML.read_text(encoding="utf-8")
    return web.Response(text=html, content_type="text/html")


async def handle_api_config(_: web.Request) -> web.Response:
    cfg = load_config()
    return web.json_response({"workshop": cfg["workshop"], "dm_url": cfg["dm_url"]})


async def handle_api_event(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = int(data.get("user_id") or 0)
        ev = str(data.get("event") or "")[:40]
        src = str(data.get("source") or "direct")[:80]
        if ev in ("miniapp_open", "buy_click", "dm_click"):
            log_event(uid, ev, "", src)
        return web.json_response({"ok": True})
    except Exception as exc:
        log.warning("api_event error: %s", exc)
        return web.json_response({"ok": False}, status=400)


async def start_web_server() -> web.AppRunner:
    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/app", handle_miniapp)
    app.router.add_get("/api/config", handle_api_config)
    app.router.add_post("/api/event", handle_api_event)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    log.info("Mini App web server listening on 0.0.0.0:%d (/app)", PORT)
    return runner


async def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в переменных окружения или файле .env")
    init_db()
    runner = await start_web_server()
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    try:
        me = await bot.get_me()
        log.info("Bot started: @%s (id=%s)", me.username, me.id)
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
