#!/usr/bin/env python3
"""Battery/АКБ ask → confirm «оригинальный аккумулятор?» → catalog links."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")

BATTERY_BLOCK = r'''

# --- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ «ОРИГИНАЛ?» → КАТАЛОГ ---------------------
# «есть АКБ для 12 mini?» → подтвердить оригинальный аккумулятор → ссылки.

_BATTERY_STOCK_PART_RE = re.compile(
    r"аккумулятор|\bакб\b|батаре|"
    r"\bакум\w*|\bаккум\w*",
    re.IGNORECASE,
)

_BATTERY_STOCK_INTENT_RE = re.compile(
    r"\bесть\b|в\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\s+тебя|у\s+вас|имеется|остал|прода[её]|"
    r"для\s+(?:айфон|iphone|\d)|"
    r"на\s+(?:айфон|iphone|\d)",
    re.IGNORECASE,
)

BATTERY_CONFIRM_MARKER = "оригинальный аккумулятор для"

BATTERY_CONFIRM_TMPL = (
    "Правильно ли я вас понял, что вас интересует оригинальный аккумулятор "
    "для {model}?"
)

BATTERY_CATALOG_INTRO = (
    "Вот такие вроде как должны быть — посмотрите, может что-то подойдёт вам:"
)

BATTERY_NEED_MODEL = (
    "Подскажите модель iPhone — уточню по аккумулятору."
)

BATTERY_NOT_FOUND = (
    "Сейчас в каталоге аккумуляторов на эту модель не вижу. "
    "Напишите, если поискать под заказ или другой вариант."
)

BATTERY_CONFIRM_NO_REPLY = (
    "Хорошо, уточните, пожалуйста, что именно нужно — "
    "оригинал, восстановленный или другой вариант."
)

_BATTERY_CONFIRM_YES_RE = re.compile(
    r"^(?:да+|ага|угу|конечно|верно|правильно|именно|то\s+что\s+нужно|"
    r"оригинал|аккумулятор|акб|батаре|давайте|ок|хорошо|куплю|беру)[.!]?$"
    r"|да[,.]?\s*(?:оригинал|аккумулятор|акб|батаре|верно|правильно|именно)|"
    r"интересует\s+оригинал|нужен\s+оригинал",
    re.IGNORECASE,
)

_BATTERY_CONFIRM_NO_RE = re.compile(
    r"^(?:нет|неа|не)[.!]?$|"
    r"не\s+оригинал|восстановлен|не\s+то|"
    r"не\s+правильно|неверно",
    re.IGNORECASE,
)


def is_battery_stock_request(message: str) -> bool:
    """Запрос АКБ/аккумулятора/батареи на модель — не 90%-glance текущего лота."""
    msg = message or ""
    t = _t(msg)
    if not t or not _BATTERY_STOCK_PART_RE.search(t):
        return False
    if is_motherboard_stock_request(msg) or is_display_stock_request(msg):
        return False
    if not _BATTERY_STOCK_INTENT_RE.search(t):
        return False
    return bool(_extract_model_from_texts(msg))


def battery_confirm_question(message: str) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
    if not model:
        return None
    pretty = _pretty_iphone_model(model)
    return BATTERY_CONFIRM_TMPL.format(model=pretty)


def battery_catalog_query(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
    if not model and history:
        for m in reversed(history):
            if m.get("role") != "assistant":
                continue
            c = m.get("content") or ""
            if BATTERY_CONFIRM_MARKER in _t(c):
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
    return f"аккумулятор {model}"


def format_battery_catalog_block(results: List[Dict[str, Any]]) -> str:
    lines = [BATTERY_CATALOG_INTRO]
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


def _last_bot_asked_battery_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return BATTERY_CONFIRM_MARKER in _t(msg.get("content") or "")
    return False


def answer_battery_confirm_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После уточнения про оригинальный аккумулятор. «__SEARCH__» / отказ / None."""
    if not _last_bot_asked_battery_confirm(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _BATTERY_CONFIRM_NO_RE.search(t):
        return BATTERY_CONFIRM_NO_REPLY
    if _BATTERY_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if re.search(r"\bда\b|верно|правильно|оригинал|акб|аккумулятор|батаре", t) and not re.search(
        r"\bнет\b|не\s+оригинал|восстановлен", t
    ):
        return "__SEARCH__"
    return None

'''


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


faq = FAQ.read_text(encoding="utf-8")
if "is_battery_stock_request" in faq:
    print("battery block already present — skip append")
else:
    # Insert before display block (display calls is_motherboard; battery should
    # not call is_display before display exists — order: battery before display
    # but is_battery_stock_request calls is_display_stock_request which is defined
    # later. Fix: only exclude motherboard in battery detector, or put battery
    # AFTER display block.
    # Put AFTER display helpers (before MB section) so is_display exists.
    # Actually display block is before MB. Insert battery after display's
    # answer_display_module_confirm_followup ends — before MB section.
    mb_marker = "\n# --- МАТЕРИНСКАЯ ПЛАТА: ПОИСК В КАТАЛОГЕ"
    if mb_marker not in faq:
        raise SystemExit("MB marker missing")
    # Soften circular call: don't call is_display from battery; use part regex only
    BATTERY_BLOCK_SAFE = BATTERY_BLOCK.replace(
        "    if is_motherboard_stock_request(msg) or is_display_stock_request(msg):\n"
        "        return False\n",
        "    if is_motherboard_stock_request(msg):\n"
        "        return False\n"
        "    if _DISPLAY_STOCK_PART_RE.search(t):\n"
        "        return False\n",
    )
    FAQ.write_text(
        faq.replace(mb_marker, BATTERY_BLOCK_SAFE + mb_marker, 1), encoding="utf-8"
    )
    print("OK appended battery block before MB")

# Also update is_display_stock_request to exclude battery part words
must_replace(
    FAQ,
    '''    if is_motherboard_stock_request(msg):
        return False
    if not _DISPLAY_STOCK_INTENT_RE.search(t):
        return False
    # Нужна модель в сообщении (14 Pro / iPhone 12 …)
    return bool(_extract_model_from_texts(msg))
''',
    '''    if is_motherboard_stock_request(msg):
        return False
    if _BATTERY_STOCK_PART_RE.search(t):
        return False
    if not _DISPLAY_STOCK_INTENT_RE.search(t):
        return False
    # Нужна модель в сообщении (14 Pro / iPhone 12 …)
    return bool(_extract_model_from_texts(msg))
''',
    "display_exclude_battery",
)

must_replace(
    CONV,
    '''    is_display_stock_request,
    display_module_confirm_question,
    display_catalog_query,
    format_display_catalog_block,
    answer_display_module_confirm_followup,
    DISPLAY_NEED_MODEL,
    DISPLAY_NOT_FOUND,
''',
    '''    is_display_stock_request,
    display_module_confirm_question,
    display_catalog_query,
    format_display_catalog_block,
    answer_display_module_confirm_followup,
    DISPLAY_NEED_MODEL,
    DISPLAY_NOT_FOUND,
    is_battery_stock_request,
    battery_confirm_question,
    battery_catalog_query,
    format_battery_catalog_block,
    answer_battery_confirm_followup,
    BATTERY_NEED_MODEL,
    BATTERY_NOT_FOUND,
''',
    "conv_imports",
)

must_replace(
    CONV,
    '''        # --- Дисплей/экран: уточнение «модуль?» → каталог ---
        disp_flow = await self._try_display_stock_flow(
''',
    '''        # --- АКБ/аккумулятор: уточнение «оригинал?» → каталог ---
        batt_flow = await self._try_battery_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
        )
        if batt_flow:
            return batt_flow

        # --- Дисплей/экран: уточнение «модуль?» → каталог ---
        disp_flow = await self._try_display_stock_flow(
''',
    "conv_wire_battery",
)

must_replace(
    CONV,
    '''            if not (
                is_motherboard_stock_request(current_message)
                or is_display_stock_request(current_message)
            ):
''',
    '''            if not (
                is_motherboard_stock_request(current_message)
                or is_display_stock_request(current_message)
                or is_battery_stock_request(current_message)
            ):
''',
    "conv_skip_glance_battery",
)

method = '''
    async def _try_battery_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
    ):
        """АКБ/батарея → уточнение «оригинальный аккумулятор?» → ссылки из каталога."""
        follow = answer_battery_confirm_followup(current_message, history)
        if follow and follow != "__SEARCH__":
            return {"text": f"{greeting_prefix}{follow}"}
        if follow == "__SEARCH__":
            query = battery_catalog_query(current_message, history)
            if not query:
                return {"text": f"{greeting_prefix}{BATTERY_NEED_MODEL}"}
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
                return {"text": f"{greeting_prefix}{BATTERY_NOT_FOUND}"}
            block = format_battery_catalog_block(search_results)
            return {"text": f"{greeting_prefix}{block}"}

        if not is_battery_stock_request(current_message):
            return None

        q = battery_confirm_question(current_message)
        if not q:
            return {"text": f"{greeting_prefix}{BATTERY_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}

'''

conv = CONV.read_text(encoding="utf-8")
if "async def _try_battery_stock_flow(" in conv:
    print("battery method already present")
else:
    anchor = "    async def _try_display_stock_flow("
    if anchor not in conv:
        raise SystemExit("display method anchor missing")
    CONV.write_text(conv.replace(anchor, method + "\n" + anchor, 1), encoding="utf-8")
    print("OK battery method inserted")

prompt = PROMPT.read_text(encoding="utf-8")
if "АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ" not in prompt:
    insert = (
        "--- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ ---\n"
        "Если клиент спрашивает «есть АКБ / акум / аккумулятор / батарея для iPhone N / на 12 mini?» — "
        "НЕ отвечай оффером «на 90%». Сначала уточни: "
        "«Правильно ли я вас понял, что вас интересует оригинальный аккумулятор для iPhone …?». "
        "После согласия («да») — покажи лоты из каталога и напиши: "
        "«Вот такие вроде как должны быть — посмотрите, может что-то подойдёт вам».\n\n"
    )
    if "--- ДИСПЛЕЙ / ЭКРАН: УТОЧНЕНИЕ МОДУЛЯ ---" in prompt:
        prompt = prompt.replace(
            "--- ДИСПЛЕЙ / ЭКРАН: УТОЧНЕНИЕ МОДУЛЯ ---",
            insert + "--- ДИСПЛЕЙ / ЭКРАН: УТОЧНЕНИЕ МОДУЛЯ ---",
            1,
        )
    else:
        prompt = prompt.replace("--- НАЛИЧИЕ ---\n", insert + "--- НАЛИЧИЕ ---\n", 1)
    PROMPT.write_text(prompt, encoding="utf-8")
    print("OK prompt")
else:
    print("prompt already has battery section")

print("DONE")
