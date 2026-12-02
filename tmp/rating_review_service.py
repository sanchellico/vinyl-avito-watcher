"""Periodic LLM review of seller-rated dialogues → Telegram report.

Every INTERVAL_DAYS at TARGET_HOUR MSK the bot looks at ratings 1–5,
compares bad vs excellent chats, and writes to admins:
what went wrong, what worked, how to fix.
Manual: Telegram /review
"""
from __future__ import annotations

import html
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import redis
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import async_session_maker
from app.models import Conversation

_log = logging.getLogger(__name__)

MSK = ZoneInfo("Europe/Moscow")
INTERVAL_DAYS = 4
TARGET_HOUR = 23
CHECK_EVERY_SEC = 15 * 60
LOOKBACK_DAYS = 4
MAX_BAD = 6
MAX_GOOD = 4
MAX_TRANSCRIPT_CHARS = 2800
MAX_TG_CHARS = 3900

LAST_SENT_KEY = "bot:rating_review:last_sent"
FORCE_NEXT_KEY = "bot:rating_review:force"
REVIEW_DIR = Path("/app/data/dialogues/reviews")


def _client() -> redis.Redis:
    return redis.from_url(settings.REDIS_URL, decode_responses=True)


def _esc(s: Any) -> str:
    return html.escape(str(s or ""), quote=False)


def _parse_iso(s: str) -> Optional[datetime]:
    if not s:
        return None
    try:
        t = s.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(t)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def last_sent_at() -> Optional[datetime]:
    raw = _client().get(LAST_SENT_KEY)
    return _parse_iso(raw or "")


def mark_sent(when: Optional[datetime] = None) -> None:
    when = when or datetime.now(timezone.utc)
    _client().set(LAST_SENT_KEY, when.astimezone(timezone.utc).isoformat())


def request_force() -> None:
    _client().set(FORCE_NEXT_KEY, "1", ex=3600)


def consume_force() -> bool:
    r = _client()
    if r.get(FORCE_NEXT_KEY):
        r.delete(FORCE_NEXT_KEY)
        return True
    return False


def should_run_now(*, force: bool = False) -> bool:
    if force or consume_force():
        return True
    now = datetime.now(MSK)
    if now.hour != TARGET_HOUR:
        return False
    last = last_sent_at()
    if last is None:
        return True
    last_msk = last.astimezone(MSK)
    # Already sent today in the 23:00 window
    if last_msk.date() == now.date():
        return False
    return (now.date() - last_msk.date()).days >= INTERVAL_DAYS


def _score_of(ctx: dict) -> Optional[int]:
    score = ctx.get("quality_score")
    if isinstance(score, int) and 1 <= score <= 5:
        return score
    q = ctx.get("quality")
    if q == "good":
        return 5
    if q == "bad":
        return 1
    if q == "ok":
        return 3
    return None


def _format_transcript_short(
    messages: list,
    *,
    client: str,
    item: str,
    score: int,
    note: str,
    chat_id: str,
) -> str:
    lines = [
        f"chat_id: {chat_id}",
        f"score: {score}/5",
        f"item: {item or '—'}",
        f"client: {client or '—'}",
    ]
    if note:
        lines.append(f"seller_note: {note}")
    lines.append("---")
    # Prefer last turns; keep under budget
    msgs = list(messages or [])
    body: List[str] = []
    for msg in msgs[-40:]:
        if getattr(msg, "sender_type", None) == "HUMAN":
            who = "SELLER"
        elif getattr(msg, "direction", None) == "OUT":
            who = "BOT"
        else:
            who = "CLIENT"
        content = (getattr(msg, "content", None) or "").strip()
        if not content:
            continue
        body.append(f"{who}: {content[:400]}")
    text = "\n".join(lines + body)
    if len(text) > MAX_TRANSCRIPT_CHARS:
        text = text[: MAX_TRANSCRIPT_CHARS - 20] + "\n…[обрезано]"
    return text


async def collect_rated_since(
    since: datetime,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return (bad, mid, good) bundles with short transcripts."""
    bad: List[Dict[str, Any]] = []
    mid: List[Dict[str, Any]] = []
    good: List[Dict[str, Any]] = []

    async with async_session_maker() as session:
        result = await session.execute(
            select(Conversation)
            .options(
                selectinload(Conversation.user),
                selectinload(Conversation.item),
                selectinload(Conversation.messages),
            )
            .order_by(Conversation.updated_at.desc())
            .limit(300)
        )
        for conv in result.scalars().all():
            ctx = dict(conv.context_json or {})
            score = _score_of(ctx)
            if score is None:
                continue
            rated_at = _parse_iso(ctx.get("quality_at") or "")
            if rated_at and rated_at < since:
                continue
            # If no quality_at, still include if updated recently
            if not rated_at:
                ua = conv.updated_at
                if ua is None:
                    continue
                if ua.tzinfo is None:
                    ua = ua.replace(tzinfo=timezone.utc)
                if ua < since:
                    continue
            msgs = sorted(
                conv.messages or [],
                key=lambda m: m.created_at or datetime.min,
            )
            if len(msgs) < 2:
                continue
            row = {
                "avito_chat_id": conv.avito_chat_id,
                "score": score,
                "note": (ctx.get("quality_note") or "").strip(),
                "item": (conv.item.title if conv.item else "") or "",
                "client": (conv.user.first_name if conv.user else "") or "",
                "at": ctx.get("quality_at") or "",
                "transcript": _format_transcript_short(
                    msgs,
                    client=(conv.user.first_name if conv.user else "") or "",
                    item=(conv.item.title if conv.item else "") or "",
                    score=score,
                    note=(ctx.get("quality_note") or "").strip(),
                    chat_id=conv.avito_chat_id,
                ),
            }
            if score <= 2:
                bad.append(row)
            elif score >= 4:
                good.append(row)
            else:
                mid.append(row)

    bad.sort(key=lambda r: r["score"])
    good.sort(key=lambda r: -r["score"])
    return bad[:MAX_BAD], mid[:3], good[:MAX_GOOD]


def _build_prompt(
    bad: List[Dict[str, Any]],
    mid: List[Dict[str, Any]],
    good: List[Dict[str, Any]],
    *,
    period_label: str,
) -> List[Dict[str, str]]:
    parts: List[str] = [
        f"Период: {period_label}",
        f"Плохих (1–2): {len(bad)}, средних (3): {len(mid)}, отличных (4–5): {len(good)}",
        "",
    ]
    if bad:
        parts.append("=== ПЛОХИЕ ДИАЛОГИ ===")
        for i, r in enumerate(bad, 1):
            parts.append(f"\n--- плохой #{i} ---")
            parts.append(r["transcript"])
    if good:
        parts.append("\n=== ОТЛИЧНЫЕ ДИАЛОГИ ===")
        for i, r in enumerate(good, 1):
            parts.append(f"\n--- отличный #{i} ---")
            parts.append(r["transcript"])
    if mid and not bad:
        parts.append("\n=== СРЕДНИЕ (для контекста) ===")
        for i, r in enumerate(mid, 1):
            parts.append(f"\n--- средний #{i} ---")
            parts.append(r["transcript"])

    system = (
        "Ты — автоответчик Айдасервис (Avito, запчасти/ремонт iPhone). "
        "Продавец ставит диалогам оценку 1–5. "
        "Твоя задача — честно разобрать, почему были плохие оценки и почему отличные, "
        "и предложить конкретные правки поведения бота (правила/тон/порядок ответов). "
        "Пиши по-русски, от первого лица бота («я посмотрел…», «мой недочёт…»). "
        "Без воды, без Markdown-таблиц, без выдуманных фактов вне транскриптов. "
        "Если плохих нет — скажи об этом и разбери, что в отличных стоит закрепить. "
        "Учитывай заметки продавца (seller_note), если есть."
    )
    user = (
        "Ниже транскрипты оценённых диалогов.\n\n"
        + "\n".join(parts)
        + "\n\nСформируй отчёт строго в такой структуре (коротко, по делу):\n"
        "1) Заголовок-фраза: если есть плохие — "
        "«Я посмотрел рейтинг диалогов и вижу плохую оценку.» "
        "иначе — «Я посмотрел рейтинг диалогов за период — плохих оценок нет.»\n"
        "2) В чём недочёты моего общения (маркированный список; если плохих нет — «недочётов по оценкам нет»).\n"
        "3) Что в отличных диалогах сработало хорошо (короткий список).\n"
        "4) Как мы можем это устранить / закрепить (конкретные действия: правило FAQ, "
        "порядок уточнений, когда звать продавца, тон и т.п.).\n"
        "Объём: примерно 1200–2200 знаков."
    )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


async def analyze_with_llm(
    bad: List[Dict[str, Any]],
    mid: List[Dict[str, Any]],
    good: List[Dict[str, Any]],
    *,
    period_label: str,
) -> str:
    from app.services.llm_service import LLMService

    if not bad and not good and not mid:
        return (
            "Я посмотрел рейтинг диалогов за период — новых оценок почти нет.\n"
            "Когда поставите 1–5 на уведомлениях о чатах, разберу недочёты и сильные стороны."
        )

    llm = LLMService()
    try:
        messages = _build_prompt(bad, mid, good, period_label=period_label)
        result = await llm.chat(messages, temperature=0.35, max_tokens=1800)
        text = ""
        if isinstance(result, dict):
            choices = result.get("choices") or []
            if choices:
                text = (choices[0].get("message") or {}).get("content") or ""
        text = (text or "").strip()
        if not text:
            text = _fallback_summary(bad, good)
        return text
    except Exception as e:
        _log.exception("rating_review_llm_failed", error=str(e))
        return _fallback_summary(bad, good) + f"\n\n(LLM ошибка: {e})"
    finally:
        await llm.close()


def _fallback_summary(
    bad: List[Dict[str, Any]], good: List[Dict[str, Any]]
) -> str:
    lines = []
    if bad:
        lines.append(
            "Я посмотрел рейтинг диалогов и вижу плохую оценку."
        )
        lines.append("\nВ чём недочёты (по заметкам/оценкам):")
        for r in bad:
            note = r.get("note") or "без комментария"
            lines.append(
                f"• {r['score']}/5 — {r.get('item') or 'лот'}: {note}"
            )
    else:
        lines.append(
            "Я посмотрел рейтинг диалогов за период — плохих оценок нет."
        )
    if good:
        lines.append("\nЧто сработало хорошо:")
        for r in good:
            note = r.get("note") or "без комментария"
            lines.append(
                f"• {r['score']}/5 — {r.get('item') or 'лот'}: {note}"
            )
    lines.append(
        "\nКак устранить: поставьте короткий комментарий к оценке "
        "(reply: `2 замолчал после уточнения`) — так разбор будет точнее."
    )
    return "\n".join(lines)


def _split_tg(text: str) -> List[str]:
    text = (text or "").strip()
    if len(text) <= MAX_TG_CHARS:
        return [text] if text else []
    chunks: List[str] = []
    while text:
        if len(text) <= MAX_TG_CHARS:
            chunks.append(text)
            break
        cut = text.rfind("\n", 0, MAX_TG_CHARS)
        if cut < MAX_TG_CHARS // 2:
            cut = MAX_TG_CHARS
        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    return chunks


def build_header(
    bad: List[Dict[str, Any]],
    mid: List[Dict[str, Any]],
    good: List[Dict[str, Any]],
    *,
    period_label: str,
) -> str:
    return (
        f"📊 <b>Разбор оценок диалогов</b>\n"
        f"Период: {_esc(period_label)}\n"
        f"Плохих 1–2: <b>{len(bad)}</b> · "
        f"средних 3: <b>{len(mid)}</b> · "
        f"отличных 4–5: <b>{len(good)}</b>\n"
    )


def save_review_file(payload: Dict[str, Any], body: str) -> Path:
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(MSK).strftime("%Y%m%d_%H%M")
    path = REVIEW_DIR / f"{stamp}_review.txt"
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n\n---\n\n"
        + body
        + "\n",
        encoding="utf-8",
    )
    return path


async def run_rating_review(*, force: bool = False) -> Dict[str, Any]:
    """Collect ratings, ask LLM, send Telegram. Returns stats."""
    now = datetime.now(MSK)
    since = now - timedelta(days=LOOKBACK_DAYS)
    # If we have a previous send, prefer since last send (capped)
    last = last_sent_at()
    if last is not None:
        last_msk = last.astimezone(MSK)
        candidate = last_msk
        if (now - candidate).days > LOOKBACK_DAYS + 2:
            candidate = since
        else:
            # small overlap so borderline ratings aren't lost
            candidate = candidate - timedelta(hours=6)
        since = candidate

    period_label = (
        f"{since.astimezone(MSK).strftime('%d.%m')}–"
        f"{now.strftime('%d.%m.%Y')} (МСК)"
    )
    bad, mid, good = await collect_rated_since(since.astimezone(timezone.utc))
    analysis = await analyze_with_llm(
        bad, mid, good, period_label=period_label
    )
    header = build_header(bad, mid, good, period_label=period_label)
    # Analysis is plain text from LLM — escape for HTML parse_mode
    body = header + "\n" + _esc(analysis)
    path = save_review_file(
        {
            "period": period_label,
            "bad": [
                {
                    "chat": r["avito_chat_id"],
                    "score": r["score"],
                    "note": r["note"],
                    "item": r["item"],
                }
                for r in bad
            ],
            "good": [
                {
                    "chat": r["avito_chat_id"],
                    "score": r["score"],
                    "note": r["note"],
                    "item": r["item"],
                }
                for r in good
            ],
            "mid_count": len(mid),
            "force": force,
        },
        analysis,
    )

    from app.services.telegram_service import TelegramService

    tg = TelegramService()
    sent = 0
    for chunk in _split_tg(body):
        results = await tg.send_to_all_admins(chunk)
        sent += sum(1 for ok in results if ok)

    mark_sent()
    stats = {
        "ok": True,
        "bad": len(bad),
        "mid": len(mid),
        "good": len(good),
        "tg_parts": len(_split_tg(body)),
        "tg_sent": sent,
        "path": str(path),
        "period": period_label,
        "force": force,
    }
    _log.info("rating_review_done", **stats)
    return stats


async def rating_review_watch_task() -> None:
    """Background loop — started from FastAPI lifespan."""
    import asyncio

    await asyncio.sleep(150)
    while True:
        try:
            if should_run_now():
                await run_rating_review(force=False)
            else:
                _log.debug("rating_review_skip_not_due")
        except Exception as e:
            _log.error("rating_review_watch_error", error=str(e))
        await asyncio.sleep(CHECK_EVERY_SEC)
