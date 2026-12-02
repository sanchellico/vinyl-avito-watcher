#!/usr/bin/env python3
"""Add MSK timestamps to dialogue chronology + current time for LLM."""
from pathlib import Path

cs = Path("/root/avito-bot/app/services/conversation_service.py")
t = cs.read_text(encoding="utf-8")

# --- imports ---
old_imp = "from datetime import datetime, timedelta\n"
new_imp = (
    "from datetime import datetime, timedelta, timezone\n"
    "from zoneinfo import ZoneInfo\n"
)
if "ZoneInfo" not in t.split("from zoneinfo", 1)[0][:2500] and "from zoneinfo import ZoneInfo" not in t:
    if old_imp not in t:
        raise SystemExit("import datetime not found")
    t = t.replace(old_imp, new_imp, 1)
    print("OK imports")
else:
    print("SKIP imports")

# --- helpers near top (after imports / before first heavy def) ---
HELPERS = '''
MSK = ZoneInfo("Europe/Moscow")
_WEEKDAY_RU = (
    "понедельник",
    "вторник",
    "среда",
    "четверг",
    "пятница",
    "суббота",
    "воскресенье",
)


def _as_msk(dt: Optional[datetime]) -> Optional[datetime]:
    """DB timestamps are naive UTC (or already aware) → Europe/Moscow."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(MSK)


def _format_now_msk(now: Optional[datetime] = None) -> str:
    n = now or datetime.now(MSK)
    if n.tzinfo is None:
        n = n.replace(tzinfo=MSK)
    else:
        n = n.astimezone(MSK)
    wd = _WEEKDAY_RU[n.weekday()]
    return f"{wd}, {n.strftime('%d.%m.%Y %H:%M')} МСК"


def _format_msg_ts(dt: Optional[datetime], now_msk: Optional[datetime] = None) -> str:
    """Compact stamp for chronology lines: «24.11 13:24 (вчера)»."""
    local = _as_msk(dt)
    if local is None:
        return "?"
    now = now_msk or datetime.now(MSK)
    if now.tzinfo is None:
        now = now.replace(tzinfo=MSK)
    else:
        now = now.astimezone(MSK)
    stamp = local.strftime("%d.%m %H:%M")
    d_msg = local.date()
    d_now = now.date()
    delta_days = (d_now - d_msg).days
    if delta_days == 0:
        rel = "сегодня"
    elif delta_days == 1:
        rel = "вчера"
    elif delta_days == -1:
        rel = "завтра"  # clock skew / future-dated
    elif 2 <= delta_days <= 7:
        rel = f"{delta_days} дн. назад"
    elif delta_days > 7:
        rel = local.strftime("%d.%m.%Y")
    else:
        rel = f"через {-delta_days} дн."
    return f"{stamp} ({rel})"


'''

if "def _format_msg_ts(" not in t:
    # insert after MSK-less area — right before first FAREWELL or after imports block
    # Prefer after GREETING_NO_REPEAT if exists, else after imports
    anchor = None
    for cand in (
        "GREETING_NO_REPEAT_SECONDS",
        "FAREWELL_PHRASES = [",
        "DELIVERY_RECEIVED_INTROS",
    ):
        if cand in t:
            # insert BEFORE farewell phrases / after greeting constant line
            if cand.startswith("GREETING"):
                # find end of that assignment line
                idx = t.find(cand)
                nl = t.find("\n", idx)
                t = t[: nl + 1] + "\n" + HELPERS + t[nl + 1 :]
            else:
                t = t.replace(cand, HELPERS + cand, 1)
            anchor = cand
            break
    if not anchor:
        raise SystemExit("no anchor for helpers")
    print(f"OK helpers before {anchor}")
else:
    print("SKIP helpers")

# --- rewrite _get_conversation_history ---
old_hist = '''    async def _get_conversation_history(self, conversation_id: UUID, limit: int = 30):
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = list(reversed(result.scalars().all()))
        history = []
        role_lines = []
        has_human = False
        for msg in messages:
            text = (msg.content or "").strip()
            if not text:
                continue
            if msg.sender_type == "HUMAN":
                has_human = True
                role_lines.append(f"ПРОДАВЕЦ: {text}")
                # Человека не кладём в chat-turns: модель иначе копирует пометки в ответ.
                continue
            if msg.direction == "OUT":
                role_lines.append(f"БОТ: {text}")
                history.append({"role": "assistant", "content": text})
            else:
                role_lines.append(f"КЛИЕНТ: {text}")
                history.append({"role": "user", "content": text})
        return history, role_lines, has_human
'''

new_hist = '''    async def _get_conversation_history(self, conversation_id: UUID, limit: int = 30):
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = list(reversed(result.scalars().all()))
        history = []
        role_lines = []
        has_human = False
        now_msk = datetime.now(MSK)
        for msg in messages:
            text = (msg.content or "").strip()
            if not text:
                continue
            ts = _format_msg_ts(getattr(msg, "created_at", None), now_msk)
            if msg.sender_type == "HUMAN":
                has_human = True
                role_lines.append(f"[{ts}] ПРОДАВЕЦ: {text}")
                # Человека не кладём в chat-turns: модель иначе копирует пометки в ответ.
                continue
            if msg.direction == "OUT":
                role_lines.append(f"[{ts}] БОТ: {text}")
                history.append({"role": "assistant", "content": text})
            else:
                role_lines.append(f"[{ts}] КЛИЕНТ: {text}")
                history.append({"role": "user", "content": text})
        return history, role_lines, has_human
'''

if old_hist not in t:
    raise SystemExit("_get_conversation_history block not found")
t = t.replace(old_hist, new_hist, 1)
print("OK history")

# --- chronology system prompt block ---
old_chrono = '''        if history_role_lines:
            system_content += (
                "\\n\\nХРОНОЛОГИЯ ДИАЛОГА (только для тебя, эти пометки НЕЛЬЗЯ писать клиенту):\\n"
                + "\\n".join(history_role_lines[-30:])
                + "\\nКЛИЕНТ — входящие покупателя. ПРОДАВЕЦ — живой владелец аккаунта, это не ты. "
                "БОТ — твои прошлые ответы. В исходящем тексте не используй слова «КЛИЕНТ», «ПРОДАВЕЦ», «входящее»."
            )
'''

new_chrono = '''        if history_role_lines:
            system_content += (
                f"\\n\\nСЕЙЧАС: {_format_now_msk()}\\n"
                "ХРОНОЛОГИЯ ДИАЛОГА (только для тебя; метки [дата] и роли НЕЛЬЗЯ писать клиенту):\\n"
                + "\\n".join(history_role_lines[-30:])
                + "\\nКЛИЕНТ — входящие покупателя. ПРОДАВЕЦ — живой владелец аккаунта, это не ты. "
                "БОТ — твои прошлые ответы. "
                "Слова «сегодня»/«завтра»/«вечером» в сообщениях считай от ДАТЫ ТОГО сообщения "
                "(метка в начале строки), а не от текущего момента. "
                "Если договорённость про «завтра» уже в прошлом относительно СЕЙЧАС — "
                "не подтверждай её как будущую; уточни актуальный день. "
                "В исходящем тексте не используй слова «КЛИЕНТ», «ПРОДАВЕЦ», «входящее» "
                "и не копируй метки времени."
            )
'''

if old_chrono not in t:
    # try without escaped - the file has real newlines
    old_chrono2 = """        if history_role_lines:
            system_content += (
                \"\\n\\nХРОНОЛОГИЯ ДИАЛОГА (только для тебя, эти пометки НЕЛЬЗЯ писать клиенту):\\n\"
                + \"\\n\".join(history_role_lines[-30:])
                + \"\\nКЛИЕНТ — входящие покупателя. ПРОДАВЕЦ — живой владелец аккаунта, это не ты. \"
                \"БОТ — твои прошлые ответы. В исходящем тексте не используй слова «КЛИЕНТ», «ПРОДАВЕЦ», «входящее».\"
            )
"""
    # Read actual snippet from file via markers
    start = t.find("        if history_role_lines:\n            system_content += (\n                \"\\n\\nХРОНОЛОГИЯ ДИАЛОГА")
    if start < 0:
        start = t.find("ХРОНОЛОГИЯ ДИАЛОГА (только для тебя")
        if start < 0:
            raise SystemExit("chronology block not found")
        # back up to `if history_role_lines`
        start = t.rfind("if history_role_lines:", 0, start)
        start = t.rfind("\n", 0, start) + 1
    # find end of this if-block's system_content += (...)
    end = t.find("В исходящем тексте не используй слова «КЛИЕНТ», «ПРОДАВЕЦ», «входящее».\"\n            )", start)
    if end < 0:
        raise SystemExit("chronology end not found")
    end = t.find("\n", end + len("В исходящем тексте не используй слова «КЛИЕНТ», «ПРОДАВЕЦ», «входящее».\"\n            )")) + 1
    old_block = t[start:end]
    new_block = """        if history_role_lines:
            system_content += (
                f\"\\n\\nСЕЙЧАС: {_format_now_msk()}\\n\"
                \"ХРОНОЛОГИЯ ДИАЛОГА (только для тебя; метки [дата] и роли НЕЛЬЗЯ писать клиенту):\\n\"
                + \"\\n\".join(history_role_lines[-30:])
                + \"\\nКЛИЕНТ — входящие покупателя. ПРОДАВЕЦ — живой владелец аккаунта, это не ты. \"
                \"БОТ — твои прошлые ответы. \"
                \"Слова «сегодня»/«завтра»/«вечером» в сообщениях считай от ДАТЫ ТОГО сообщения \"
                \"(метка в начале строки), а не от текущего момента. \"
                \"Если договорённость про «завтра» уже в прошлом относительно СЕЙЧАС — \"
                \"не подтверждай её как будущую; уточни актуальный день. \"
                \"В исходящем тексте не используй слова «КЛИЕНТ», «ПРОДАВЕЦ», «входящее» \"
                \"и не копируй метки времени.\"
            )
"""
    t = t[:start] + new_block + t[end:]
    print("OK chronology (slice replace)")
else:
    t = t.replace(old_chrono, new_chrono, 1)
    print("OK chronology")

cs.write_text(t, encoding="utf-8")
print("DONE")
