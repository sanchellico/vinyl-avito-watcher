#!/usr/bin/env python3
"""Housing «в наличии?» → confirm original корпус → color? → catalog links."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


HOUSING_BLOCK = r'''

# --- КОРПУС: УТОЧНЕНИЕ «ОРИГИНАЛ НА МОДЕЛЬ?» → ЦВЕТ? → КАТАЛОГ --------------
# «есть в наличии данный корпус?» на лоте корпуса → модель → цвет → ссылки.

_HOUSING_STOCK_PART_RE = re.compile(r"корпус|рамк", re.IGNORECASE)

_HOUSING_STOCK_INTENT_RE = re.compile(
    r"\bесть\b|в\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\s+тебя|у\s+вас|имеется|остал|прода[её]|"
    r"данн\w*\s+корпус|этот\s+корпус|такой\s+корпус|"
    r"для\s+(?:айфон|iphone|\d)|"
    r"на\s+(?:айфон|iphone|\d)",
    re.IGNORECASE,
)

HOUSING_CONFIRM_MARKER = "оригинальный корпус на"

HOUSING_CONFIRM_TMPL = (
    "Правильно ли я понял, что вас интересует оригинальный корпус на {model}?"
)

HOUSING_COLOR_ASK = "Имеет ли значение цвет?"

HOUSING_COLOR_ASK_MARKER = "имеет ли значение цвет"

HOUSING_CATALOG_INTRO = (
    "Вот такие должны быть — именно тот, что в объявлении, гляну, "
    "если остановите выбор на нём:"
)

HOUSING_NEED_MODEL = (
    "Подскажите модель iPhone — уточню по корпусу."
)

HOUSING_NOT_FOUND = (
    "Сейчас в каталоге корпусов на эту модель не вижу. "
    "Напишите, если поискать под заказ или другой вариант."
)

HOUSING_CONFIRM_NO_REPLY = (
    "Хорошо, уточните, пожалуйста, что именно нужно — "
    "корпус, задняя крышка или что-то другое."
)

_HOUSING_CONFIRM_YES_RE = re.compile(
    r"^(?:да+|ага|угу|конечно|верно|правильно|именно|то\s+что\s+нужно|"
    r"оригинал|корпус|давайте|ок|хорошо|куплю|беру)[.!]?$"
    r"|да[,.]?\s*(?:оригинал|корпус|верно|правильно|именно)|"
    r"интересует\s+оригинал|нужен\s+оригинал|нужен\s+корпус",
    re.IGNORECASE,
)

_HOUSING_CONFIRM_NO_RE = re.compile(
    r"^(?:нет|неа|не)[.!]?$|"
    r"не\s+корпус|крышк|не\s+то|"
    r"не\s+правильно|неверно",
    re.IGNORECASE,
)

# После вопроса про цвет — почти любой ответ ведёт в каталог
_HOUSING_COLOR_ANSWER_RE = re.compile(
    r"^(?:да+|нет|неа|ага|угу|ок|хорошо|не\s+важен|не\s+важно|"
    r"без\s+разницы|любой|любо[йе]|не\s+имеет|имеет|"
    r"важен|важно|желательно)[.!]?$"
    r"|не\s+важн|без\s+разниц|любой\s+цвет|цвет\s+не|"
    r"да[,.]?\s*(?:цвет|важен|важно|имеет)|"
    r"нет[,.]?\s*(?:не\s+)?важн|"
    r"чёрн|черн|бел|серебр|золот|серый|titanium|титан|"
    r"midnight|starlight|graphite|space",
    re.IGNORECASE,
)


def is_housing_stock_request(
    message: str,
    title: str = "",
    description: str = "",
) -> bool:
    """Запрос корпуса в наличии — по лоту корпуса или явное «корпус» + модель."""
    msg = message or ""
    t = _t(msg)
    if not t:
        return False
    if is_motherboard_stock_request(msg):
        return False
    if is_battery_stock_request(msg) or is_display_stock_request(msg):
        return False
    if is_camera_listing_stock_ask(msg, title, description):
        return False
    # не путать с переносом платы в корпус / сметой установки
    if BODY_TRANSFER_Q_RE.search(t) or INSTALL_Q_RE.search(t):
        return False

    on_housing_lot = is_housing_listing(title, description)
    mentions_housing = bool(_HOUSING_STOCK_PART_RE.search(t))
    if not on_housing_lot and not mentions_housing:
        return False
    if not _HOUSING_STOCK_INTENT_RE.search(t) and not (
        on_housing_lot and AVAILABILITY_Q_RE.search(t)
    ):
        return False
    model = _extract_model_from_texts(msg) or _extract_model_from_texts(title or "")
    return bool(model)


def housing_confirm_question(
    message: str = "",
    title: str = "",
) -> Optional[str]:
    model = _extract_model_from_texts(message or "") or _extract_model_from_texts(
        title or ""
    )
    if not model:
        return None
    pretty = _pretty_iphone_model(model)
    return HOUSING_CONFIRM_TMPL.format(model=pretty)


def housing_catalog_query(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
    if not model and history:
        for m in reversed(history):
            if m.get("role") != "assistant":
                continue
            c = m.get("content") or ""
            if HOUSING_CONFIRM_MARKER in _t(c) or HOUSING_COLOR_ASK_MARKER in _t(c):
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
    return f"корпус {model}"


def format_housing_catalog_block(results: List[Dict[str, Any]]) -> str:
    lines = [HOUSING_CATALOG_INTRO]
    for sr in results:
        bind_info = ""
        if sr.get("bind_status"):
            bind_info = f" ({sr['bind_status']})"
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}{bind_info}\n"
            f"{sr.get('url') or ''}"
        )
    return "\n".join(lines).strip()


def _last_bot_asked_housing_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        # цвет-вопрос тоже содержит маркер модели в истории раньше;
        # здесь только шаг «оригинальный корпус»
        return HOUSING_CONFIRM_MARKER in c and HOUSING_COLOR_ASK_MARKER not in c
    return False


def _last_bot_asked_housing_color(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return HOUSING_COLOR_ASK_MARKER in _t(msg.get("content") or "")
    return False


def answer_housing_confirm_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После «оригинальный корпус на …?». «__ASK_COLOR__» / отказ / None."""
    if not _last_bot_asked_housing_confirm(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _HOUSING_CONFIRM_NO_RE.search(t):
        return HOUSING_CONFIRM_NO_REPLY
    if _HOUSING_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__ASK_COLOR__"
    if re.search(r"\bда\b|верно|правильно|оригинал|корпус", t) and not re.search(
        r"\bнет\b|не\s+корпус|крышк", t
    ):
        return "__ASK_COLOR__"
    return None


def answer_housing_color_followup(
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
    if re.search(r"\bда\b|\bнет\b|цвет|важн|разниц|любой", t):
        return "__SEARCH__"
    return None

'''

faq = FAQ.read_text(encoding="utf-8")
if "is_housing_stock_request" in faq:
    print("housing block already present — skip append")
else:
    # After battery block, before MB catalog section
    mb_marker = "\n# --- МАТЕРИНСКАЯ ПЛАТА: ПОИСК В КАТАЛОГЕ + РАБОЧАЯ / SWAP"
    if mb_marker not in faq:
        raise SystemExit("MB catalog marker missing")
    # Soften circular deps: battery/display already defined; camera too.
    # is_battery_stock_request / is_display_stock_request exist before MB marker.
    FAQ.write_text(
        faq.replace(mb_marker, HOUSING_BLOCK + mb_marker, 1), encoding="utf-8"
    )
    print("OK appended housing block")

# --- conversation_service imports ---
must_replace(
    CONV,
    '''    is_battery_stock_request,
    battery_confirm_question,
    battery_catalog_query,
    format_battery_catalog_block,
    answer_battery_confirm_followup,
    BATTERY_NEED_MODEL,
    BATTERY_NOT_FOUND,
''',
    '''    is_battery_stock_request,
    battery_confirm_question,
    battery_catalog_query,
    format_battery_catalog_block,
    answer_battery_confirm_followup,
    BATTERY_NEED_MODEL,
    BATTERY_NOT_FOUND,
    is_housing_stock_request,
    housing_confirm_question,
    housing_catalog_query,
    format_housing_catalog_block,
    answer_housing_confirm_followup,
    answer_housing_color_followup,
    HOUSING_NEED_MODEL,
    HOUSING_NOT_FOUND,
    HOUSING_COLOR_ASK,
''',
    "conv_imports",
)

must_replace(
    CONV,
    '''        # --- Камера на лоте: уточнение «оригинал на модель?» → да в наличии ---
        cam_confirm = self._try_camera_listing_confirm_flow(
''',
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
        cam_confirm = self._try_camera_listing_confirm_flow(
''',
    "conv_wire_housing",
)

must_replace(
    CONV,
    '''            if not (
                is_motherboard_stock_request(current_message)
                or is_display_stock_request(current_message)
                or is_battery_stock_request(current_message)
                or is_camera_listing_stock_ask(
                    current_message, title, description
                )
            ):
''',
    '''            if not (
                is_motherboard_stock_request(current_message)
                or is_display_stock_request(current_message)
                or is_battery_stock_request(current_message)
                or is_camera_listing_stock_ask(
                    current_message, title, description
                )
                or is_housing_stock_request(
                    current_message, title, description
                )
            ):
''',
    "conv_skip_glance_housing",
)

# Skip generic color-summon when we're in housing color step
must_replace(
    CONV,
    '''        # --- Color question: notify admin, bot doesn't know colors ---
        color_patterns = [
''',
    '''        # --- Color question: notify admin, bot doesn't know colors ---
        # (не перехватывать ответ на «Имеет ли значение цвет?» по корпусу)
        if _last_bot_asked_housing_color_safe(history):
            pass  # handled earlier by _try_housing_stock_flow
        else:
         _color_block_start = True
        color_patterns = [
''',
    "conv_color_guard_attempt",
)

method = '''
    async def _try_housing_stock_flow(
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
        """Корпус → оригинал на модель? → цвет? → ссылки из каталога."""
        color_follow = answer_housing_color_followup(current_message, history)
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

        confirm_follow = answer_housing_confirm_followup(
            current_message, history
        )
        if confirm_follow and confirm_follow != "__ASK_COLOR__":
            return {"text": f"{greeting_prefix}{confirm_follow}"}
        if confirm_follow == "__ASK_COLOR__":
            return {"text": f"{greeting_prefix}{HOUSING_COLOR_ASK}"}

        if not is_housing_stock_request(
            current_message, title, description
        ):
            return None

        q = housing_confirm_question(current_message, title)
        if not q:
            return {"text": f"{greeting_prefix}{HOUSING_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}

'''

conv = CONV.read_text(encoding="utf-8")
if "async def _try_housing_stock_flow(" in conv:
    print("housing method already present")
else:
    anchor = "    def _try_camera_listing_confirm_flow("
    if anchor not in conv:
        raise SystemExit("camera method anchor missing")
    CONV.write_text(conv.replace(anchor, method + "\n" + anchor, 1), encoding="utf-8")
    print("OK housing method inserted")

# Fix color guard — the earlier replace may be messy; do a clean version
conv = CONV.read_text(encoding="utf-8")
messy = '''        # --- Color question: notify admin, bot doesn't know colors ---
        # (не перехватывать ответ на «Имеет ли значение цвет?» по корпусу)
        if _last_bot_asked_housing_color_safe(history):
            pass  # handled earlier by _try_housing_stock_flow
        else:
         _color_block_start = True
        color_patterns = [
'''
clean = '''        # --- Color question: notify admin, bot doesn't know colors ---
        # Ответ на housing «Имеет ли значение цвет?» уже обработан выше.
        if answer_housing_color_followup(current_message, history):
            # safety net if housing flow missed
            pass
        color_patterns = [
'''
if messy in conv:
    CONV.write_text(conv.replace(messy, clean, 1), encoding="utf-8")
    print("OK fixed color guard")
elif "answer_housing_color_followup(current_message, history)" in conv:
    print("color guard already clean-ish")
else:
    # try to wrap the color return so housing color answers don't summon
    old_color = '''        is_color_question = any(re.search(p, msg_lower) for p in color_patterns)
        if is_color_question:
'''
    new_color = '''        is_color_question = any(re.search(p, msg_lower) for p in color_patterns)
        if is_color_question and not _last_bot_asked_housing_color_hist(history):
'''
    # Actually simpler: skip color summon if last bot asked housing color
    # Add helper inline
    old_color2 = '''        is_color_question = any(re.search(p, msg_lower) for p in color_patterns)
        if is_color_question:
            await self.telegram.send_to_all_admins(
                f"\\U0001F6A8 <b>ВАЖНО — клиент спрашивает про цвет!</b>\\n\\n"
'''
    # Use a different approach - check HOUSING_COLOR_ASK_MARKER in last bot msg
    pass

# Cleaner color skip
conv = CONV.read_text(encoding="utf-8")
if "HOUSING_COLOR_ASK_MARKER" not in conv or "цвет!</b>" in conv:
    # Import marker and skip
    if "HOUSING_COLOR_ASK," in conv and "HOUSING_COLOR_ASK_MARKER" not in conv.split("from app.services.faq_rules import")[1][:2500]:
        must_replace(
            CONV,
            "    HOUSING_COLOR_ASK,\n",
            "    HOUSING_COLOR_ASK,\n    HOUSING_COLOR_ASK_MARKER,\n",
            "import_color_marker",
        )
    conv = CONV.read_text(encoding="utf-8")
    # Remove broken guard if present
    if "answer_housing_color_followup(current_message, history):\n            # safety net" in conv:
        conv = conv.replace(
            '''        # --- Color question: notify admin, bot doesn't know colors ---
        # Ответ на housing «Имеет ли значение цвет?» уже обработан выше.
        if answer_housing_color_followup(current_message, history):
            # safety net if housing flow missed
            pass
        color_patterns = [
''',
            '''        # --- Color question: notify admin, bot doesn't know colors ---
        color_patterns = [
''',
            1,
        )
        CONV.write_text(conv, encoding="utf-8")
        print("OK removed safety-net stub")

    must_replace(
        CONV,
        '''        is_color_question = any(re.search(p, msg_lower) for p in color_patterns)
        if is_color_question:
''',
        '''        is_color_question = any(re.search(p, msg_lower) for p in color_patterns)
        _housing_color_pending = False
        for _m in reversed(history or []):
            if _m.get("role") != "assistant":
                continue
            _housing_color_pending = HOUSING_COLOR_ASK_MARKER in _t(
                _m.get("content") or ""
            )
            break
        if is_color_question and not _housing_color_pending:
''',
        "color_skip_housing",
    )

# Need _t in conversation_service — check if available
conv = CONV.read_text(encoding="utf-8")
if "from app.services.faq_rules import" in conv and "    _t," not in conv[:8000]:
    # use lower() instead to avoid importing _t
    if "HOUSING_COLOR_ASK_MARKER in _t(" in conv:
        must_replace(
            CONV,
            '''            _housing_color_pending = HOUSING_COLOR_ASK_MARKER in _t(
                _m.get("content") or ""
            )
''',
            '''            _housing_color_pending = HOUSING_COLOR_ASK_MARKER in (
                (_m.get("content") or "").lower()
            )
''',
            "color_marker_lower",
        )

prompt = PROMPT.read_text(encoding="utf-8")
if "КОРПУС: УТОЧНЕНИЕ" not in prompt:
    insert = (
        "--- КОРПУС: УТОЧНЕНИЕ ---\n"
        "Если клиент на объявлении корпуса спрашивает «есть в наличии данный корпус?» / «корпус есть?» — "
        "НЕ отвечай оффером «на 90%». Сначала уточни: "
        "«Правильно ли я понял, что вас интересует оригинальный корпус на iPhone …?». "
        "После согласия спроси: «Имеет ли значение цвет?». "
        "После ответа про цвет — покажи лоты корпусов из каталога и напиши: "
        "«Вот такие должны быть — именно тот, что в объявлении, гляну, если остановите выбор на нём».\n\n"
    )
    if "--- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ ---" in prompt:
        prompt = prompt.replace(
            "--- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ ---",
            insert + "--- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ ---",
            1,
        )
    elif "--- НАЛИЧИЕ ---" in prompt:
        prompt = prompt.replace("--- НАЛИЧИЕ ---\n", insert + "--- НАЛИЧИЕ ---\n", 1)
    else:
        raise SystemExit("no prompt anchor")
    PROMPT.write_text(prompt, encoding="utf-8")
    print("OK prompt")
else:
    print("prompt already has housing")

print("DONE")
