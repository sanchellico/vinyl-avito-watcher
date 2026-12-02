"""Inbound-call line for Айдасервис.

Telegram `/call` rehearses a buyer against the live catalog.
`POST /api/v1/voice/turn` is the same line for the phone bridge.
A finished call becomes a Telegram card. Prices are catalog rows only.
"""

from __future__ import annotations

import html
import os
from pathlib import Path
from typing import Optional

import structlog

from app.services.voice_dialog import (
    LineSession,
    _PART,
    _digits,
    _pick_index,
    note_buyer,
    note_line,
    opening,
    reply,
)

logger = structlog.get_logger()

_sessions: dict[str, LineSession] = {}
_SECRET_PATH = Path("/app/data/voice_line_secret")


def line_status() -> str:
    sip = os.environ.get("VOICE_SIP_USER", "").strip()
    if sip:
        return f"☎ Голосовая линия: SIP {sip} — мост подключается отдельно"
    return "☎ Голосовая линия: репетиция /call, номер SIP ещё не задан"


def _secret() -> str:
    env = os.environ.get("VOICE_LINE_SECRET", "").strip()
    if env:
        return env
    try:
        return _SECRET_PATH.read_text().strip()
    except OSError:
        return ""


def secret_ok(header_value: str) -> bool:
    expected = _secret()
    return bool(expected) and header_value.strip() == expected


def _office_phrase() -> Optional[str]:
    try:
        from app.services.temp_notice_service import get_return_phrase

        return get_return_phrase()
    except Exception:
        return None


async def _search(query: str) -> list:
    from app.services.avito_service import AvitoService

    service = AvitoService()
    try:
        return await service.search_items(query, limit=3)
    finally:
        await service.close()


def _card(session: LineSession, source: str) -> str:
    chosen = session.chosen or {}
    title = html.escape(str(chosen.get("title") or "—"))
    url = html.escape(str(chosen.get("url") or ""))
    price = chosen.get("price")
    price_bit = f"{price} ₽" if isinstance(price, int) else "—"
    phone = html.escape(session.caller_phone or "не продиктован")
    query = html.escape(session.query or "—")
    lines = [
        "📞 <b>Звонок</b>",
        f"Источник: {html.escape(source)}",
        f"Запрос: {query}",
        f"Лот: {title}",
        f"Цена в каталоге: {price_bit}",
    ]
    if url:
        lines.append(url)
    lines.append(f"Перезвонить: {phone}")
    if session.transcript:
        lines.append("")
        lines.append("Разговор:")
        for who, said in session.transcript[-8:]:
            lines.append(f"{'Покупатель' if who == 'покупатель' else 'Линия'}: {html.escape(said)}")
    return "\n".join(lines)


async def take_turn(session: LineSession, text: str, source: str) -> tuple[str, bool, str]:
    note_buyer(session, text)
    matches = None
    picked = session.stage == "pick" and _pick_index(text, len(session.matches)) is not None
    phone_now = session.stage == "phone" and bool(_digits(text))
    new_part = session.stage == "phone" and _PART.search(text or "") and not phone_now
    if (session.stage in ("part", "pick") and not picked) or new_part:
        try:
            matches = await _search(text)
        except Exception as exc:
            logger.warning("voice_search_failed", error=str(exc))
            matches = []
    phrase = reply(session, text, matches, office_phrase=_office_phrase())
    note_line(session, phrase)
    done = session.stage == "done"
    card = _card(session, source) if done else ""
    if done and not source.startswith("репетиция"):
        await _notify(card)
    return phrase, done, card


async def _notify(card: str) -> None:
    try:
        from app.services.telegram_service import TelegramService

        await TelegramService().send_to_all_admins(card)
    except Exception as exc:
        logger.warning("voice_card_failed", error=str(exc))


async def handle_admin_call(admin_id: int, raw: str) -> str:
    key = f"tg:{admin_id}"
    arg = (raw or "").strip()
    if arg.lower().startswith("/call"):
        arg = arg[5:].strip()
    if arg.lower() in ("", "старт"):
        _sessions[key] = LineSession()
        return (
            "☎ <b>Репетиция звонка</b>\n"
            "Напишите следующую реплику покупателя. Сброс: /call сброс\n\n"
            f"Линия скажет:\n{html.escape(opening())}"
        )
    if arg.lower() in ("сброс", "стоп", "reset"):
        _sessions.pop(key, None)
        return "☎ Репетиция сброшена."
    session = _sessions.setdefault(key, LineSession())
    phrase, done, card = await take_turn(session, arg, source="репетиция в Telegram")
    if done:
        _sessions.pop(key, None)
        # Card already went to every admin, including this chat.
        return f"☎ Линия скажет:\n{html.escape(phrase)}\n\n{card}"
    return f"☎ Линия скажет:\n{html.escape(phrase)}"


async def http_turn(call_id: str, text: str, caller: str = "") -> dict:
    key = f"sip:{call_id}"
    session = _sessions.setdefault(key, LineSession())
    if caller and not session.caller_phone:
        session.caller_phone = caller
    if not (text or "").strip() and not session.transcript:
        phrase = opening()
        note_line(session, phrase)
        return {"say": phrase, "done": False}
    phrase, done, card = await take_turn(session, text, source=caller or call_id)
    if done:
        _sessions.pop(key, None)
    return {"say": phrase, "done": done, "card": bool(card)}
