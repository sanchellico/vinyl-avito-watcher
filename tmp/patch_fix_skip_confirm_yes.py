#!/usr/bin/env python3
"""Bare «да/нет» must not be silently skipped after bot confirm questions.

Root cause: SKIP_REGEX matched ^да$ / ^нет$ and dropped the message before
stock confirm follow-ups (housing/battery/display/camera/MB). is_short_confirm
exemption existed but still left gaps; safer to stop skipping yes/no entirely.
"""
from pathlib import Path

CONV = Path("/root/avito-bot/app/services/conversation_service.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1 occurrence, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# 1) Remove bare да/нет/ага/угу/неа/не from SKIP — keep «ок» only.
must_replace(
    CONV,
    '    r"^(да|нет|ага|угу|неа|не|ок)[\\s\\.!]*$",\n',
    (
        "    # Не скипать «да/нет/ага» — нужны как ответ на «Правильно ли я понял…?»\n"
        "    # (иначе бот молчит после уточнения корпуса/АКБ/дисплея/камеры/платы).\n"
        '    r"^(ок)[\\s\\.!]*$",\n'
    ),
    "skip_drop_yes_no",
)

# 2) Broader confirm-await marker + «да, верно» always treated as short confirm.
must_replace(
    FAQ,
    '''_CONFIRM_AWAIT_MARKERS = (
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
''',
    '''_CONFIRM_AWAIT_MARKERS = (
    "правильно ли я",  # любой уточняющий «Правильно ли я понял/понимаю/вас понял»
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
''',
    "await_markers",
)

must_replace(
    FAQ,
    '''_SHORT_CONFIRM_REPLY_RE = re.compile(
    r"^(?:да+|нет|неа|не|ага|угу|конечно|верно|правильно|именно|"
    r"ок|хорошо|давайте|куплю|беру|оригинал|корпус|модул|акб|"
    r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"
    r"не\\s+важно|без\\s+разницы|любой|приоритет|"
    r"красн\\w*|чёрн\\w*|черн\\w*|бел\\w*|син\\w*|зелён\\w*|зелен\\w*|"
    r"золот\\w*|розов\\w*|серебр\\w*|титан\\w*)"
    r"(?:\\s+\\w+){0,8}[.!]?$"
    r"|вс[её]\\s+верно|совершенно\\s+верно|именно\\s+так|так\\s+и\\s+есть|"
    r"правильно\\s+понял|правильно\\s+понима|верно\\s+понял|"
    r"да[,.]?\\s*ищу|согласен|согласна",
    re.IGNORECASE,
)
''',
    '''_SHORT_CONFIRM_REPLY_RE = re.compile(
    r"^(?:да+|нет|неа|не|ага|угу|конечно|верно|правильно|именно|"
    r"ок|хорошо|давайте|куплю|беру|оригинал|корпус|модул|акб|"
    r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"
    r"не\\s+важно|без\\s+разницы|любой|приоритет|"
    r"красн\\w*|чёрн\\w*|черн\\w*|бел\\w*|син\\w*|зелён\\w*|зелен\\w*|"
    r"золот\\w*|розов\\w*|серебр\\w*|титан\\w*)"
    r"(?:[\\s,]+\\w+){0,8}[.!]?$"
    r"|да[,.]?\\s*верно|да[,.]?\\s*правильно|"
    r"вс[её]\\s+верно|совершенно\\s+верно|именно\\s+так|так\\s+и\\s+есть|"
    r"правильно\\s+понял|правильно\\s+понима|верно\\s+понял|"
    r"да[,.]?\\s*ищу|согласен|согласна",
    re.IGNORECASE,
)
''',
    "short_confirm_re_da_verno",
)

import py_compile

py_compile.compile(str(CONV), doraise=True)
py_compile.compile(str(FAQ), doraise=True)
print("COMPILE_OK")
