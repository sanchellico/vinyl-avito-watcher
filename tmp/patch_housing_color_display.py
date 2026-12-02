#!/usr/bin/env python3
"""
Housing color → ranked catalog; don't steal «дисплей на него»;
also dump display catalog for same model when asked.
"""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
AVITO = Path("/root/avito-bot/app/services/avito_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found\n---\n{old[:200]}")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


# --- 1) FOLLOWUP_PART_RE: «а дисплей есть на него кстати?» ---
must_replace(
    FAQ,
    '''FOLLOWUP_PART_RE = re.compile(
    r"на него же|на неё же|на эту же|на такую же|туда же|"
    rf"(?:{_PART_NOUN}).{{0,20}}(?:на него|на неё|тот же|такой же|тоже|также)|"
    # только «и/а ещё нужен дисплей», не «плату и экран» в середине фразы
    rf"(?:^|\\s)(?:и|а)\\s+ещ[её]\\s+(?:нужен|нужна|нужно\\s+)?(?:{_PART_NOUN})|"
    rf"(?:^|\\s)(?:и|а)\\s+(?:нужен|нужна|нужно)\\s+(?:{_PART_NOUN})",
    re.IGNORECASE,
)
''',
    '''FOLLOWUP_PART_RE = re.compile(
    r"на него же|на неё же|на эту же|на такую же|туда же|на него\\b|на неё\\b|"
    rf"(?:{_PART_NOUN}).{{0,30}}(?:на него|на неё|тот же|такой же|тоже|также|кстати)|"
    rf"(?:на него|на неё|кстати).{{0,30}}(?:{_PART_NOUN})|"
    # только «и/а ещё нужен дисплей», не «плату и экран» в середине фразы
    rf"(?:^|\\s)(?:и|а)\\s+ещ[её]\\s+(?:нужен|нужна|нужно\\s+)?(?:{_PART_NOUN})|"
    rf"(?:^|\\s)(?:и|а)\\s+(?:нужен|нужна|нужно)\\s+(?:{_PART_NOUN})|"
    rf"(?:^|\\s)(?:и|а)\\s+(?:ещ[её]\\s+)?(?:{_PART_NOUN}).{{0,20}}(?:на него|на неё|тоже|же)",
    re.IGNORECASE,
)
''',
    "followup_re",
)

# --- 2) Housing stock: don't steal display/other-part asks ---
must_replace(
    FAQ,
    '''    on_housing_lot = is_housing_listing(title, description)
    mentions_housing = bool(_HOUSING_STOCK_PART_RE.search(t))
    if not on_housing_lot and not mentions_housing:
        return False
''',
    '''    # «А дисплей есть на него?» на лоте корпуса — это дисплей, не корпус
    if _DISPLAY_STOCK_PART_RE.search(t) and not _HOUSING_STOCK_PART_RE.search(t):
        return False
    if re.search(r"\\b(?:акб|аккумулятор|батаре|камер|шлейф|плат)\\w*", t) and not _HOUSING_STOCK_PART_RE.search(t):
        return False

    on_housing_lot = is_housing_listing(title, description)
    mentions_housing = bool(_HOUSING_STOCK_PART_RE.search(t))
    if not on_housing_lot and not mentions_housing:
        return False
''',
    "housing_no_steal_display",
)

# --- 3) Display stock: model from title on follow-up «на него» ---
must_replace(
    FAQ,
    '''def is_display_stock_request(message: str) -> bool:
    """Запрос экрана/дисплея на модель — не переклей и не «есть?» по текущему лоту вслепую."""
    msg = message or ""
    t = _t(msg)
    if not t or not _DISPLAY_STOCK_PART_RE.search(t):
        return False
    if _DISPLAY_NOT_MODULE_RE.search(t):
        return False
    if is_lot_perekley_question(msg) or is_perekley_service_question(msg):
        return False
    if is_motherboard_stock_request(msg):
        return False
    if _BATTERY_STOCK_PART_RE.search(t):
        return False
    if not _DISPLAY_STOCK_INTENT_RE.search(t):
        return False
    # Нужна модель в сообщении (14 Pro / iPhone 12 …)
    return bool(_extract_model_from_texts(msg))


def display_module_confirm_question(message: str) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
    if not model:
        return None
    pretty = _pretty_iphone_model(model)
    return DISPLAY_MODULE_CONFIRM_TMPL.format(model=pretty)


def display_catalog_query(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
''',
    '''def is_display_stock_request(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Запрос экрана/дисплея на модель — в т.ч. «дисплей на него» с моделью из лота."""
    msg = message or ""
    t = _t(msg)
    if not t or not _DISPLAY_STOCK_PART_RE.search(t):
        return False
    if _DISPLAY_NOT_MODULE_RE.search(t):
        return False
    if is_lot_perekley_question(msg) or is_perekley_service_question(msg):
        return False
    if is_motherboard_stock_request(msg):
        return False
    if _BATTERY_STOCK_PART_RE.search(t):
        return False
    if not _DISPLAY_STOCK_INTENT_RE.search(t) and not FOLLOWUP_PART_RE.search(t):
        return False
    if _extract_model_from_texts(msg):
        return True
    # «на него / кстати» — модель из названия лота
    if title and (
        FOLLOWUP_PART_RE.search(t)
        or re.search(r"на него|на неё|кстати|тоже|также", t)
    ):
        return bool(_extract_model_from_texts(title))
    return False


def display_module_confirm_question(
    message: str = "",
    title: str = "",
) -> Optional[str]:
    model = _extract_model_from_texts(message or "") or _extract_model_from_texts(
        title or ""
    )
    if not model:
        return None
    pretty = _pretty_iphone_model(model)
    return DISPLAY_MODULE_CONFIRM_TMPL.format(model=pretty)


def display_catalog_query(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
''',
    "display_stock_title",
)

# Finish display_catalog_query to also use title
must_replace(
    FAQ,
    '''    if not model and history:
        # из уточняющего вопроса бота
        for m in reversed(history):
            if m.get("role") != "assistant":
                continue
            c = m.get("content") or ""
            if DISPLAY_MODULE_CONFIRM_MARKER in _t(c):
                model = _extract_model_from_texts(c)
                if model:
                    break
        if not model:
            for m in reversed(history):
                if m.get("role") != "user":
                    continue
                model = _extract_model_from_texts(m.get("content") or "")
                if model:
                    break
    if not model:
        return None
    return f"дисплей {model}"
''',
    '''    if not model and history:
        # из уточняющего вопроса бота
        for m in reversed(history):
            if m.get("role") != "assistant":
                continue
            c = m.get("content") or ""
            if DISPLAY_MODULE_CONFIRM_MARKER in _t(c):
                model = _extract_model_from_texts(c)
                if model:
                    break
        if not model:
            for m in reversed(history):
                if m.get("role") != "user":
                    continue
                model = _extract_model_from_texts(m.get("content") or "")
                if model:
                    break
    if not model:
        model = _extract_model_from_texts(title or "")
    if not model:
        return None
    return f"дисплей {model}"
''',
    "display_catalog_title",
)

# --- 4) Color extract + rank housing catalog ---
must_replace(
    FAQ,
    '''HOUSING_CATALOG_INTRO = (
    "Вот такие должны быть — именно тот, что в объявлении, гляну, "
    "если остановите выбор на нём:"
)
''',
    '''HOUSING_CATALOG_INTRO = (
    "Вот такие должны быть — именно тот, что в объявлении, гляну, "
    "если остановите выбор на нём:"
)

HOUSING_COLOR_MATCH_NOTE = "← похоже, ваш цвет"

HOUSING_COLOR_NONE_NOTE = (
    "По описаниям точный цвет в лотах не везде указан — "
    "ниже все варианты, подходящие по модели."
)

# Канонический цвет → паттерны в title/description
_HOUSING_COLOR_MAP = {
    "красный": [
        r"красн", r"\\bred\\b", r"(?:product|product)?red", r"красный",
    ],
    "чёрный": [
        r"чёрн", r"черн", r"\\bblack\\b", r"midnight", r"space\\s*black",
        r"графит", r"graphite",
    ],
    "белый": [
        r"бел(?!ый\\s+шум)", r"\\bwhite\\b", r"starlight", r"серебрист",
        r"silver", r"серебр",
    ],
    "синий": [
        r"син(?:ий|его|яя|юю|ие)", r"\\bblue\\b", r"голуб", r"sierra",
    ],
    "зелёный": [
        r"зелён", r"зелен", r"\\bgreen\\b", r"alpine",
    ],
    "золотой": [
        r"золот", r"\\bgold\\b",
    ],
    "розовый": [
        r"розов", r"\\bpink\\b",
    ],
    "фиолетовый": [
        r"фиолет", r"\\bpurple\\b", r"deep\\s*purple",
    ],
    "титан": [
        r"титан", r"titanium", r"natural\\s*titanium",
    ],
    "серый": [
        r"серый|серого|серая|серое", r"space\\s*gray", r"space\\s*grey",
    ],
}

_HOUSING_COLOR_REPLY_RE = re.compile(
    r"красн|чёрн|черн|бел|серебр|золот|син(?:ий|его|яя)|зелён|зелен|"
    r"розов|фиолет|титан|серый|серого|серая|"
    r"\\bred\\b|\\bblack\\b|\\bwhite\\b|\\bblue\\b|\\bgreen\\b|\\bgold\\b|"
    r"\\bpink\\b|\\bpurple\\b|titanium|midnight|starlight|graphite|"
    r"приоритет|желательн|предпочит",
    re.IGNORECASE,
)
''',
    "housing_color_map",
)

must_replace(
    FAQ,
    '''_HOUSING_COLOR_ANSWER_RE = re.compile(
    r"^(?:да+|нет|неа|ага|угу|ок|хорошо|не\\s+важен|не\\s+важно|"
    r"без\\s+разницы|любой|любо[йе]|не\\s+имеет|имеет|"
    r"важен|важно|желательно)[.!]?$"
    r"|не\\s+важн|без\\s+разниц|любой\\s+цвет|цвет\\s+не|"
    r"да[,.]?\\s*(?:цвет|важен|важно|имеет)|"
    r"нет[,.]?\\s*(?:не\\s+)?важн|"
    r"чёрн|черн|бел|серебр|золот|серый|titanium|титан|"
    r"midnight|starlight|graphite|space",
    re.IGNORECASE,
)
''',
    '''_HOUSING_COLOR_ANSWER_RE = re.compile(
    r"^(?:да+|нет|неа|ага|угу|ок|хорошо|не\\s+важен|не\\s+важно|"
    r"без\\s+разницы|любой|любо[йе]|не\\s+имеет|имеет|"
    r"важен|важно|желательно|приоритет)[.!]?$"
    r"|не\\s+важн|без\\s+разниц|любой\\s+цвет|цвет\\s+не|"
    r"да[,.]?\\s*(?:цвет|важен|важно|имеет)|"
    r"нет[,.]?\\s*(?:не\\s+)?важн|"
    r"красн|чёрн|черн|бел|серебр|золот|серый|син(?:ий|его|яя)|"
    r"зелён|зелен|розов|фиолет|titanium|титан|"
    r"midnight|starlight|graphite|space|приоритет|предпочит|желательн",
    re.IGNORECASE,
)
''',
    "housing_color_answer_re",
)

must_replace(
    FAQ,
    '''def format_housing_catalog_block(results: List[Dict[str, Any]]) -> str:
    lines = [HOUSING_CATALOG_INTRO]
    for sr in results:
        bind_info = ""
        if sr.get("bind_status"):
            bind_info = f" ({sr['bind_status']})"
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}{bind_info}\\n"
            f"{sr.get('url') or ''}"
        )
    return "\\n".join(lines).strip()
''',
    '''def extract_requested_housing_color(message: str = "") -> Optional[str]:
    """«красный приоритет» → «красный»; «не важно» → None."""
    t = _t(message)
    if not t:
        return None
    if re.search(r"не\\s+важн|без\\s+разниц|любой|не\\s+имеет", t):
        return None
    for name, pats in _HOUSING_COLOR_MAP.items():
        for pat in pats:
            if re.search(pat, t, re.IGNORECASE):
                return name
    return None


def _listing_matches_color(title: str, description: str, color: str) -> bool:
    if not color or color not in _HOUSING_COLOR_MAP:
        return False
    blob = _t(f"{title or ''} {description or ''}")
    if not blob:
        return False
    for pat in _HOUSING_COLOR_MAP[color]:
        if re.search(pat, blob, re.IGNORECASE):
            return True
    return False


def rank_housing_results_by_color(
    results: List[Dict[str, Any]],
    color: Optional[str],
) -> List[Dict[str, Any]]:
    if not color or not results:
        return list(results or [])
    matched, rest = [], []
    for sr in results:
        if _listing_matches_color(
            sr.get("title") or "", sr.get("description") or "", color
        ):
            matched.append({**sr, "color_match": True})
        else:
            rest.append({**sr, "color_match": False})
    return matched + rest


def format_housing_catalog_block(
    results: List[Dict[str, Any]],
    *,
    color: Optional[str] = None,
) -> str:
    ranked = rank_housing_results_by_color(results, color)
    lines = [HOUSING_CATALOG_INTRO]
    any_match = False
    for sr in ranked:
        bind_info = ""
        if sr.get("bind_status"):
            bind_info = f" ({sr['bind_status']})"
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        accent = ""
        if sr.get("color_match"):
            any_match = True
            accent = f" {HOUSING_COLOR_MATCH_NOTE}"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}{bind_info}{accent}\\n"
            f"{sr.get('url') or ''}"
        )
    if color and not any_match:
        lines.insert(1, HOUSING_COLOR_NONE_NOTE)
    elif color and any_match:
        lines.insert(1, f"Сначала варианты, где в описании/названии есть «{color}»:")
    return "\\n".join(lines).strip()


def history_mentions_display_also(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент просил ещё и дисплей в этом же диалоге."""
    if _DISPLAY_STOCK_PART_RE.search(_t(message or "")):
        return True
    for m in history or []:
        if m.get("role") != "user":
            continue
        if _DISPLAY_STOCK_PART_RE.search(_t(m.get("content") or "")):
            return True
    return False
''',
    "housing_format_color",
)

must_replace(
    FAQ,
    '''def answer_housing_color_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После «Имеет ли значение цвет?» → «__SEARCH__» в каталог."""
    if not _last_bot_asked_housing_color(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _HOUSING_COLOR_ANSWER_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|\\bнет\\b|цвет|важн|разниц|любой", t):
        return "__SEARCH__"
    return None
''',
    '''def answer_housing_color_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После «Имеет ли значение цвет?» → «__SEARCH__» в каталог."""
    if not _last_bot_asked_housing_color(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _HOUSING_COLOR_ANSWER_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if _HOUSING_COLOR_REPLY_RE.search(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|\\bнет\\b|цвет|важн|разниц|любой|приоритет", t):
        return "__SEARCH__"
    return None
''',
    "housing_color_followup",
)

# Detect display-also on housing confirm yes
must_replace(
    FAQ,
    '''    if _HOUSING_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__ASK_COLOR__"
    if re.search(r"\\bда\\b|верно|правильно|оригинал|корпус", t) and not re.search(
        r"\\bнет\\b|не\\s+корпус|крышк", t
    ):
        return "__ASK_COLOR__"
    return None
''',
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
    "housing_confirm_display_also",
)

# --- avito search_items: include description ---
must_replace(
    AVITO,
    '''                    results.append({
                        "avito_item_id": item.avito_item_id,
                        "title": item.title,
                        "price": item.price_rub,
                        "url": item.url or f"https://www.avito.ru/{item.avito_item_id}",
                        "bind_status": bind_status,
                    })
''',
    '''                    results.append({
                        "avito_item_id": item.avito_item_id,
                        "title": item.title,
                        "price": item.price_rub,
                        "url": item.url or f"https://www.avito.ru/{item.avito_item_id}",
                        "bind_status": bind_status,
                        "description": item.description or "",
                    })
''',
    "search_items_description",
)

# --- conversation_service: housing flow color + display dump; display title ---
must_replace(
    CONV,
    '''    format_housing_catalog_block,
    answer_housing_confirm_followup,
    answer_housing_color_followup,
    HOUSING_NEED_MODEL,
    HOUSING_NOT_FOUND,
    HOUSING_COLOR_ASK,
    HOUSING_COLOR_ASK_MARKER,
''',
    '''    format_housing_catalog_block,
    answer_housing_confirm_followup,
    answer_housing_color_followup,
    extract_requested_housing_color,
    history_mentions_display_also,
    HOUSING_NEED_MODEL,
    HOUSING_NOT_FOUND,
    HOUSING_COLOR_ASK,
    HOUSING_COLOR_ASK_MARKER,
''',
    "conv_imports_color",
)

must_replace(
    CONV,
        '''        color_follow = answer_housing_color_followup(current_message, history)
        if color_follow == "__SEARCH__":
            query = housing_catalog_query(
                current_message, history, title=title
            )
            if not query:
                return {"text": f"{greeting_prefix}{HOUSING_NEED_MODEL}"}
            search_results = await self.avito.search_items(
                query, limit=CATALOG_SEARCH_LIMIT
            )
            if item_id:
                search_results = [
                    r
                    for r in (search_results or [])
                    if str(r.get("avito_item_id")) != str(item_id)
                ]
            if not search_results:
                return {"text": f"{greeting_prefix}{HOUSING_NOT_FOUND}"}
            block = format_housing_catalog_block(search_results)
            return {"text": f"{greeting_prefix}{block}"}
''',
    '''        color_follow = answer_housing_color_followup(current_message, history)
        if color_follow == "__SEARCH__":
            query = housing_catalog_query(
                current_message, history, title=title
            )
            if not query:
                return {"text": f"{greeting_prefix}{HOUSING_NEED_MODEL}"}
            search_results = await self.avito.search_items(
                query, limit=CATALOG_SEARCH_LIMIT
            )
            if item_id:
                search_results = [
                    r
                    for r in (search_results or [])
                    if str(r.get("avito_item_id")) != str(item_id)
                ]
            color = extract_requested_housing_color(current_message)
            if not search_results:
                text = f"{greeting_prefix}{HOUSING_NOT_FOUND}"
            else:
                block = format_housing_catalog_block(
                    search_results, color=color
                )
                text = f"{greeting_prefix}{block}"
            # Если в диалоге просили ещё дисплей — сразу подборка дисплеев
            if history_mentions_display_also(current_message, history):
                d_query = display_catalog_query(
                    current_message, history, title=title
                )
                if d_query:
                    d_results = await self.avito.search_items(
                        d_query, limit=CATALOG_SEARCH_LIMIT
                    )
                    if item_id:
                        d_results = [
                            r
                            for r in (d_results or [])
                            if str(r.get("avito_item_id")) != str(item_id)
                        ]
                    if d_results:
                        d_block = format_display_catalog_block(d_results)
                        text = (
                            f"{text}\\n\\n"
                            f"И по дисплею на эту же модель:\\n{d_block}"
                        )
                    else:
                        text = (
                            f"{text}\\n\\n"
                            "По дисплею на эту модель сейчас в каталоге "
                            "не вижу — могу поискать отдельно."
                        )
            return {"text": text}
''',
    "conv_housing_color_search",
)

# Display flow: pass title into is_display / confirm / catalog
must_replace(
    CONV,
    '''        if not is_display_stock_request(current_message):
            return None

        q = display_module_confirm_question(current_message)
        if not q:
            return {"text": f"{greeting_prefix}{DISPLAY_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}
''',
    '''        if not is_display_stock_request(
            current_message, title=title, history=history
        ):
            return None

        q = display_module_confirm_question(current_message, title=title)
        if not q:
            return {"text": f"{greeting_prefix}{DISPLAY_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}
''',
    "conv_display_title_check",
)

# _try_display_stock_flow signature may not have title — check
conv = CONV.read_text(encoding="utf-8")
if "async def _try_display_stock_flow(" in conv:
    # ensure title param exists
    if (
        "async def _try_display_stock_flow(\n"
        "        self,\n"
        "        *,\n"
        "        current_message: str,\n"
        "        history,\n"
        "        greeting_prefix: str,\n"
        "        avito_chat_id: str,\n"
        "        item_id=None,\n"
        "    ):"
    ) in conv:
        must_replace(
            CONV,
            '''    async def _try_display_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
    ):
        """Экран/дисплей → уточнение «дисплейный модуль?» → ссылки из каталога."""
        follow = answer_display_module_confirm_followup(current_message, history)
        if follow and follow != "__SEARCH__":
            return {"text": f"{greeting_prefix}{follow}"}
        if follow == "__SEARCH__":
            query = display_catalog_query(current_message, history)
''',
            '''    async def _try_display_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
        title: str = "",
        description: str = "",
    ):
        """Экран/дисплей → уточнение «дисплейный модуль?» → ссылки из каталога."""
        follow = answer_display_module_confirm_followup(current_message, history)
        if follow and follow != "__SEARCH__":
            return {"text": f"{greeting_prefix}{follow}"}
        if follow == "__SEARCH__":
            query = display_catalog_query(
                current_message, history, title=title
            )
''',
            "display_flow_sig",
        )

# Wire display call with title
must_replace(
    CONV,
    '''        disp_flow = await self._try_display_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
        )
''',
    '''        disp_flow = await self._try_display_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
            title=title,
            description=description,
        )
''',
    "wire_display_title",
)

# Housing flow BEFORE display currently — for «дисплей на него» housing returns None now.
# Also run display BEFORE housing when message is clearly about display
must_replace(
    CONV,
    '''        # --- Корпус: уточнение «оригинал?» → цвет? → каталог ---
        hous_flow = await self._try_housing_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
            title=title,
            description=description,
        )
        if hous_flow:
            return hous_flow

        # --- Камера на лоте: уточнение «оригинал на модель?» → да в наличии ---
''',
    '''        # --- Дисплей раньше корпуса, если в сообщении экран/дисплей (не корпус) ---
        _msg_l = (current_message or "").lower()
        _disp_first = (
            ("дисплей" in _msg_l or "экран" in _msg_l)
            and "корпус" not in _msg_l
        )
        if _disp_first:
            disp_flow_early = await self._try_display_stock_flow(
                current_message=current_message,
                history=history,
                greeting_prefix=greeting_prefix,
                avito_chat_id=avito_chat_id,
                item_id=item_id,
                title=title,
                description=description,
            )
            if disp_flow_early:
                return disp_flow_early

        # --- Корпус: уточнение «оригинал?» → цвет? → каталог ---
        hous_flow = await self._try_housing_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
            title=title,
            description=description,
        )
        if hous_flow:
            return hous_flow

        # --- Камера на лоте: уточнение «оригинал на модель?» → да в наличии ---
''',
    "disp_before_housing",
)

# skip glance: is_display_stock_request now takes title
must_replace(
    CONV,
    '''                or is_display_stock_request(current_message)
''',
    '''                or is_display_stock_request(
                    current_message, title=title, history=history
                )
''',
    "skip_glance_display_title",
)

# prompt
prompt = PROMPT.read_text(encoding="utf-8")
if "красный приоритет" not in prompt:
    insert = (
        "--- КОРПУС + ЦВЕТ + ДИСПЛЕЙ НА НЕГО ---\n"
        "Если на лоте корпуса клиент пишет «а дисплей есть на него?» — это запрос ДИСПЛЕЯ "
        "на ту же модель (из названия лота), НЕ уточнение про корпус.\n"
        "После уточнения цвета корпуса («красный приоритет») — скинь подборку корпусов; "
        "если в названии/описании лота есть этот цвет — поставь такие лоты выше и пометь "
        "«← похоже, ваш цвет». Если в диалоге просили ещё дисплей — сразу добавь подборку "
        "дисплеев на ту же модель.\n\n"
    )
    if "--- КОРПУС: УТОЧНЕНИЕ ---" in prompt:
        prompt = prompt.replace(
            "--- КОРПУС: УТОЧНЕНИЕ ---",
            insert + "--- КОРПУС: УТОЧНЕНИЕ ---",
            1,
        )
        PROMPT.write_text(prompt, encoding="utf-8")
        print("OK prompt")
    else:
        print("WARN no prompt anchor")
else:
    print("prompt already")

print("DONE")
