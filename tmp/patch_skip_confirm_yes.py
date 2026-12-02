#!/usr/bin/env python3
"""Don't SKIP bare «да/нет» when bot just asked a confirm/color/purpose question."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


# Add helper near housing color followup / end of confirm helpers — after ADDRESS or near SKIP consumers.
# Put it after answer_housing_color_followup block in faq_rules.

BLOCK = r'''

# Короткие «да/нет» после уточняющих вопросов бота — НЕ скипать (SKIP_REGEX).
_CONFIRM_AWAIT_MARKERS = (
    "оригинальный корпус на",
    "имеет ли значение цвет",
    "дисплейный модуль для",
    "оригинальный аккумулятор для",
    "оригинальная камера на",
    "нужна материнская плата на",
    "рабочая или для swap",
    "находитесь в санкт-петербурге",
    "у вас не работает face id",
)

_SHORT_CONFIRM_REPLY_RE = re.compile(
    r"^(?:да+|нет|неа|не|ага|угу|конечно|верно|правильно|именно|"
    r"ок|хорошо|давайте|куплю|беру|оригинал|корпус|модул|акб|"
    r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"
    r"не\s+важно|без\s+разницы|любой|приоритет|"
    r"красн\w*|чёрн\w*|черн\w*|бел\w*|син\w*|зелён\w*|зелен\w*|"
    r"золот\w*|розов\w*|серебр\w*|титан\w*)"
    r"(?:\s+\w+){0,6}[.!]?$",
    re.IGNORECASE,
)


def is_short_confirm_reply_expected(
    history: Optional[List[Dict[str, Any]]] = None,
    message: str = "",
) -> bool:
    """True if last bot prompt awaits yes/no/color and client sent a short answer."""
    t = _t(message).strip()
    if not t or len(t) > 120:
        return False
    if not _SHORT_CONFIRM_REPLY_RE.match(t) and not re.match(
        r"^(?:да+|нет|неа|ага|угу|ок)[.!\s]*$", t
    ):
        return False
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return any(m in c for m in _CONFIRM_AWAIT_MARKERS)
    return False

'''

faq = FAQ.read_text(encoding="utf-8")
if "is_short_confirm_reply_expected" in faq:
    print("faq helper already present")
else:
    anchor = "\n# --- МАТЕРИНСКАЯ ПЛАТА: ПОИСК В КАТАЛОГЕ + РАБОЧАЯ / SWAP"
    # housing block is before MB; insert after housing color followup — before MB
    if anchor not in faq:
        # try alternate - after answer_housing_color_followup function ends
        raise SystemExit("MB anchor missing")
    FAQ.write_text(faq.replace(anchor, BLOCK + anchor, 1), encoding="utf-8")
    print("OK faq helper")

must_replace(
    CONV,
    '''    answer_housing_color_followup,
    extract_requested_housing_color,
    history_mentions_display_also,
''',
    '''    answer_housing_color_followup,
    extract_requested_housing_color,
    history_mentions_display_also,
    is_short_confirm_reply_expected,
''',
    "conv_import",
)

must_replace(
    CONV,
    '''        elif not _should_reply(content):
            if on_site_awaiting_client_reply(
                intake_history, content, last_bot_for_intake
            ):
                logger.info("on_site_intake_reply", content=content[:50])
            elif _is_bare_greeting(content):
                logger.info("bare_greeting_reply", content=content[:50])
            else:
                logger.info("skip_reply", content=content[:50], reason="not_a_question")
                return {"text": None, "skipped": True}
''',
    '''        elif not _should_reply(content):
            if on_site_awaiting_client_reply(
                intake_history, content, last_bot_for_intake
            ):
                logger.info("on_site_intake_reply", content=content[:50])
            elif _is_bare_greeting(content):
                logger.info("bare_greeting_reply", content=content[:50])
            elif is_short_confirm_reply_expected(intake_history, content):
                # «да» после «оригинальный корпус на …?» / цвет / плата / дисплей
                logger.info("confirm_followup_reply", content=content[:50])
            else:
                logger.info("skip_reply", content=content[:50], reason="not_a_question")
                return {"text": None, "skipped": True}
''',
    "conv_skip_exempt",
)

print("DONE")
