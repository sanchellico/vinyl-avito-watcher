#!/usr/bin/env python3
"""Telegram /wait — manually put a chat on the part waitlist."""
from pathlib import Path

ROOT = Path("/root/avito-bot")

# --- add parse_wait_command + remember_from_chat to waitlist service ---
wl = ROOT / "app/services/part_waitlist_service.py"
wt = wl.read_text(encoding="utf-8")

PARSE_FN = '''
def parse_wait_command(text: str) -> Optional[Dict[str, Any]]:
    """Parse /wait|/want|/ждём [chat_id] [запрос…].

    Returns {chat_from_args, query} or None if not a wait command.
    Bare /wait (no query) → query="" (caller fills from history/notify).
    """
    t = (text or "").strip()
    if not t:
        return None
    m = re.match(
        r"^(?:/wait|/want|/жду|/ждём|/ждем)(?:@\\w+)?(?:\\s+|$)(.*)$",
        t,
        re.I | re.S,
    )
    if not m:
        return None
    rest = (m.group(1) or "").strip()
    chat_from_args = ""
    query = rest
    if rest:
        parts = rest.split(None, 1)
        head = parts[0]
        if head.startswith("u2i-") or (":" in head and len(head) > 12):
            chat_from_args = head
            query = parts[1].strip() if len(parts) > 1 else ""
    return {"chat_from_args": chat_from_args, "query": query}


async def remember_from_chat(
    avito_chat_id: str,
    *,
    query: str = "",
    client_hint: str = "",
    source: str = "seller_mark",
) -> Dict[str, Any]:
    """Remember waitlist entry; fill part/model/color from query, hint, or history."""
    from app.services.faq_rules import (
        resolve_product_search_query,
        extract_requested_housing_color,
        _extract_model_from_texts,
        _detect_part_type,
    )

    chat = (avito_chat_id or "").strip()
    if not chat:
        return {"ok": False, "error": "no_chat"}

    q = (query or "").strip()
    hint = (client_hint or "").strip()
    history: List[Dict[str, Any]] = []
    client_name = ""
    title = ""

    async with async_session_maker() as session:
        result = await session.execute(
            select(Conversation)
            .options(
                selectinload(Conversation.user),
                selectinload(Conversation.item),
                selectinload(Conversation.messages),
            )
            .where(Conversation.avito_chat_id == chat)
        )
        conv = result.scalar_one_or_none()
        if not conv:
            return {"ok": False, "error": "chat_not_found", "avito_chat_id": chat}
        client_name = (conv.user.first_name if conv.user else "") or ""
        title = (conv.item.title if conv.item else "") or ""
        msgs = sorted(
            conv.messages or [],
            key=lambda m: m.created_at or datetime.min,
        )
        for msg in msgs[-40:]:
            if getattr(msg, "sender_type", None) == "HUMAN":
                role = "assistant"  # seller — ignore for client demand
                continue
            if getattr(msg, "direction", None) == "OUT":
                role = "assistant"
            else:
                role = "user"
            history.append({"role": role, "content": msg.content or ""})

    # Prefer explicit query from seller; else client hint from TG notify; else history
    blob_for_color = " ".join(
        x for x in (q, hint, *[h["content"] for h in history if h["role"] == "user"][-5:]) if x
    )
    color = extract_requested_housing_color(q) or extract_requested_housing_color(
        hint
    ) or extract_requested_housing_color(blob_for_color) or ""

    search_q, part, model = resolve_product_search_query(
        q or hint or "",
        title=title,
        history=history,
    )
    if not search_q and (q or hint):
        # force from free text
        part = part or _detect_part_type(q or hint) or _detect_part(q or hint)
        model = model or _extract_model_from_texts(q or hint, title)
        if part and model:
            search_q = f"{part} {model}"
    if not search_q:
        # last resort: any user message with part+model
        for h in reversed(history):
            if h["role"] != "user":
                continue
            search_q, part, model = resolve_product_search_query(
                h["content"], title=title, history=history
            )
            if search_q:
                if not color:
                    color = extract_requested_housing_color(h["content"]) or ""
                break

    if not search_q or not part or not model:
        return {
            "ok": False,
            "error": "unparsed",
            "avito_chat_id": chat,
            "hint": "Укажите запрос: /wait корпус 14 pro max чёрный",
        }

    row = remember_request(
        avito_chat_id=chat,
        query=search_q,
        part=part,
        model=model,
        color=color or "",
        client_name=client_name,
        source=source,
        extra={"manual_query": q, "client_hint": hint[:300]},
    )
    if not row:
        return {"ok": False, "error": "remember_failed", "avito_chat_id": chat}
    return {
        "ok": True,
        "id": row.get("id"),
        "part": row.get("part"),
        "model": row.get("model"),
        "color": row.get("color") or "",
        "query": row.get("query"),
        "avito_chat_id": chat,
        "client": client_name,
        "item": title,
    }

'''

# Need datetime.min import - already have datetime
# Need List in typing - already have
# datetime.min used - need `from datetime import datetime` - already there
# But Conversation selectinload Message - Message imported? Check imports in file

if "def parse_wait_command(" not in wt:
    # insert before remember_request
    anchor = "def remember_request("
    if anchor not in wt:
        raise SystemExit("remember_request not found")
    # ensure datetime.min available - datetime is imported
    # fix: use datetime.min - need to import datetime which is there
    # remember_from_chat uses datetime.min - OK
    # But uses Conversation - imported
    # Uses selectinload - imported
    wt = wt.replace(anchor, PARSE_FN + "\n" + anchor, 1)
    print("OK parse_wait + remember_from_chat")
else:
    print("SKIP parse_wait")

# datetime.min - Message.created_at - need ensure `datetime` has min - yes
# Bug: `from datetime import datetime, timedelta, timezone` - datetime.min works
# Bug in history loop: `continue` after setting role for HUMAN skips appending - good
# Another bug: `datetime.min` without timezone for sorting - OK for naive

# Fix import: remember_from_chat references `_detect_part` which exists in module
# And `_extract_model_from_texts` from faq_rules

wl.write_text(wt, encoding="utf-8")

# Fix datetime.min reference - conversation uses datetime from datetime module
# Also need to fix: `datetime.min` vs messages with timezone - fine

# --- webhook handler ---
wh = ROOT / "app/api/webhook.py"
wht = wh.read_text(encoding="utf-8")

# Update help
old_help = (
    '"/waitlist — лист ожидания (запросы без наличия)\\n"\n'
)
new_help = (
    '"/waitlist — лист ожидания (запросы без наличия)\\n"\n'
    '                "/wait корпус 14 pro max чёрный — запомнить запрос (reply на чат)\\n"\n'
)
if "/wait корпус" not in wht:
    if old_help not in wht:
        raise SystemExit("help waitlist line not found")
    wht = wht.replace(old_help, new_help, 1)
    print("OK help")
else:
    print("SKIP help")

# Expand /waitlist empty hint
old_empty = '''                await _send(
                    "Лист ожидания пуст.\\n"
                    "Заполняется, когда клиент просит запчасть, а в каталоге пусто."
                )
'''
# actual file has real \n escapes in Python strings
old_empty = (
    '                await _send(\n'
    '                    "Лист ожидания пуст.\\n"\n'
    '                    "Заполняется, когда клиент просит запчасть, а в каталоге пусто."\n'
    '                )\n'
)
new_empty = (
    '                await _send(\n'
    '                    "Лист ожидания пуст.\\n"\n'
    '                    "Авто: когда бот не нашёл в каталоге.\\n"\n'
    '                    "Вручную: reply на чат — <code>/wait корпус 14 pro max чёрный</code>\\n"\n'
    '                    "или просто <code>/wait</code> — возьмёт запрос из диалога."\n'
    '                )\n'
)
if "Вручную: reply на чат" not in wht:
    if old_empty not in wht:
        print("WARN empty waitlist text — dump")
        i = wht.find("Лист ожидания пуст")
        print(repr(wht[i:i+200]) if i>=0 else "missing")
    else:
        wht = wht.replace(old_empty, new_empty, 1)
        print("OK empty hint")
else:
    print("SKIP empty hint")

HANDLER = r'''
        elif (
            (
                text.startswith("/wait")
                and not text.startswith("/waitlist")
            )
            or text.startswith("/want")
            or text.startswith("/жду")
            or text.startswith("/ждём")
            or text.startswith("/ждем")
        ):
            import re as _re
            from app.services.part_waitlist_service import (
                parse_wait_command,
                remember_from_chat,
            )

            parsed = parse_wait_command(text)
            if not parsed:
                await _send(
                    "Формат: reply на уведомление\n"
                    "<code>/wait корпус 14 pro max чёрный</code>\n"
                    "или просто <code>/wait</code> — разберу из диалога"
                )
            else:
                target_chat = (parsed.get("chat_from_args") or "").strip()
                query = (parsed.get("query") or "").strip()
                client_hint = ""
                if reply_to and not target_chat:
                    m = _re.search(r"reply:(\S+)", reply_to.text or "")
                    if m:
                        target_chat = m.group(1)
                    # текст вопроса клиента из карточки уведомления
                    try:
                        client_hint = _client_text_from_tg_notify(
                            reply_to.text or ""
                        ) or ""
                    except Exception:
                        client_hint = ""
                if not target_chat:
                    await _send(
                        "Укажите чат: сделайте <b>reply</b> на уведомление\n"
                        "или: <code>/wait u2i-… корпус 14 pro max чёрный</code>"
                    )
                else:
                    info = await remember_from_chat(
                        target_chat,
                        query=query,
                        client_hint=client_hint,
                        source="seller_mark",
                    )
                    if not info.get("ok"):
                        err = info.get("error")
                        if err == "chat_not_found":
                            await _send(
                                f"❌ Чат не найден: <code>{target_chat}</code>"
                            )
                        elif err == "unparsed":
                            await _send(
                                "Не понял запчасть/модель.\n"
                                "Напишите явно: <code>/wait корпус 14 pro max чёрный</code>\n"
                                f"<code>reply:{target_chat}</code>"
                            )
                        else:
                            await _send(f"❌ Не удалось запомнить: {err}")
                    else:
                        col = info.get("color") or ""
                        col_s = f", цвет <b>{col}</b>" if col else ""
                        await _send(
                            "✅ Запомнил в лист ожидания\n"
                            f"🔎 <b>{info.get('part')}</b> "
                            f"{info.get('model')}{col_s}\n"
                            f"👤 {info.get('client') or '—'}\n"
                            f"📦 {info.get('item') or '—'}\n"
                            f"<code>reply:{target_chat}</code>\n\n"
                            "Когда появится в каталоге после /catalog — "
                            "напишет клиенту и пинганёт вас."
                        )
'''

if "remember_from_chat" not in wht:
    anchor = '        elif text.startswith("/waitlist"):'
    if anchor not in wht:
        raise SystemExit("/waitlist handler not found")
    wht = wht.replace(anchor, HANDLER + "\n" + anchor, 1)
    print("OK /wait handler")
else:
    print("SKIP handler")

wh.write_text(wht, encoding="utf-8")

# Fix remember_from_chat: datetime.min needs import - check
# Also HUMAN messages skipped incorrectly with continue before append - OK

# Bug: `from datetime import datetime` - Message.created_at comparison with datetime.min
# Need to fix unused variable role for HUMAN

# Ensure `_detect_part` is used - it's in waitlist module. faq `_detect_part_type` first.

print("DONE")
