#!/usr/bin/env python3
"""Add /forget to wipe Avito chat message history (test dialogs); clear two known chats."""
from pathlib import Path

CS = Path("/root/avito-bot/app/services/conversation_service.py")
WH = Path("/root/avito-bot/app/api/webhook.py")

# --- helper module (small, dedicated) ---
helper = Path("/root/avito-bot/app/services/chat_history_reset.py")
helper.write_text(
    '''"""Wipe bot-visible history for a single Avito chat (test / technical dialogs)."""
from __future__ import annotations

from typing import Any, Dict, Optional

import structlog
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Conversation, Message

logger = structlog.get_logger()


def _clear_redis_chat_keys(chat_id: str) -> None:
    if not chat_id:
        return
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        patterns = [
            f"bot:avito_panic_await:{chat_id}",
            f"bot:stock_confirm_pending:{chat_id}",
            f"bot:mb_catalog_pending:{chat_id}",
            f"bot:office_invite_pending:{chat_id}",
        ]
        for key in patterns:
            try:
                r.delete(key)
            except Exception:
                pass
        # display/housing confirm keys if any
        for key in r.scan_iter(match=f"bot:*{chat_id}*", count=50):
            try:
                r.delete(key)
            except Exception:
                pass
        r.close()
    except Exception as e:
        logger.warning("forget_redis_clear_failed", chat_id=chat_id, error=str(e))


async def forget_avito_chat(
    session: AsyncSession,
    avito_chat_id: str,
) -> Dict[str, Any]:
    """Delete all messages for chat; clear mute/pending. Conversation row kept."""
    chat_id = (avito_chat_id or "").strip()
    if not chat_id:
        return {"ok": False, "error": "empty chat_id"}

    result = await session.execute(
        select(Conversation).where(Conversation.avito_chat_id == chat_id)
    )
    conv = result.scalar_one_or_none()
    if not conv:
        _clear_redis_chat_keys(chat_id)
        return {"ok": True, "chat_id": chat_id, "deleted": 0, "note": "no conversation row"}

    cnt = await session.execute(
        select(Message.id).where(Message.conversation_id == conv.id)
    )
    n = len(cnt.fetchall())
    await session.execute(
        delete(Message).where(Message.conversation_id == conv.id)
    )

    ctx = dict(conv.context_json or {}) if isinstance(conv.context_json, dict) else {}
    ctx.pop("bot_muted", None)
    ctx.pop("human_takeover_until", None)
    conv.context_json = ctx or None
    conv.last_message_at = None
    await session.commit()

    _clear_redis_chat_keys(chat_id)
    logger.info("avito_chat_forgotten", chat_id=chat_id, deleted=n)
    return {"ok": True, "chat_id": chat_id, "deleted": n}
''',
    encoding="utf-8",
)
print("OK helper")

wh = WH.read_text(encoding="utf-8")

# help line
if "/forget" not in wh:
    old_help = (
        '"В Авито-чате: <code>_</code> — бот молчит навсегда; <code>..</code> — снова отвечает\\n"\n'
    )
    if old_help not in wh:
        # try alternate
        raise SystemExit("FAIL help anchor")
    wh = wh.replace(
        old_help,
        old_help
        + '                "/forget — стереть историю чата для бота (reply на уведомление или /forget chat_id)\\n"\n',
        1,
    )

    # insert command before /status or after /open
    anchor = '        elif text.startswith("/mute"):\n'
    if anchor not in wh:
        raise SystemExit("FAIL mute anchor")
    block = '''        elif text.startswith("/forget"):
            from app.services.chat_history_reset import forget_avito_chat

            rest = text[len("/forget"):].strip()
            target = rest.split()[0] if rest else ""
            if not target and reply_to:
                # reply:<chat_id> in notify text/caption
                blob = (reply_to.text or "") + "\\n" + (getattr(reply_to, "caption", None) or "")
                import re as _re_forget
                m = _re_forget.search(r"reply:([\\w.~-]+)", blob)
                if m:
                    target = m.group(1)
            if not target:
                await _send(
                    "Укажите чат: <code>/forget u2i-...</code> "
                    "или reply на уведомление с <code>/forget</code>."
                )
                return {"status": "ok"}
            try:
                info = await forget_avito_chat(session, target)
                await _clear_human_takeover(session, target)
                await _send(
                    f"🧹 История для бота очищена\\n"
                    f"<code>{target}</code>\\n"
                    f"удалено сообщений: {info.get(\'deleted\', 0)}"
                )
            except Exception as e:
                logger.error("forget_chat_failed", chat_id=target, error=str(e))
                await _send(f"❌ Не удалось очистить: {e}")
            return {"status": "ok"}

'''
    # Fix escapes in block for file write - use real content
    block = (
        '        elif text.startswith("/forget"):\n'
        '            from app.services.chat_history_reset import forget_avito_chat\n'
        '\n'
        '            rest = text[len("/forget"):].strip()\n'
        '            target = rest.split()[0] if rest else ""\n'
        '            if not target and reply_to:\n'
        '                blob = (reply_to.text or "") + "\\n" + (\n'
        '                    getattr(reply_to, "caption", None) or ""\n'
        '                )\n'
        '                import re as _re_forget\n'
        '                m = _re_forget.search(r"reply:([\\w.~-]+)", blob)\n'
        '                if m:\n'
        '                    target = m.group(1)\n'
        '            if not target:\n'
        '                await _send(\n'
        '                    "Укажите чат: <code>/forget u2i-...</code> "\n'
        '                    "или reply на уведомление с <code>/forget</code>."\n'
        '                )\n'
        '                return {"status": "ok"}\n'
        '            try:\n'
        '                info = await forget_avito_chat(session, target)\n'
        '                await _clear_human_takeover(session, target)\n'
        '                deleted = info.get("deleted", 0)\n'
        '                await _send(\n'
        '                    f"🧹 История для бота очищена\\n"\n'
        '                    f"<code>{target}</code>\\n"\n'
        '                    f"удалено сообщений: {deleted}"\n'
        '                )\n'
        '            except Exception as e:\n'
        '                logger.error("forget_chat_failed", chat_id=target, error=str(e))\n'
        '                await _send(f"❌ Не удалось очистить: {e}")\n'
        '            return {"status": "ok"}\n'
        '\n'
    )
    wh = wh.replace(anchor, block + anchor, 1)
    WH.write_text(wh, encoding="utf-8")
    print("OK webhook")
else:
    print("webhook already")

print("DONE patch")
