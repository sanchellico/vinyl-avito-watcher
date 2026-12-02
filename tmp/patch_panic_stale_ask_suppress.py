#!/usr/bin/env python3
"""Suppress delayed «пришлите panic-скрин» after diagnosis already sent."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")


def must(path: Path, old: str, new: str, label: str) -> None:
    t = path.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"FAIL {label}\n{old[:220]!r}")
    path.write_text(t.replace(old, new, 1), encoding="utf-8")
    print("OK", label)


must(
    FAQ,
    """def should_arm_panic_photo_await(bot_reply: str) -> bool:
    t = _t(bot_reply or "")
    return bool(PANIC_FULL_MARKER in t and PANIC_PHOTO_ASK_MARKER in t)
""",
    """def should_arm_panic_photo_await(bot_reply: str) -> bool:
    t = _t(bot_reply or "")
    return bool(PANIC_FULL_MARKER in t and PANIC_PHOTO_ASK_MARKER in t)


_PANIC_DIAGNOSIS_MARKERS = (
    "глянул по скрину",
    "глянул по логу",
    "расшифровка panic",
    "неисправная деталь",
    "smc panic →",
    "missing sensor →",
    "sep panic",
)

_PANIC_ASK_AGAIN_MARKERS = (
    "panic-full",
    "пришлите сюда скрин",
    "пришлите, пожалуйста, скрин",
    "пришлите скрин",
    "данные аналитики",
)


def is_panic_diagnosis_reply(text: str) -> bool:
    t = _t(text or "")
    return any(m in t for m in _PANIC_DIAGNOSIS_MARKERS)


def is_panic_screenshot_ask(text: str) -> bool:
    # Bot message that asks client to send panic-full screenshot.
    t = _t(text or "")
    if not t:
        return False
    if PANIC_PHOTO_ASK_MARKER in t and PANIC_FULL_MARKER in t:
        return True
    has_ask = any(m in t for m in _PANIC_ASK_AGAIN_MARKERS)
    return bool(has_ask and ("скрин" in t or "panic" in t or "аналитик" in t))


def should_suppress_stale_panic_ask(
    outgoing: str,
    recent_bot_texts: Optional[List[str]] = None,
) -> bool:
    # After typing delay: don't re-ask for screenshot if diagnosis already went out.
    if not is_panic_screenshot_ask(outgoing or ""):
        return False
    if is_panic_diagnosis_reply(outgoing or ""):
        return False
    for prev in recent_bot_texts or []:
        if is_panic_diagnosis_reply(prev or ""):
            return True
    return False
""",
    "faq suppress helpers",
)

must(
    CS,
    """    should_arm_panic_photo_await,
""",
    """    should_arm_panic_photo_await,
    should_suppress_stale_panic_ask,
""",
    "cs import",
)

must(
    CS,
    """        lo, hi = typing_seconds if typing_seconds else (15, 37)
        delay = random.uniform(float(lo), float(hi))
        logger.info(delay_log, seconds=round(delay, 1))
        await asyncio.sleep(delay)

        from app.models import Conversation
        from sqlalchemy import select

        conv_row = await self.session.execute(
            select(Conversation).where(Conversation.avito_chat_id == avito_chat_id)
        )
        conv_obj = conv_row.scalar_one_or_none()
        if (not skip_takeover_check) and _is_in_human_takeover(
            avito_chat_id,
            conv_obj.context_json if conv_obj else None,
        ):
            logger.info("send_cancelled_human_takeover", chat_id=avito_chat_id)
            return None

        await self.avito.send_message(avito_chat_id, prepared)
""",
    """        lo, hi = typing_seconds if typing_seconds else (15, 37)
        delay = random.uniform(float(lo), float(hi))
        logger.info(delay_log, seconds=round(delay, 1))
        await asyncio.sleep(delay)

        from app.models import Conversation
        from sqlalchemy import select

        conv_row = await self.session.execute(
            select(Conversation).where(Conversation.avito_chat_id == avito_chat_id)
        )
        conv_obj = conv_row.scalar_one_or_none()
        if (not skip_takeover_check) and _is_in_human_takeover(
            avito_chat_id,
            conv_obj.context_json if conv_obj else None,
        ):
            logger.info("send_cancelled_human_takeover", chat_id=avito_chat_id)
            return None

        # Гонка: клиент прислал фото, пока ждали delay на «iPhone 11» —
        # не дублировать «пришлите скрин panic-full» после уже данной расшифровки.
        try:
            recent_bots = await self._get_recent_bot_texts(
                conversation_id, limit=4, within_seconds=600
            )
            if should_suppress_stale_panic_ask(prepared, recent_bots):
                logger.info(
                    "send_cancelled_stale_panic_ask",
                    chat_id=avito_chat_id,
                    preview=(prepared or "")[:80],
                )
                return None
        except Exception as _e_stale:
            logger.warning("stale_panic_ask_check_failed", error=str(_e_stale))

        await self.avito.send_message(avito_chat_id, prepared)
""",
    "cs post-delay suppress",
)

print("DONE")
