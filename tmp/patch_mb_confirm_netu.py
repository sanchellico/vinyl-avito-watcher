#!/usr/bin/env python3
"""MB stock: match «нету/нет/случайно»; confirm «нужна материнская плата на …?» then catalog."""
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


must_replace(
    FAQ,
    '''_MB_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|"
    r"сколько\\s+сто|какая\\s+цена|\\bцена\\b|почем",
    re.IGNORECASE,
)
''',
    '''_MB_STOCK_INTENT_RE = re.compile(
    r"\\bесть\\b|\\bнету?\\b|\\bнет\\b|в\\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\\s+тебя|у\\s+вас|имеется|остал|прода[её]|случайно|"
    r"сколько\\s+сто|какая\\s+цена|\\bцена\\b|почем",
    re.IGNORECASE,
)
''',
    "mb_intent_netu",
)

must_replace(
    FAQ,
    '''MOTHERBOARD_PURPOSE_Q = "Нужна рабочая или для swap?"
MOTHERBOARD_PURPOSE_Q_MARKER = "рабочая или для swap"

MOTHERBOARD_SEARCH_INTRO = (
    "Может, что-то из этого ещё осталось:"
)

MOTHERBOARD_NEED_MODEL = (
    "Подскажите модель iPhone — поищу материнскую плату в каталоге."
)
''',
    '''MOTHERBOARD_PURPOSE_Q = "Нужна рабочая или для swap?"
MOTHERBOARD_PURPOSE_Q_MARKER = "рабочая или для swap"

MOTHERBOARD_CONFIRM_MARKER = "нужна материнская плата на"

MOTHERBOARD_CONFIRM_TMPL = (
    "Правильно ли я понимаю, что вам нужна материнская плата на {model}?"
)

MOTHERBOARD_CONFIRM_NO_REPLY = (
    "Хорошо, уточните, пожалуйста, что именно нужно."
)

_MB_CONFIRM_YES_RE = re.compile(
    r"^(?:да+|ага|угу|конечно|верно|правильно|именно|то\\s+что\\s+нужно|"
    r"плата|материнск|давайте|ок|хорошо|куплю|беру)[.!]?$"
    r"|да[,.]?\\s*(?:плата|материнск|верно|правильно|именно)|"
    r"нужна\\s+плата|нужна\\s+материнск",
    re.IGNORECASE,
)

_MB_CONFIRM_NO_RE = re.compile(
    r"^(?:нет|неа|не)[.!]?$|"
    r"не\\s+плата|не\\s+материнск|не\\s+то|"
    r"не\\s+правильно|неверно",
    re.IGNORECASE,
)

MOTHERBOARD_SEARCH_INTRO = (
    "Может, что-то из этого ещё осталось:"
)

MOTHERBOARD_NEED_MODEL = (
    "Подскажите модель iPhone — поищу материнскую плату в каталоге."
)
''',
    "mb_confirm_constants",
)

# After is_motherboard_stock_request, add confirm helpers before catalog_query
must_replace(
    FAQ,
    '''def motherboard_catalog_query(message: str, history: Optional[List[Dict[str, Any]]] = None) -> Optional[str]:
    """Query like «материнская плата iphone 12»."""
    model = _extract_model_from_texts(message or "")
    if not model and history:
        for m in reversed(history):
            if m.get("role") != "user":
                continue
            model = _extract_model_from_texts(m.get("content") or "")
            if model:
                break
    if not model:
        return None
    return f"материнская плата {model}"
''',
    '''def motherboard_confirm_question(message: str) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
    if not model:
        return None
    pretty = _pretty_iphone_model(model)
    return MOTHERBOARD_CONFIRM_TMPL.format(model=pretty)


def _last_bot_asked_mb_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return MOTHERBOARD_CONFIRM_MARKER in c and MOTHERBOARD_PURPOSE_Q_MARKER not in c
    return False


def answer_motherboard_confirm_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После уточнения «нужна материнская плата на …?». «__SEARCH__» / отказ / None."""
    if not _last_bot_asked_mb_confirm(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _MB_CONFIRM_NO_RE.search(t):
        return MOTHERBOARD_CONFIRM_NO_REPLY
    if _MB_CONFIRM_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|плата|материнск", t) and not re.search(
        r"\\bнет\\b|не\\s+плата|не\\s+материнск", t
    ):
        return "__SEARCH__"
    return None


def motherboard_catalog_query(message: str, history: Optional[List[Dict[str, Any]]] = None) -> Optional[str]:
    """Query like «материнская плата iphone 12»."""
    model = _extract_model_from_texts(message or "")
    if not model and history:
        for m in reversed(history):
            if m.get("role") != "assistant":
                continue
            c = m.get("content") or ""
            if MOTHERBOARD_CONFIRM_MARKER in _t(c):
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
    return f"материнская плата {model}"
''',
    "mb_confirm_helpers",
)

# Also require model for stock request (like display/battery) — already have model extraction in flow
# Soften: is_motherboard_stock_request currently doesn't require model — OK, NEED_MODEL handles it.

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
    motherboard_confirm_question,
    answer_motherboard_confirm_followup,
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
    "conv_imports",
)

must_replace(
    CONV,
    '''    async def _try_motherboard_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
    ):
        """Плата + модель → каталог; затем рабочая / swap follow-up."""
        purpose = answer_motherboard_purpose_followup(current_message, history)
        if purpose == MOTHERBOARD_WORKING_REPLY:
            clear_motherboard_catalog_pending(avito_chat_id)
            return {"text": f"{greeting_prefix}{purpose}"}
        if purpose == "__SWAP__":
            pending = get_motherboard_catalog_pending(avito_chat_id)
            results = (pending or {}).get("results") or []
            if not results:
                query = motherboard_catalog_query(current_message, history)
                if query:
                    results = await self.avito.search_items(
                        query, limit=CATALOG_SEARCH_LIMIT
                    )
            cheapest = pick_cheapest_catalog_item(results)
            clear_motherboard_catalog_pending(avito_chat_id)
            if not cheapest or not cheapest.get("url"):
                return {
                    "text": (
                        f"{greeting_prefix}"
                        "Для swap сейчас не вижу однозначного лота с ценой — "
                        "гляну ещё и вернусь."
                    )
                }
            price = cheapest.get("price")
            price_s = f"{price}₽" if price is not None else ""
            title_s = cheapest.get("title") or "лот"
            lines = [MOTHERBOARD_SWAP_PICK_LINE, title_s]
            if price_s:
                lines[1] = f"{title_s} — {price_s}"
            lines.append(str(cheapest.get("url")))
            return {"text": f"{greeting_prefix}" + "\\n".join(lines)}

        if not is_motherboard_stock_request(current_message):
            return None

        query = motherboard_catalog_query(current_message, history)
        if not query:
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NEED_MODEL}"}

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
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NOT_FOUND}"}

        set_motherboard_catalog_pending(
            avito_chat_id, query=query, results=search_results
        )
        block = format_motherboard_catalog_block(search_results)
        return {"text": f"{greeting_prefix}{block}"}
''',
    '''    async def _try_motherboard_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
    ):
        """Плата → уточнение модели → каталог; затем рабочая / swap follow-up."""
        purpose = answer_motherboard_purpose_followup(current_message, history)
        if purpose == MOTHERBOARD_WORKING_REPLY:
            clear_motherboard_catalog_pending(avito_chat_id)
            return {"text": f"{greeting_prefix}{purpose}"}
        if purpose == "__SWAP__":
            pending = get_motherboard_catalog_pending(avito_chat_id)
            results = (pending or {}).get("results") or []
            if not results:
                query = motherboard_catalog_query(current_message, history)
                if query:
                    results = await self.avito.search_items(
                        query, limit=CATALOG_SEARCH_LIMIT
                    )
            cheapest = pick_cheapest_catalog_item(results)
            clear_motherboard_catalog_pending(avito_chat_id)
            if not cheapest or not cheapest.get("url"):
                return {
                    "text": (
                        f"{greeting_prefix}"
                        "Для swap сейчас не вижу однозначного лота с ценой — "
                        "гляну ещё и вернусь."
                    )
                }
            price = cheapest.get("price")
            price_s = f"{price}₽" if price is not None else ""
            title_s = cheapest.get("title") or "лот"
            lines = [MOTHERBOARD_SWAP_PICK_LINE, title_s]
            if price_s:
                lines[1] = f"{title_s} — {price_s}"
            lines.append(str(cheapest.get("url")))
            return {"text": f"{greeting_prefix}" + "\\n".join(lines)}

        confirm = answer_motherboard_confirm_followup(current_message, history)
        if confirm and confirm != "__SEARCH__":
            return {"text": f"{greeting_prefix}{confirm}"}
        do_search = confirm == "__SEARCH__"

        if not do_search and not is_motherboard_stock_request(current_message):
            return None

        if not do_search:
            q = motherboard_confirm_question(current_message)
            if not q:
                return {"text": f"{greeting_prefix}{MOTHERBOARD_NEED_MODEL}"}
            return {"text": f"{greeting_prefix}{q}"}

        query = motherboard_catalog_query(current_message, history)
        if not query:
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NEED_MODEL}"}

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
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NOT_FOUND}"}

        set_motherboard_catalog_pending(
            avito_chat_id, query=query, results=search_results
        )
        block = format_motherboard_catalog_block(search_results)
        return {"text": f"{greeting_prefix}{block}"}
''',
    "conv_mb_flow",
)

prompt = PROMPT.read_text(encoding="utf-8")
if "Правильно ли я понимаю, что вам нужна материнская плата" not in prompt:
    insert = (
        "--- МАТЕРИНСКАЯ ПЛАТА: УТОЧНЕНИЕ ---\n"
        "Если клиент спрашивает «плата / платы есть / нету / нет случайно на 13 Pro?» — "
        "НЕ молчи и НЕ отвечай оффером «на 90%». Сначала уточни: "
        "«Правильно ли я понимаю, что вам нужна материнская плата на iPhone …?». "
        "После «да» — покажи лоты из каталога («Может, что-то из этого ещё осталось») "
        "и спроси «Нужна рабочая или для swap?».\n\n"
    )
    if "--- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ ---" in prompt:
        prompt = prompt.replace(
            "--- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ ---",
            insert + "--- АКБ / АККУМУЛЯТОР: УТОЧНЕНИЕ ---",
            1,
        )
    elif "--- КОРПУС: УТОЧНЕНИЕ ---" in prompt:
        prompt = prompt.replace(
            "--- КОРПУС: УТОЧНЕНИЕ ---",
            insert + "--- КОРПУС: УТОЧНЕНИЕ ---",
            1,
        )
    else:
        prompt = prompt.replace("--- НАЛИЧИЕ ---\n", insert + "--- НАЛИЧИЕ ---\n", 1)
    PROMPT.write_text(prompt, encoding="utf-8")
    print("OK prompt")
else:
    print("prompt already updated")

print("DONE")
