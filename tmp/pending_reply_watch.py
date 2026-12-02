"""Watch chats where bot/seller promised to get back and never did.

Every ~15 minutes scans recent OUT messages for «гляну / уточню / вернусь…».
If no seller follow-up for ≥5 hours → one Telegram reminder per promise.
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta
from typing import Any, Optional
from uuid import UUID

import redis
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import async_session_maker
from app.models import Conversation, Message

_log = logging.getLogger(__name__)

THRESHOLD_SEC = 5 * 3600
LOOKBACK_HOURS = 48
SCAN_INTERVAL_SEC = 15 * 60
REMINDED_KEY = "bot:promise_reminded:{chat_id}:{msg_id}"
REMINDED_TTL_SEC = 7 * 86400
MAX_REMINDERS_PER_SCAN = 12

# Real deferred promise («вернусь / гляну позже»), not the 90% stock offer.
PROMISE_RE = re.compile(
    r"(?is)"
    r"вернусь\s+с\s+ответом|"
    r"вернусь\s+к\s+вам|"
    r"гляну\s+на\s+складе,\s+чуть\s+позже|"
    r"гляну\s+на\s+складе[^.!?\n]{0,60}верну|"
    r"гляну\s+на\s+складе,\s+что\s+есть|"
    r"уточню\s+у\s+(?:мастера|продавца|руководства)[^.!?\n]{0,60}верну|"
    r"уточню\s+на\s+складе[^.!?\n]{0,60}верну|"
    r"уточню\s+(?:по\s+\w+[^.!?\n]{0,40})?и\s+(?:чуть\s+позже\s+)?верну|"
    r"Хорошо,\s+сейчас\s+найду\s+на\s+складе\s+и\s+сообщу|"
    r"сейчас\s+найду\s+на\s+складе\s+и\s+сообщу|"
    r"чуть\s+позже\s+глянуть\s+и\s+верну|"
    r"смогу\s+чуть\s+позже\s+глянуть|"
    r"сейчас\s+посмотрю\s+и\s+(?:напишу|сообщу|верну)|"
    r"посмотрю\s+и\s+(?:напишу|сообщу|верну)|"
    r"сейчас\s+гляну(?:\s*[.!]|\s*$)|"
    r"гляну\s+что\s+есть|"
    r"вроде\s+что[- ]то\s+(?:было|есть).{0,80}сейчас\s+гляну"
)

# Not a deferred promise to the seller.
PROMISE_FALSE_RE = re.compile(
    r"(?is)"
    r"можете\s+(?:сами\s+)?глянуть|"
    r"сами\s+глянуть|"
    r"глянуть,\s+если\s+нажм|"
    r"на\s+90%\s+этот\s+товар|"
    r"с\s+вероятностью\s+90%|"
    r"уже\s+на\s+100%\s+есть|"
    r"напишу\s+сразу,\s+как\s+подтверд|"
    r"уточню,\s+можно\s+ли\s+вас\s+принять|"
    r"Секунду\s+[—\-]\s+уточню"
)

# Bot auto-fulfilled the promise.
RESOLVED_RE = re.compile(
    r"(?is)"
    r"есть\s+в\s+наличии\s+100|"
    r"глянул\s+на\s+складе|"
    r"вот\s+что\s+(?:есть|нашёл|нашел)\s+по\s+запросу|"
    r"да,\s+есть[.!]|"
    r"да,\s+пока\s+в\s+наличии|"
    r"всё\s+ещё\s+в\s+продаже|"
    r"уточнил(?:а|и)?\s+у\s+мастера|"
    r"мастер\s+сказал"
)


def _client() -> redis.Redis:
    return redis.from_url(settings.REDIS_URL, decode_responses=True)


def is_promise_text(text: str) -> bool:
    t = (text or "").strip()
    if not t or len(t) > 800:
        return False
    if PROMISE_FALSE_RE.search(t):
        return False
    return bool(PROMISE_RE.search(t))


def is_resolved_text(text: str) -> bool:
    return bool(RESOLVED_RE.search(text or ""))


def _reminded_key(chat_id: str, msg_id: Any) -> str:
    return REMINDED_KEY.format(chat_id=chat_id, msg_id=str(msg_id))


def was_reminded(chat_id: str, msg_id: Any) -> bool:
    try:
        return bool(_client().exists(_reminded_key(chat_id, msg_id)))
    except Exception:
        _log.exception("promise_reminded_check_failed")
        return False


def mark_reminded(chat_id: str, msg_id: Any) -> None:
    try:
        _client().setex(_reminded_key(chat_id, msg_id), REMINDED_TTL_SEC, "1")
    except Exception:
        _log.exception("promise_reminded_mark_failed")


def _esc(s: str) -> str:
    return (
        (s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _hours_ago(dt: datetime, now: datetime) -> float:
    if dt.tzinfo is not None and now.tzinfo is None:
        dt = dt.replace(tzinfo=None)
    elif dt.tzinfo is None and now.tzinfo is not None:
        now = now.replace(tzinfo=None)
    return max(0.0, (now - dt).total_seconds() / 3600.0)


async def find_stale_promises(
    *,
    now: Optional[datetime] = None,
    threshold_sec: int = THRESHOLD_SEC,
    lookback_hours: int = LOOKBACK_HOURS,
) -> list[dict[str, Any]]:
    """Return open promises older than threshold without seller follow-up."""
    now = now or datetime.utcnow()
    since = now - timedelta(hours=lookback_hours)
    stale: list[dict[str, Any]] = []

    async with async_session_maker() as session:
        conv_rows = await session.execute(
            select(Conversation)
            .options(selectinload(Conversation.user), selectinload(Conversation.item))
            .where(Conversation.last_message_at >= since)
            .where(Conversation.status != "CLOSED")
        )
        conversations = list(conv_rows.scalars().all())

        for conv in conversations:
            chat_id = conv.avito_chat_id
            msg_rows = await session.execute(
                select(Message)
                .where(Message.conversation_id == conv.id)
                .where(Message.created_at >= since)
                .order_by(Message.created_at.asc())
            )
            messages = list(msg_rows.scalars().all())
            if not messages:
                continue

            # Latest promise (BOT or HUMAN outgoing)
            promise_msg: Optional[Message] = None
            promise_idx = -1
            for i, m in enumerate(messages):
                if (m.direction or "").upper() != "OUT":
                    continue
                st = (m.sender_type or "").upper()
                if st not in ("BOT", "HUMAN"):
                    continue
                if is_promise_text(m.content or ""):
                    promise_msg = m
                    promise_idx = i

            if not promise_msg or promise_idx < 0:
                continue

            age_sec = (now - promise_msg.created_at.replace(tzinfo=None)).total_seconds()
            if age_sec < threshold_sec:
                continue

            if was_reminded(chat_id, promise_msg.id):
                continue

            # Anything after the promise that closes it?
            closed = False
            for m in messages[promise_idx + 1 :]:
                if (m.direction or "").upper() != "OUT":
                    continue
                st = (m.sender_type or "").upper()
                content = m.content or ""
                if st == "HUMAN":
                    # Seller answered (even a short note) — unless another promise only
                    if is_promise_text(content) and not is_resolved_text(content):
                        continue
                    # Ignore mute/wake controls
                    if content.strip() in ("_", "..", "…"):
                        continue
                    closed = True
                    break
                if st == "BOT" and is_resolved_text(content):
                    closed = True
                    break

            if closed:
                continue

            # Last client question for context
            client_q = ""
            for m in reversed(messages[: promise_idx + 1]):
                if (m.direction or "").upper() == "IN":
                    client_q = (m.content or "").strip()
                    break

            client_name = "Клиент"
            if conv.user:
                client_name = (conv.user.first_name or client_name).strip() or client_name
            title = ""
            if conv.item:
                title = conv.item.title or ""

            stale.append(
                {
                    "chat_id": chat_id,
                    "msg_id": str(promise_msg.id),
                    "promised_at": promise_msg.created_at,
                    "age_hours": round(_hours_ago(promise_msg.created_at, now), 1),
                    "promise_text": (promise_msg.content or "").strip(),
                    "client_question": client_q,
                    "client_name": client_name,
                    "title": title,
                }
            )

    # Oldest first
    stale.sort(key=lambda x: x["promised_at"])
    return stale


def build_reminder_text(item: dict[str, Any]) -> str:
    age = item.get("age_hours") or 0
    return (
        f"⏰ <b>ВАЖНО — клиент ждёт ответ уже {age:.0f} ч</b>\n\n"
        f"Было обещание «гляну / уточню / вернусь», ответа от вас ещё нет.\n\n"
        f"👤 {_esc(item.get('client_name') or 'Клиент')}\n"
        f"📦 {_esc(item.get('title') or 'Не указан')}\n"
        f"💬 Клиент: {_esc((item.get('client_question') or '—')[:280])}\n"
        f"📝 Обещание: {_esc((item.get('promise_text') or '')[:220])}\n\n"
        f"<code>reply:{_esc(item.get('chat_id') or '')}</code>"
    )


async def scan_and_remind() -> dict[str, Any]:
    """Scan DB and notify admins about stale promises. Returns stats."""
    from app.services.telegram_service import TelegramService

    stale = await find_stale_promises()
    sent = 0
    errors = 0
    tg = TelegramService()
    for item in stale[:MAX_REMINDERS_PER_SCAN]:
        try:
            text = build_reminder_text(item)
            await tg.send_to_all_admins(text)
            mark_reminded(item["chat_id"], item["msg_id"])
            sent += 1
            _log.info(
                "promise_reminder_sent",
                chat_id=item["chat_id"],
                age_hours=item["age_hours"],
            )
        except Exception as e:
            errors += 1
            _log.exception(
                "promise_reminder_failed",
                chat_id=item.get("chat_id"),
                error=str(e),
            )
    return {"found": len(stale), "sent": sent, "errors": errors}


async def pending_reply_watch_task() -> None:
    """Background loop — started from FastAPI lifespan."""
    import asyncio

    await asyncio.sleep(90)  # let the app settle
    while True:
        try:
            stats = await scan_and_remind()
            _log.info("pending_reply_watch_tick", **stats)
        except Exception as e:
            _log.error("pending_reply_watch_error", error=str(e))
        await asyncio.sleep(SCAN_INTERVAL_SEC)
