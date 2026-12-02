#!/usr/bin/env python3
"""After /closed return-day offer, if client says «не могу» — ask when they can (Tue/Wed)."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")

faq = FAQ.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")
prompt = PROMPT.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}\n---\n{old[:200]!r}")
    return text.replace(old, new, 1)


# --- faq_rules: decline handler ---
if "def answer_closed_office_day_decline" not in faq:
    anchor = "SERVICE_VISIT_SCHEDULE_REPLY = ("
    if anchor not in faq:
        raise SystemExit("FAIL: schedule anchor")
    block = '''
_CLOSED_VISIT_OFFER_RE = re.compile(
    r"раньше\\s+понедельник|только\\s+с\\s+понедельник|с\\s+понедельник|"
    r"принять\\s+в\\s+офисе\\s+не\\s+смог|в\\s+офисе\\s+никого\\s+не\\s+будет|"
    r"нет\\s+в\\s+городе|подъезжать\\s+смысла\\s+нет|"
    r"приед\\w*\\s+в\\s+мастерск\\w*.{0,80}только|"
    r"смогу\\s+только\\s+(?:с\\s+|в\\s+)?(?:понедельник|вторник|сред|четверг|пятниц)|"
    r"отправ\\w*\\s+заказ\\s+смогу\\s+только",
    re.IGNORECASE,
)

_VISIT_DAY_DECLINE_RE = re.compile(
    r"^(?:не\\s+могу|не\\s+смогу|не\\s+получится|не\\s+успею|не\\s+выйдет|"
    r"не\\s+подходит|никак|сложно)[.!]?$|"
    r"не\\s+могу\\b|не\\s+смогу\\b|не\\s+получится\\b|не\\s+успею\\b|"
    r"понедельник\\s+не\\s+(?:могу|получа|подход|удоб)|"
    r"не\\s+(?:могу|смогу|удобн)\\w*.{0,24}(?:пн|понедельник)|"
    r"(?:пн|понедельник).{0,24}не\\s+(?:могу|смогу|удобн|подход)",
    re.IGNORECASE,
)

_ALREADY_ASKED_WHEN_RE = re.compile(
    r"когда\\s+сможете(?:\\s+подъехать)?|может[,]?\\s+во\\s+вторник|"
    r"вторник\\s+или\\s+в\\s+сред",
    re.IGNORECASE,
)


def _bot_recently_offered_closed_visit(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Look back through recent assistant turns (skip short duplicate stubs)."""
    seen_assist = 0
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        c = _t(m.get("content") or "")
        if not c:
            continue
        if _ALREADY_ASKED_WHEN_RE.search(c):
            return False
        if _CLOSED_VISIT_OFFER_RE.search(c):
            return True
        # skip «см. ответ выше» / short dupe stubs
        if len(c) < 80 and re.search(
            r"ответ\\s+выше|повторно|см\\.|смотри\\s+выше", c, re.I
        ):
            continue
        seen_assist += 1
        if seen_assist >= 6:
            break
    return False


def answer_closed_office_day_decline(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Клиент не может в день возврата (/closed) — спросить, когда сможет."""
    msg = message or ""
    t = _t(msg).strip()
    if not t or len(t) > 160:
        return None
    try:
        from app.services.temp_notice_service import (
            get_temp_notice,
            get_return_dt,
            weekday_on,
        )
    except Exception:
        return None
    if not get_temp_notice():
        return None
    if not _VISIT_DAY_DECLINE_RE.search(t):
        return None
    if not _bot_recently_offered_closed_visit(history):
        return None
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        if _ALREADY_ASKED_WHEN_RE.search(_t(m.get("content") or "")):
            return None
        break

    rdt = get_return_dt()
    if rdt is not None:
        from datetime import timedelta
        d1 = rdt + timedelta(days=1)
        d2 = rdt + timedelta(days=2)
        return (
            f"Понял. А когда сможете подъехать? "
            f"Может, {weekday_on(d1)} или {weekday_on(d2)}?"
        )
    return "Понял. А когда сможете подъехать — во вторник или в среду?"


'''
    faq = must(faq, anchor, block + anchor, "insert decline")
    FAQ.write_text(faq, encoding="utf-8")
    print("OK faq")
else:
    print("faq already")

# --- conversation_service import ---
cs = CS.read_text(encoding="utf-8")
if "answer_closed_office_day_decline" not in cs:
    cs = must(
        cs,
        "    answer_office_find_question,\n",
        "    answer_office_find_question,\n"
        "    answer_closed_office_day_decline,\n",
        "import decline",
    )
    # Wire at start of temp_notice block — before office_hit gate
    cs = must(
        cs,
        "        if _temp_notice:\n"
        "            _office_re = re.compile(\n",
        "        if _temp_notice:\n"
        "            _day_decline = answer_closed_office_day_decline(\n"
        "                current_message, history=history\n"
        "            )\n"
        "            if _day_decline:\n"
        "                return {\"text\": f\"{greeting_prefix}{_day_decline}\"}\n"
        "            _office_re = re.compile(\n",
        "wire decline in closed",
    )
    CS.write_text(cs, encoding="utf-8")
    print("OK cs wire")
else:
    print("cs already")

# --- LLM static prompt ---
prompt = PROMPT.read_text(encoding="utf-8")
if "ОФИС ЗАКРЫТ: КЛИЕНТ" not in prompt:
    section = (
        "--- ОФИС ЗАКРЫТ: КЛИЕНТ «НЕ МОГУ» В ДЕНЬ ВОЗВРАТА ---\n"
        "Если бот уже сказал, что принять можно только с понедельника (или с даты возврата), "
        "а клиент отвечает «не могу» / «не получится» / «не успею» — НЕ повторяй ту же фразу "
        "и НЕ пиши «см. ответ выше». Спроси: «А когда сможете подъехать? Может, во вторник или в среду?» "
        "(дни — следующие после даты возврата). Предложи также Авито-доставку.\n\n"
    )
    if "--- АДРЕС (ЖЁСТКИЙ ЗАПРЕТ) ---" in prompt:
        prompt = prompt.replace(
            "--- АДРЕС (ЖЁСТКИЙ ЗАПРЕТ) ---",
            section + "--- АДРЕС (ЖЁСТКИЙ ЗАПРЕТ) ---",
            1,
        )
        PROMPT.write_text(prompt, encoding="utf-8")
        print("OK prompt")
    else:
        print("WARN: no prompt anchor")
else:
    print("prompt ok")

# --- dynamic closed LLM block ---
cs = CS.read_text(encoding="utf-8")
dyn_old = (
    'f"Меня нет в городе, вернусь {_ret}. Не предлагай приехать / забрать раньше этой даты. "\n'
    '                    "Не называй обычный график работы и не называй другой день возврата. "\n'
    '                    f"Если спрашивают про доставку — Авито-доставку можно оформлять, отправка {_ret}.\\n"\n'
)
dyn_new = (
    'f"Меня нет в городе, вернусь {_ret}. Не предлагай приехать / забрать раньше этой даты. "\n'
    '                    "Не называй обычный график работы и не называй другой день возврата раньше возвращения. "\n'
    '                    "Если клиент пишет «не могу» / «не получится» про этот день — НЕ повторяй дежурную фразу: "\n'
    '                    "спроси, когда сможет (например во вторник или среду после возвращения), "\n'
    '                    "и напомни про Авито-доставку.\\n"\n'
    '                    f"Если спрашивают про доставку — Авито-доставку можно оформлять, отправка {_ret}.\\n"\n'
)
if "спроси, когда сможет" not in cs:
    if dyn_old not in cs:
        raise SystemExit(f"FAIL: dyn block\n{cs[cs.find('Меня нет в городе'):cs.find('Меня нет в городе')+280]!r}")
    cs = cs.replace(dyn_old, dyn_new, 1)
    CS.write_text(cs, encoding="utf-8")
    print("OK dyn")
else:
    print("dyn ok")

print("DONE")
