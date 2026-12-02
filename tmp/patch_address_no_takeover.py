#!/usr/bin/env python3
"""After office-invite confirm: do NOT pause bot 1h; ignore image echo takeover."""
from pathlib import Path

wh = Path("/root/avito-bot/app/api/webhook.py")
t = wh.read_text(encoding="utf-8")

# 1) After office invite confirm — clear takeover instead of activating
old_confirm = '''                            mark_approved(avito_chat_id)
                            clear_pending(avito_chat_id)
                            _activate_human_takeover(avito_chat_id)
                            await _persist_human_takeover(session, avito_chat_id)
                            await _send(
                                "✅ Ответ клиенту отправлен (без адреса — самовывоз через Авито)"
                            )
'''
new_confirm = '''                            mark_approved(avito_chat_id)
                            clear_pending(avito_chat_id)
                            # Не ставим 1ч паузу: клиент часто сразу спрашивает
                            # про выезд / самовывоз / время — бот должен отвечать.
                            await _clear_human_takeover(session, avito_chat_id)
                            await _send(
                                "✅ Ответ клиенту отправлен (без адреса — самовывоз через Авито). "
                                "Бот продолжает отвечать в этом чате."
                            )
'''
if "Бот продолжает отвечать в этом чате" not in t:
    if old_confirm not in t:
        raise SystemExit("office confirm takeover block not found")
    t = t.replace(old_confirm, new_confirm, 1)
    print("OK confirm no takeover")
else:
    print("SKIP confirm")

# 2) Outgoing image/empty echo: if bot recently sent something, don't takeover
old_own = '''        if not _is_bot_message(chat_id, content or ""):
            _activate_human_takeover(chat_id)
            await _persist_human_takeover(session, chat_id)
            preview = (content or message_type or "")[:50]
            logger.info(
                "human_takeover_activated",
                chat_id=chat_id,
                pause_min=HUMAN_TAKEOVER_SECONDS // 60,
                content_preview=preview,
            )
'''
new_own = '''        # Эхо исходящего image/file от бота (Авито шлёт webhook без текста) —
        # не считать ручным ответом и не глушить бота на час.
        _is_media_echo = (message_type or "") in (
            "image",
            "photo",
            "link",
            "item",
            "file",
            "video",
            "voice",
        ) and not (content or "").strip()
        if _is_media_echo and _bot_recently_active(chat_id, within_sec=120):
            logger.info(
                "bot_media_echo_skip_takeover",
                chat_id=chat_id,
                message_type=message_type,
            )
            return {"status": "ok", "note": "bot media echo"}
        if not _is_bot_message(chat_id, content or ""):
            _activate_human_takeover(chat_id)
            await _persist_human_takeover(session, chat_id)
            preview = (content or message_type or "")[:50]
            logger.info(
                "human_takeover_activated",
                chat_id=chat_id,
                pause_min=HUMAN_TAKEOVER_SECONDS // 60,
                content_preview=preview,
            )
'''
if "bot_media_echo_skip_takeover" not in t:
    if old_own not in t:
        raise SystemExit("own-message takeover block not found")
    t = t.replace(old_own, new_own, 1)
    print("OK media echo skip")
else:
    print("SKIP media echo")

# 3) Helper _bot_recently_active near _is_bot_message
helper = '''
def _bot_recently_active(chat_id: str, within_sec: int = 120) -> bool:
    """True if bot registered an outgoing message in this chat recently."""
    bucket = _bot_sent_messages.get(chat_id) or {}
    if not bucket:
        return False
    now = time.time()
    return any(now - float(ts) <= within_sec for ts in bucket.values())


'''
if "def _bot_recently_active(" not in t:
    anchor = "def _is_bot_message(chat_id: str, content: str) -> bool:"
    if anchor not in t:
        raise SystemExit("_is_bot_message not found")
    t = t.replace(anchor, helper + anchor, 1)
    print("OK helper")
else:
    print("SKIP helper")

wh.write_text(t, encoding="utf-8")

# Clear takeover on the stuck Face ID / address chat
print("DONE file")
