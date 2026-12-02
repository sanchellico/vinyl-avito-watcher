#!/usr/bin/env python3
from pathlib import Path

CSR = Path("/root/avito-bot/app/services/chat_history_reset.py")
WH = Path("/root/avito-bot/app/api/webhook.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")

# --- chat_history_reset: focus chat + pending ocr key ---
t = CSR.read_text(encoding="utf-8")
if "set_admin_focus_avito_chat" not in t:
    insert = '''
ADMIN_FOCUS_AVITO_CHAT_KEY = "bot:admin_focus_avito_chat"
ADMIN_FOCUS_TTL_SEC = 7 * 24 * 3600


def set_admin_focus_avito_chat(avito_chat_id: str) -> None:
    """Последний Avito-чат с активностью — цель для голого /forget."""
    chat_id = (avito_chat_id or "").strip()
    if not chat_id:
        return
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        r.setex(ADMIN_FOCUS_AVITO_CHAT_KEY, ADMIN_FOCUS_TTL_SEC, chat_id)
        r.close()
    except Exception as e:
        logger.warning("focus_chat_set_failed", chat_id=chat_id, error=str(e))


def get_admin_focus_avito_chat() -> str:
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        v = r.get(ADMIN_FOCUS_AVITO_CHAT_KEY) or ""
        r.close()
        return (v or "").strip()
    except Exception:
        return ""


def resolve_forget_target(
    token: str = "",
    *,
    reply_blob: str = "",
) -> str:
    """u2i-… | last | пусто → focus | reply: из TG."""
    import re as _re

    tok = (token or "").strip()
    if tok.lower() in ("last", "последний", "текущий", "last"):
        tok = ""
    if tok.startswith("u2i-") or tok.startswith("u2u-"):
        return tok.split()[0]
    if reply_blob:
        m = _re.search(r"reply:([\\w.~-]+)", reply_blob)
        if m:
            return m.group(1)
    if not tok:
        return get_admin_focus_avito_chat()
    return tok.split()[0]


'''
    anchor = "def _clear_redis_chat_keys(chat_id: str) -> None:"
    if anchor not in t:
        raise SystemExit("csr anchor missing")
    t = t.replace(anchor, insert + anchor, 1)

    t = t.replace(
        '            f"bot:avito_panic_await:{chat_id}",',
        '            f"bot:avito_panic_await:{chat_id}",\n'
        '            f"bot:avito_panic_pending_ocr:{chat_id}",',
        1,
    )
    CSR.write_text(t, encoding="utf-8")
    print("OK chat_history_reset")
else:
    print("SKIP chat_history_reset")

# --- webhook: focus on inbound + forget ---
wh = WH.read_text(encoding="utf-8")

if "set_admin_focus_avito_chat" not in wh:
    old = '''    chat_id = str(value.get("chat_id", ""))
    user_id = value.get("user_id") or value.get("author_id") or 0
'''
    new = '''    chat_id = str(value.get("chat_id", ""))
    user_id = value.get("user_id") or value.get("author_id") or 0
    if chat_id:
        try:
            from app.services.chat_history_reset import set_admin_focus_avito_chat

            set_admin_focus_avito_chat(chat_id)
        except Exception:
            pass
'''
    if old not in wh:
        raise SystemExit("wh chat_id anchor missing")
    wh = wh.replace(old, new, 1)
    print("OK webhook focus")

old_forget = '''        elif text.startswith("/forget"):
            from app.services.chat_history_reset import forget_avito_chat

            rest = text[len("/forget"):].strip()
            target = rest.split()[0] if rest else ""
            if not target and reply_to:
                blob = (reply_to.text or "") + "\\n" + (
                    getattr(reply_to, "caption", None) or ""
                )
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
'''

new_forget = '''        elif text.lower().startswith("/forget") or text.lower().startswith("/фогет"):
            from app.services.chat_history_reset import (
                forget_avito_chat,
                resolve_forget_target,
                get_admin_focus_avito_chat,
            )

            low = text.lower()
            if low.startswith("/фогет"):
                rest = text[len("/фогет"):].strip()
            else:
                rest = text[len("/forget"):].strip()
            reply_blob = ""
            if reply_to:
                reply_blob = (reply_to.text or "") + "\\n" + (
                    getattr(reply_to, "caption", None) or ""
                )
            target = resolve_forget_target(rest, reply_blob=reply_blob)
            if not target:
                focus = get_admin_focus_avito_chat() or "—"
                await _send(
                    "Не нашёл чат для сброса.\\n"
                    f"Последний активный: <code>{focus}</code>\\n\\n"
                    "Варианты:\\n"
                    "• reply на уведомление с <code>/forget</code>\\n"
                    "• <code>/forget last</code> — последний диалог\\n"
                    "• <code>/forget u2i-...</code>"
                )
                return {"status": "ok"}
'''

if old_forget not in wh:
    # may already be partially patched — try simpler replace of elif line only
    raise SystemExit("forget block missing")
wh = wh.replace(old_forget, new_forget, 1)

help_old = "или reply на уведомление с <code>/forget</code>"
if help_old in wh:
    wh = wh.replace(
        help_old,
        "или <code>/forget last</code> (последний активный чат)",
        1,
    )

WH.write_text(wh, encoding="utf-8")
print("OK webhook forget")

# --- duplicate stub: не «ответ выше» на приветствие ---
faq = FAQ.read_text(encoding="utf-8")
if "def pick_duplicate_short_reply" in faq and "_GREETING_ACK" not in faq:
    old_pick = '''def pick_duplicate_short_reply(seed: str = "") -> str:
    if not DUPLICATE_SHORT_REPLIES:
        return "Уже отвечал на это."
    idx = sum(ord(c) for c in (seed or "x")) % len(DUPLICATE_SHORT_REPLIES)
    return DUPLICATE_SHORT_REPLIES[idx]
'''
    new_pick = '''_GREETING_ONLY_RE = re.compile(
    r"^(?:здравств|добрый\\s+день|добр\\w+\\s+(?:день|вечер|утро)|"
    r"привет|хай|hello|hi)\\b",
    re.I,
)

_GREETING_FRESH_REPLIES = (
    "Здравствуйте. Чем помочь?",
    "Добрый день. Что у вас за вопрос?",
    "Привет. Напишите, что нужно по телефону или запчасти.",
)


def pick_duplicate_short_reply(seed: str = "") -> str:
    s = _t(seed or "")
    if s and _GREETING_ONLY_RE.search(s):
        idx = sum(ord(c) for c in (seed or "x")) % len(_GREETING_FRESH_REPLIES)
        return _GREETING_FRESH_REPLIES[idx]
    if not DUPLICATE_SHORT_REPLIES:
        return "Уже отвечал на это."
    idx = sum(ord(c) for c in (seed or "x")) % len(DUPLICATE_SHORT_REPLIES)
    return DUPLICATE_SHORT_REPLIES[idx]
'''
    if old_pick not in faq:
        raise SystemExit("pick_duplicate missing")
    faq = faq.replace(old_pick, new_pick, 1)
    # remove worst stub
    faq = faq.replace(
        '    "Ответ выше в чате.",\n',
        "",
        1,
    )
    FAQ.write_text(faq, encoding="utf-8")
    print("OK faq duplicate greet")
else:
    print("SKIP faq")

import py_compile

py_compile.compile(str(CSR), doraise=True)
py_compile.compile(str(WH), doraise=True)
py_compile.compile(str(FAQ), doraise=True)
print("DONE")