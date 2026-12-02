#!/usr/bin/env python3
"""Display/screen ask → confirm «дисплейный модуль?» → catalog links."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")

DISPLAY_BLOCK = r'''

# --- ДИСПЛЕЙ / ЭКРАН: УТОЧНЕНИЕ «МОДУЛЬ?» → КАТАЛОГ -------------------------
# «У вас есть экран для 14 Pro?» → подтвердить дисплейный модуль → ссылки.

_DISPLAY_STOCK_PART_RE = re.compile(
    r"дисплей|экран|"
    r"диспл\w*\s+модул|модул\w*\s+(?:диспл|экран)",
    re.IGNORECASE,
)

_DISPLAY_STOCK_INTENT_RE = re.compile(
    r"\bесть\b|в\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\s+тебя|у\s+вас|имеется|остал|прода[её]|"
    r"для\s+(?:айфон|iphone|\d)|"
    r"на\s+(?:айфон|iphone|\d)",
    re.IGNORECASE,
)

_DISPLAY_NOT_MODULE_RE = re.compile(
    r"переклей|передн\w*\s+стекл|только\s+стекл|стекл\w*\s+отдельн|"
    r"front\s*glass|олеофоб",
    re.IGNORECASE,
)

DISPLAY_MODULE_CONFIRM_MARKER = "дисплейный модуль для"

DISPLAY_MODULE_CONFIRM_TMPL = (
    "Правильно ли я понимаю, что вас интересует дисплейный модуль для {model}?"
)

DISPLAY_CATALOG_INTRO = (
    "Вот эти вроде остались — посмотрите, может что-то подойдёт вам:"
)

DISPLAY_NEED_MODEL = (
    "Подскажите модель iPhone — уточню по дисплейному модулю."
)

DISPLAY_NOT_FOUND = (
    "Сейчас в каталоге дисплеев на эту модель не вижу. "
    "Напишите, если поискать под заказ или другой вариант."
)

DISPLAY_CONFIRM_NO_REPLY = (
    "Хорошо, уточните, пожалуйста, что именно нужно — "
    "полный модуль, только стекло или что-то другое."
)

_DISPLAY_CONFIRM_YES_RE = re.compile(
    r"^(?:да+|ага|угу|конечно|верно|правильно|именно|то\s+что\s+нужно|"
    r"дисплейн\w*\s+модул|модул|нужен\s+модул|давайте|ок|хорошо|куплю|беру)[.!]?$"
    r"|да[,.]?\s*(?:модул|дисплей|экран|верно|правильно|именно)|"
    r"интересует\s+модул|нужен\s+дисплейн",
    re.IGNORECASE,
)

_DISPLAY_CONFIRM_NO_RE = re.compile(
    r"^(?:нет|неа|не)[.!]?$|"
    r"не\s+модул|только\s+стекл|переклей|не\s+то|"
    r"не\s+правильно|неверно",
    re.IGNORECASE,
)


def is_display_stock_request(message: str) -> bool:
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
    if not model and history:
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


def format_display_catalog_block(results: List[Dict[str, Any]]) -> str:
    lines = [DISPLAY_CATALOG_INTRO]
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


def _last_bot_asked_display_module_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return DISPLAY_MODULE_CONFIRM_MARKER in _t(msg.get("content") or "")
    return False


def answer_display_module_confirm_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """
    После уточнения про дисплейный модуль.
    «__SEARCH__» — искать в каталоге; текст — отказ; None — не наш follow-up.
    """
    if not _last_bot_asked_display_module_confirm(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _DISPLAY_CONFIRM_NO_RE.search(t):
        return DISPLAY_CONFIRM_NO_REPLY
    if _DISPLAY_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if re.search(r"\bда\b|верно|правильно|модул|именно", t) and not re.search(
        r"\bнет\b|не\s+модул|только\s+стекл", t
    ):
        return "__SEARCH__"
    return None

'''


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {n}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


faq = FAQ.read_text(encoding="utf-8")
if "is_display_stock_request" in faq:
    print("display block already in faq — skip append")
else:
    # Check is_perekley_service_question exists
    if "def is_perekley_service_question" not in faq:
        DISPLAY_BLOCK = DISPLAY_BLOCK.replace(
            "    if is_lot_perekley_question(msg) or is_perekley_service_question(msg):\n",
            "    if is_lot_perekley_question(msg):\n",
        )
    marker = "\ndef answer_flex_availability("
    # Block was inserted before answer_flex earlier; MB block is before flex.
    # Append display block before MB block or after MB helpers — before answer_flex is fine
    # but MB already before flex. Insert before MB section.
    mb_marker = "\n# --- МАТЕРИНСКАЯ ПЛАТА: ПОИСК В КАТАЛОГЕ"
    if mb_marker in faq:
        FAQ.write_text(faq.replace(mb_marker, DISPLAY_BLOCK + mb_marker, 1), encoding="utf-8")
        print("OK appended display block before MB")
    elif marker in faq:
        FAQ.write_text(faq.replace(marker, DISPLAY_BLOCK + marker, 1), encoding="utf-8")
        print("OK appended display block before flex")
    else:
        raise SystemExit("no insert marker")

# conversation imports
must_replace(
    CONV,
    '''    is_motherboard_stock_request,
    motherboard_catalog_query,
    format_motherboard_catalog_block,
    pick_cheapest_catalog_item,
    answer_motherboard_purpose_followup,
    set_motherboard_catalog_pending,
    get_motherboard_catalog_pending,
    clear_motherboard_catalog_pending,
    MOTHERBOARD_NEED_MODEL,
    MOTHERBOARD_NOT_FOUND,
    MOTHERBOARD_SWAP_PICK_LINE,
    MOTHERBOARD_WORKING_REPLY,
''',
    '''    is_motherboard_stock_request,
    motherboard_catalog_query,
    format_motherboard_catalog_block,
    pick_cheapest_catalog_item,
    answer_motherboard_purpose_followup,
    set_motherboard_catalog_pending,
    get_motherboard_catalog_pending,
    clear_motherboard_catalog_pending,
    MOTHERBOARD_NEED_MODEL,
    MOTHERBOARD_NOT_FOUND,
    MOTHERBOARD_SWAP_PICK_LINE,
    MOTHERBOARD_WORKING_REPLY,
    is_display_stock_request,
    display_module_confirm_question,
    display_catalog_query,
    format_display_catalog_block,
    answer_display_module_confirm_followup,
    DISPLAY_NEED_MODEL,
    DISPLAY_NOT_FOUND,
''',
    "conv_imports",
)

# Wire before motherboard flow
must_replace(
    CONV,
    '''        # --- Материнская плата: каталог + рабочая/swap (не оффер «90%») ---
        mb_flow = await self._try_motherboard_stock_flow(
''',
    '''        # --- Дисплей/экран: уточнение «модуль?» → каталог ---
        disp_flow = await self._try_display_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
        )
        if disp_flow:
            return disp_flow

        # --- Материнская плата: каталог + рабочая/swap (не оффер «90%») ---
        mb_flow = await self._try_motherboard_stock_flow(
''',
    "conv_wire_display",
)

# Skip glance for display stock requests too
must_replace(
    CONV,
    '''            # Конкретный запрос платы — не glance текущего лота
            if not is_motherboard_stock_request(current_message):
''',
    '''            # Конкретный запрос платы/экрана — не glance текущего лота
            if not (
                is_motherboard_stock_request(current_message)
                or is_display_stock_request(current_message)
            ):
''',
    "conv_skip_glance_display",
)

# Insert method before _try_motherboard_stock_flow
method = '''
    async def _try_display_stock_flow(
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
            if not query:
                return {"text": f"{greeting_prefix}{DISPLAY_NEED_MODEL}"}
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
                return {"text": f"{greeting_prefix}{DISPLAY_NOT_FOUND}"}
            block = format_display_catalog_block(search_results)
            return {"text": f"{greeting_prefix}{block}"}

        if not is_display_stock_request(current_message):
            return None

        q = display_module_confirm_question(current_message)
        if not q:
            return {"text": f"{greeting_prefix}{DISPLAY_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}

'''

conv = CONV.read_text(encoding="utf-8")
if "async def _try_display_stock_flow(" in conv:
    print("display method already present")
else:
    anchor = "    async def _try_motherboard_stock_flow("
    if anchor not in conv:
        raise SystemExit("mb method anchor missing")
    CONV.write_text(conv.replace(anchor, method + "\n" + anchor, 1), encoding="utf-8")
    print("OK display method inserted")

# Prompt
prompt = PROMPT.read_text(encoding="utf-8")
if "ДИСПЛЕЙ / ЭКРАН: УТОЧНЕНИЕ МОДУЛЯ" not in prompt:
    insert = (
        "--- ДИСПЛЕЙ / ЭКРАН: УТОЧНЕНИЕ МОДУЛЯ ---\n"
        "Если клиент спрашивает «есть экран / дисплей для iPhone N / на 14 Pro?» — "
        "НЕ отвечай оффером «на 90%» по текущему лоту. Сначала уточни: "
        "«Правильно ли я понимаю, что вас интересует дисплейный модуль для iPhone …?». "
        "После согласия («да») — покажи лоты из каталога и напиши: "
        "«Вот эти вроде остались — посмотрите, может что-то подойдёт вам». "
        "Не путай с переклейкой переднего стекла.\n\n"
    )
    if "--- МАТЕРИНСКАЯ ПЛАТА (ЗАПРОС В КАТАЛОГ) ---" in prompt:
        prompt = prompt.replace(
            "--- МАТЕРИНСКАЯ ПЛАТА (ЗАПРОС В КАТАЛОГ) ---",
            insert + "--- МАТЕРИНСКАЯ ПЛАТА (ЗАПРОС В КАТАЛОГ) ---",
            1,
        )
    else:
        prompt = prompt.replace("--- НАЛИЧИЕ ---\n", insert + "--- НАЛИЧИЕ ---\n", 1)
    PROMPT.write_text(prompt, encoding="utf-8")
    print("OK prompt")
else:
    print("prompt already has display section")

print("DONE")
