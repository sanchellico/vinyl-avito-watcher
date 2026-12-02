#!/usr/bin/env python3
"""Treat «всё верно / совершенно верно / да ищу / правильно поняли» as confirm yes."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


# Shared agree matcher — insert before short-confirm block
must_replace(
    FAQ,
    '''# Короткие «да/нет» после уточняющих вопросов бота — НЕ скипать (SKIP_REGEX).
_CONFIRM_AWAIT_MARKERS = (
''',
    '''# Согласие на уточняющий вопрос (не только голое «да»).
_CONFIRM_AGREE_RE = re.compile(
    r"^(?:да+|ага|угу|конечно|верно|правильно|именно|ок|хорошо|давайте|"
    r"куплю|беру)[.!]?$"
    r"|\\bда\\b[,.]?\\s*(?:ищу|нужн|верно|правильно|именно|оригинал|корпус|"
    r"модул|дисплей|экран|акб|аккумулятор|камер|плата|бер)"
    r"|вс[её]\\s+верно|совершенно\\s+верно|именно\\s+так|так\\s+и\\s+есть|"
    r"правильно\\s+понял|правильно\\s+понима|"
    r"верно\\s+понял|верно\\s+понима|"
    r"вс[её]\\s+правильно|абсолютно\\s+верно|"
    r"то\\s+что\\s+нужно|то\\s+что\\s+искал|согласен|согласна",
    re.IGNORECASE,
)


def is_confirm_agree(message: str) -> bool:
    t = _t(message).strip()
    if not t or len(t) > 220:
        return False
    if _CONFIRM_AGREE_RE.search(t):
        return True
    if _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return True
    return False


# Короткие «да/нет» после уточняющих вопросов бота — НЕ скипать (SKIP_REGEX).
_CONFIRM_AWAIT_MARKERS = (
''',
    "confirm_agree_re",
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
    r"(?:\\s+\\w+){0,6}[.!]?$",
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
        r"^(?:да+|нет|неа|ага|угу|ок)[.!\\s]*$", t
    ):
        return False
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return any(m in c for m in _CONFIRM_AWAIT_MARKERS)
    return False
''',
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


def is_short_confirm_reply_expected(
    history: Optional[List[Dict[str, Any]]] = None,
    message: str = "",
) -> bool:
    """True if last bot prompt awaits yes/no/color and client sent a short answer."""
    t = _t(message).strip()
    if not t or len(t) > 160:
        return False
    if not (
        _SHORT_CONFIRM_REPLY_RE.search(t)
        or is_confirm_agree(t)
        or re.match(r"^(?:да+|нет|неа|ага|угу|ок)[.!\\s]*$", t)
    ):
        return False
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return any(m in c for m in _CONFIRM_AWAIT_MARKERS)
    return False
''',
    "short_confirm_exempt",
)


def patch_followup(label: str, old_yes_block: str, new_yes_block: str) -> None:
    must_replace(FAQ, old_yes_block, new_yes_block, label)


# Housing confirm followup
must_replace(
    FAQ,
    '''    if _HOUSING_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__ASK_COLOR__"
    if re.search(r"\\bда\\b|верно|правильно|оригинал|корпус", t) and not re.search(
        r"\\bнет\\b|не\\s+корпус|крышк", t
    ):
        return "__ASK_COLOR__"
    # «да и дисплей на него же» — всё равно идём к цвету корпуса, дисплей докинем позже
    if re.search(r"\\bда\\b", t) and _DISPLAY_STOCK_PART_RE.search(t):
        return "__ASK_COLOR__"
    return None
''',
    '''    if (
        _HOUSING_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
    ):
        return "__ASK_COLOR__"
    if re.search(r"\\bда\\b|верно|правильно|оригинал|корпус|ищу", t) and not re.search(
        r"\\bнет\\b|не\\s+корпус|крышк|не\\s+верно|неправильно", t
    ):
        return "__ASK_COLOR__"
    # «да и дисплей на него же» — всё равно идём к цвету корпуса, дисплей докинем позже
    if re.search(r"\\bда\\b", t) and _DISPLAY_STOCK_PART_RE.search(t):
        return "__ASK_COLOR__"
    return None
''',
    "housing_confirm_agree",
)

must_replace(
    FAQ,
    '''    if _DISPLAY_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|модул|именно", t) and not re.search(
        r"\\bнет\\b|не\\s+модул|только\\s+стекл", t
    ):
        return "__SEARCH__"
    return None
''',
    '''    if (
        _DISPLAY_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
    ):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|модул|именно|ищу", t) and not re.search(
        r"\\bнет\\b|не\\s+модул|только\\s+стекл|не\\s+верно|неправильно", t
    ):
        return "__SEARCH__"
    return None
''',
    "display_confirm_agree",
)

must_replace(
    FAQ,
    '''    if _BATTERY_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|оригинал|акб|аккумулятор|батаре", t) and not re.search(
        r"\\bнет\\b|не\\s+оригинал|восстановлен", t
    ):
        return "__SEARCH__"
    return None
''',
    '''    if (
        _BATTERY_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
    ):
        return "__SEARCH__"
    if re.search(
        r"\\bда\\b|верно|правильно|оригинал|акб|аккумулятор|батаре|ищу", t
    ) and not re.search(
        r"\\bнет\\b|не\\s+оригинал|восстановлен|не\\s+верно|неправильно", t
    ):
        return "__SEARCH__"
    return None
''',
    "battery_confirm_agree",
)

must_replace(
    FAQ,
    '''    if _MB_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|плата|материнск", t) and not re.search(
        r"\\bнет\\b|не\\s+плата|не\\s+материнск", t
    ):
        return "__SEARCH__"
    return None
''',
    '''    if (
        _MB_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
    ):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|плата|материнск|ищу", t) and not re.search(
        r"\\bнет\\b|не\\s+плата|не\\s+материнск|не\\s+верно|неправильно", t
    ):
        return "__SEARCH__"
    return None
''',
    "mb_confirm_agree",
)

must_replace(
    FAQ,
    '''    yes = bool(
        _CAMERA_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or (
            re.search(r"\\bда\\b|верно|правильно|оригинал|камер", t)
            and not re.search(r"\\bнет\\b|не\\s+оригинал|фронтал|селфи", t)
        )
    )
''',
    '''    yes = bool(
        _CAMERA_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
        or (
            re.search(r"\\bда\\b|верно|правильно|оригинал|камер|ищу", t)
            and not re.search(
                r"\\bнет\\b|не\\s+оригинал|фронтал|селфи|не\\s+верно|неправильно", t
            )
        )
    )
''',
    "camera_confirm_agree",
)

# Address SPB yes — also accept these
must_replace(
    FAQ,
    '''    if _ADDRESS_SPB_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__ADDRESS_PHOTO__"
    if re.search(r"\\bда\\b|питер|спб|петербург", t) and not re.search(
        r"\\bнет\\b|не\\s+в\\s+|другой\\s+город", t
    ):
        return "__ADDRESS_PHOTO__"
    return None
''',
    '''    if (
        _ADDRESS_SPB_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
    ):
        return "__ADDRESS_PHOTO__"
    if re.search(r"\\bда\\b|питер|спб|петербург|верно|правильно", t) and not re.search(
        r"\\bнет\\b|не\\s+в\\s+|другой\\s+город|не\\s+верно|неправильно", t
    ):
        return "__ADDRESS_PHOTO__"
    return None
''',
    "spb_confirm_agree",
)

print("DONE")
