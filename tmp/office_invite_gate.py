"""Office-invite confirmation gate (Redis).

On weekdays 10:00–16:00 MSK the bot must NOT send the office address / visit
invite until the seller confirms in Telegram with ok / да / +.
After 16:00 and on weekends the gate is off (notify + invite as before).
"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime
from typing import Any, Optional
from zoneinfo import ZoneInfo

import redis

from app.core.config import settings

MSK = ZoneInfo("Europe/Moscow")
_log = logging.getLogger(__name__)

PENDING_KEY = "bot:office_invite_pending:{chat_id}"
APPROVED_KEY = "bot:office_invite_approved:{chat_id}"
PENDING_TTL_SEC = 3 * 3600
APPROVED_TTL_SEC = 4 * 3600

# Inclusive start, exclusive end → at 16:00 gate is already off.
GATE_HOUR_START = 10
GATE_HOUR_END = 16

HOLDING_REPLY = (
    "Секунду — уточню, можно ли вас принять сейчас. "
    "Напишу сразу, как подтвердят."
)

CONFIRM_RE = re.compile(
    r"^\s*(?:ок|окей|ok|okay|да|\+|👍|можно|принимаю|пустите|подтверждаю)"
    r"(?:\s*(?:да|ок|окей|ok|\+))?\s*[.!;]*\s*$",
    re.IGNORECASE,
)
DENY_RE = re.compile(
    r"^\s*(?:нет|нельзя|-|−|–|не\s+сейчас|отклон\w*|занят\w*)\s*[.!;]*\s*$",
    re.IGNORECASE,
)

ADDRESS_LEAK_RE = re.compile(
    r"ефимова|сенная-?4|офис\s*№?\s*244|офис\s+244|"
    r"работаем\s+пн|по\s+предварительной\s+записи|"
    r"желательно\s+предупредить\s+о\s+визите",
    re.IGNORECASE,
)

DENY_CLIENT_REPLY = (
    "Сейчас принять в офисе не получится — напишем, "
    "как только появится окно."
)


def _client() -> redis.Redis:
    return redis.from_url(settings.REDIS_URL, decode_responses=True)


def is_gate_active(now: Optional[datetime] = None) -> bool:
    """True on Mon–Fri 10:00 ≤ t < 16:00 MSK."""
    now = now or datetime.now(MSK)
    if now.tzinfo is None:
        now = now.replace(tzinfo=MSK)
    else:
        now = now.astimezone(MSK)
    if now.weekday() >= 5:
        return False
    return GATE_HOUR_START <= now.hour < GATE_HOUR_END


def _pending_key(chat_id: str) -> str:
    return PENDING_KEY.format(chat_id=chat_id)


def _approved_key(chat_id: str) -> str:
    return APPROVED_KEY.format(chat_id=chat_id)


def is_approved(chat_id: str) -> bool:
    if not chat_id:
        return False
    try:
        return bool(_client().exists(_approved_key(chat_id)))
    except Exception:
        _log.exception("office_invite_approved_check_failed")
        return False


def mark_approved(chat_id: str, ttl: int = APPROVED_TTL_SEC) -> None:
    try:
        _client().setex(_approved_key(chat_id), ttl, "1")
    except Exception:
        _log.exception("office_invite_mark_approved_failed")


def clear_approved(chat_id: str) -> None:
    try:
        _client().delete(_approved_key(chat_id))
    except Exception:
        _log.exception("office_invite_clear_approved_failed")


def get_pending(chat_id: str) -> Optional[dict[str, Any]]:
    if not chat_id:
        return None
    try:
        raw = _client().get(_pending_key(chat_id))
        if not raw:
            return None
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except Exception:
        _log.exception("office_invite_get_pending_failed")
        return None


def set_pending(
    chat_id: str,
    *,
    invite_text: str,
    kind: str = "visit",
    client_message: str = "",
    title: str = "",
    client_name: str = "",
) -> None:
    payload = {
        "invite_text": invite_text,
        "kind": kind,
        "client_message": (client_message or "")[:500],
        "title": (title or "")[:120],
        "client_name": (client_name or "")[:80],
        "created_at": datetime.now(MSK).isoformat(),
    }
    try:
        _client().setex(_pending_key(chat_id), PENDING_TTL_SEC, json.dumps(payload, ensure_ascii=False))
    except Exception:
        _log.exception("office_invite_set_pending_failed")


def clear_pending(chat_id: str) -> None:
    try:
        _client().delete(_pending_key(chat_id))
    except Exception:
        _log.exception("office_invite_clear_pending_failed")


def is_confirm(text: str) -> bool:
    return bool(CONFIRM_RE.match((text or "").strip()))


def is_deny(text: str) -> bool:
    return bool(DENY_RE.match((text or "").strip()))


def needs_gate(chat_id: str, now: Optional[datetime] = None) -> bool:
    """Gate required: active hours and this chat not yet approved."""
    return is_gate_active(now) and not is_approved(chat_id)


def build_admin_alert(
    *,
    client_name: str,
    title: str,
    client_message: str,
    avito_chat_id: str,
    kind: str = "visit",
) -> str:
    kind_label = {
        "address": "спрашивает адрес / едет",
        "visit": "планирует визит",
        "llm": "хочет в офис (LLM)",
    }.get(kind, "хочет в офис")
    return (
        f"🚪 <b>ОФИС — нужно подтверждение</b> ({kind_label})\n\n"
        f"Будни 10–16: адрес клиенту уйдёт только после вашего «ок».\n\n"
        f"👤 {client_name or 'Клиент'}\n"
        f"📦 {title or 'Не указан'}\n"
        f"💬 {(client_message or '')[:300]}\n\n"
        f"Ответьте на это сообщение:\n"
        f"<b>ок</b> / <b>да</b> / <b>+</b> — отправить адрес/приглашение\n"
        f"<b>нет</b> — отказать в визите сейчас\n\n"
        f"<code>reply:{avito_chat_id}</code>"
    )


def build_normal_alert(
    *,
    client_name: str,
    title: str,
    client_message: str,
    avito_chat_id: str,
    kind: str = "visit",
) -> str:
    titles = {
        "address": "клиент спрашивает адрес / едет",
        "visit": "клиент планирует визит",
        "llm": "клиент хочет в офис",
    }
    label = titles.get(kind, "клиент хочет в офис")
    return (
        f"🚨 <b>ВАЖНО — {label}!</b>\n\n"
        f"👤 {client_name or 'Клиент'}\n"
        f"📦 {title or 'Не указан'}\n"
        f"💬 {(client_message or '')[:200]}\n\n"
        f"<code>reply:{avito_chat_id}</code>"
    )


def sanitize_address_leak(text: str, chat_id: str = "") -> str:
    """If gate is on and chat not approved, strip leaked address/invite copy."""
    if not text or not needs_gate(chat_id):
        return text
    if not ADDRESS_LEAK_RE.search(text):
        return text
    return HOLDING_REPLY
