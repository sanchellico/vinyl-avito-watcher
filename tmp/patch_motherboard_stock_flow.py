#!/usr/bin/env python3
"""Motherboard stock ask → catalog search + working/swap follow-up (not 90% glance)."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")

MB_BLOCK = r'''

# --- МАТЕРИНСКАЯ ПЛАТА: ПОИСК В КАТАЛОГЕ + РАБОЧАЯ / SWAP --------------------
# «у тебя плата есть iPhone 12?» — не оффер «на 90%», а поиск лотов.

_MB_STOCK_PART_RE = re.compile(
    r"(?<![оа])\bплат(?:а|ы|у|е|ой|ами|ам|ах)?\b|"
    r"материнск\w*|"
    r"\bmotherboard\b|"
    r"\bматеринк",
    re.IGNORECASE,
)

_MB_STOCK_INTENT_RE = re.compile(
    r"\bесть\b|в\s+наличии|нужн|ищу|интересу|подбер|поиск|"
    r"у\s+тебя|у\s+вас|имеется|остал|прода[её]|"
    r"сколько\s+сто|какая\s+цена|\bцена\b|почем",
    re.IGNORECASE,
)

MOTHERBOARD_PURPOSE_Q = "Нужна рабочая или для swap?"
MOTHERBOARD_PURPOSE_Q_MARKER = "рабочая или для swap"

MOTHERBOARD_SEARCH_INTRO = (
    "Может, что-то из этого ещё осталось:"
)

MOTHERBOARD_NEED_MODEL = (
    "Подскажите модель iPhone — поищу материнскую плату в каталоге."
)

MOTHERBOARD_NOT_FOUND = (
    "Сейчас в каталоге материнских плат на эту модель не вижу. "
    "Могу поискать под заказ — напишите, рабочая нужна или для swap?"
)

MOTHERBOARD_SWAP_PICK_LINE = "Ну вот это скорее всего пойдёт:"

MOTHERBOARD_WORKING_REPLY = (
    "Вы должны понимать: стоимость рабочей платы — как правило около 70% "
    "от стоимости б/у устройства. "
    "Нужна с Face ID или можно без? Какой бюджет? Сколько у нас есть времени? "
    "По идее могу найти вам такую под заказ, но точный срок, когда появится, "
    "к сожалению не скажу — обычно неделя–две."
)

_MB_SWAP_YES_RE = re.compile(
    r"\bswap\b|\bсвап\b|пересадк|донор|на\s+запчаст|"
    r"для\s+свап|для\s+swap|под\s+свап|под\s+swap|"
    r"не\s+рабоч|нерабоч",
    re.IGNORECASE,
)

_MB_WORKING_YES_RE = re.compile(
    r"рабоч|пользоват|жи traceая|исправн|с\s+face|без\s+face|"
    r"полноценн|для\s+телефона|чтобы\s+звон",
    re.IGNORECASE,
)

# typo fix in working regex - "жи traceая" was accidental. Fix below.
_MB_WORKING_YES_RE = re.compile(
    r"рабоч|пользоват|живая|исправн|с\s+face|без\s+face|"
    r"полноценн|для\s+телефона|чтобы\s+звон",
    re.IGNORECASE,
)

MB_CATALOG_PENDING_KEY = "bot:mb_catalog_pending:{chat_id}"
MB_CATALOG_PENDING_TTL_SEC = 3 * 3600


def is_motherboard_stock_request(message: str) -> bool:
    """Конкретный запрос материнской платы (не вопрос про лот-корпус и т.п.)."""
    msg = message or ""
    t = _t(msg)
    if not t or not _MB_STOCK_PART_RE.search(t):
        return False
    # «перекинуть плату в корпус» — body transfer, не каталог плат
    if BODY_TRANSFER_Q_RE.search(t) or is_body_transfer_question(msg):
        return False
    if _SERVICE_COMPLEX_REPAIR_RE.search(t) and re.search(
        r"ремонт|пайк|контроллер", t
    ):
        return False
    return bool(_MB_STOCK_INTENT_RE.search(t))


def motherboard_catalog_query(message: str, history: Optional[List[Dict[str, Any]]] = None) -> Optional[str]:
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


def format_motherboard_catalog_block(
    results: List[Dict[str, Any]],
    *,
    intro: str = MOTHERBOARD_SEARCH_INTRO,
) -> str:
    lines = [intro]
    for sr in results:
        bind_info = ""
        if sr.get("bind_status"):
            bind_info = f" ({sr['bind_status']})"
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        lines.append(f"• {sr.get('title') or 'Лот'} — {price_s}{bind_info}\n{sr.get('url') or ''}")
    lines.append("")
    lines.append(MOTHERBOARD_PURPOSE_Q)
    return "\n".join(lines).strip()


def pick_cheapest_catalog_item(
    results: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    priced = []
    for sr in results or []:
        p = sr.get("price")
        try:
            p_int = int(p) if p is not None else None
        except (TypeError, ValueError):
            p_int = None
        if p_int is None:
            continue
        priced.append((p_int, sr))
    if not priced:
        return None
    priced.sort(key=lambda x: x[0])
    return priced[0][1]


def _last_bot_asked_mb_purpose(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return MOTHERBOARD_PURPOSE_Q_MARKER in c
    return False


def answer_motherboard_purpose_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """
    После «Нужна рабочая или для swap?».
    Возвращает текст для рабочей, «__SWAP__» для swap, иначе None.
    """
    if not _last_bot_asked_mb_purpose(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _MB_SWAP_YES_RE.search(t):
        return "__SWAP__"
    if _MB_WORKING_YES_RE.search(t):
        return MOTHERBOARD_WORKING_REPLY
    # короткое «свап» / «рабочая»
    if re.match(r"^(?:swap|свап|пересадка)[.!]?$", t):
        return "__SWAP__"
    if re.match(r"^(?:рабоч\w*|живая)[.!]?$", t):
        return MOTHERBOARD_WORKING_REPLY
    return None


def set_motherboard_catalog_pending(
    chat_id: str,
    *,
    query: str,
    results: List[Dict[str, Any]],
) -> None:
    if not chat_id:
        return
    try:
        import json
        import redis as _redis
        from app.core.config import settings as _settings

        slim = []
        for sr in results or []:
            slim.append(
                {
                    "title": sr.get("title"),
                    "price": sr.get("price"),
                    "url": sr.get("url"),
                    "avito_item_id": sr.get("avito_item_id"),
                    "bind_status": sr.get("bind_status"),
                }
            )
        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        r.setex(
            MB_CATALOG_PENDING_KEY.format(chat_id=chat_id),
            MB_CATALOG_PENDING_TTL_SEC,
            json.dumps({"query": query, "results": slim}, ensure_ascii=False),
        )
    except Exception:
        pass


def get_motherboard_catalog_pending(chat_id: str) -> Optional[dict]:
    if not chat_id:
        return None
    try:
        import json
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        raw = r.get(MB_CATALOG_PENDING_KEY.format(chat_id=chat_id))
        if not raw:
            return None
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def clear_motherboard_catalog_pending(chat_id: str) -> None:
    if not chat_id:
        return
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        r.delete(MB_CATALOG_PENDING_KEY.format(chat_id=chat_id))
    except Exception:
        pass

'''


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


# Fix accidental typo in MB_BLOCK before writing - remove first broken _MB_WORKING_YES_RE
MB_BLOCK = MB_BLOCK.replace(
    '''_MB_WORKING_YES_RE = re.compile(
    r"рабоч|пользоват|жи traceая|исправн|с\s+face|без\s+face|"
    r"полноценн|для\s+телефона|чтобы\s+звон",
    re.IGNORECASE,
)

# typo fix in working regex - "жи traceая" was accidental. Fix below.
_MB_WORKING_YES_RE = re.compile(
    r"рабоч|пользоват|живая|исправн|с\s+face|без\s+face|"
    r"полноценн|для\s+телефона|чтобы\s+звон",
    re.IGNORECASE,
)
''',
    '''_MB_WORKING_YES_RE = re.compile(
    r"рабоч|пользоват|живая|исправн|с\s+face|без\s+face|"
    r"полноценн|для\s+телефона|чтобы\s+звон",
    re.IGNORECASE,
)
''',
)

# Check BODY_TRANSFER_Q_RE and _SERVICE_COMPLEX_REPAIR_RE exist
faq = FAQ.read_text(encoding="utf-8")
if "BODY_TRANSFER_Q_RE" not in faq:
    raise SystemExit("BODY_TRANSFER_Q_RE missing")
if "_SERVICE_COMPLEX_REPAIR_RE" not in faq and "SERVICE_COMPLEX" not in faq:
    # find actual name
    import re as _re
    m = _re.search(r"(_SERVICE\w*REPAIR\w*_RE|SERVICE_COMPLEX\w*_RE)", faq)
    print("complex repair symbol?", m.group(0) if m else None)

# Soften is_motherboard_stock_request if complex repair symbol differs
if "def answer_service_complex_repair_quote" in faq:
    # find the regex name used inside
    pass

# Use safer guards without _SERVICE_COMPLEX_REPAIR_RE if needed
MB_BLOCK = MB_BLOCK.replace(
    '''    if _SERVICE_COMPLEX_REPAIR_RE.search(t) and re.search(
        r"ремонт|пайк|контроллер", t
    ):
        return False
''',
    '''    if re.search(r"ремонт|пайк|контроллер|tristar|hydra", t) and re.search(
        r"сколько|стоим|цена|поч[её]м", t
    ):
        # цена ремонта платы — не каталог лотов
        return False
''',
)

# is_body_transfer_question signature - may need title
MB_BLOCK = MB_BLOCK.replace(
    "    if BODY_TRANSFER_Q_RE.search(t) or is_body_transfer_question(msg):\n",
    "    if BODY_TRANSFER_Q_RE.search(t):\n",
)

# Append before answer_flex_availability
marker = "\ndef answer_flex_availability("
if marker not in faq:
    raise SystemExit("answer_flex_availability marker not found")
if "is_motherboard_stock_request" in faq:
    print("mb stock already present — skip append")
else:
    FAQ.write_text(faq.replace(marker, MB_BLOCK + marker), encoding="utf-8")
    print("OK appended mb stock block")

# Expand answer_motherboard_question docstring note — optional

# conversation_service imports
must_replace(
    CONV,
    '''    answer_motherboard_question,
''',
    '''    answer_motherboard_question,
    is_motherboard_stock_request,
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
    "conv_imports",
)

# Insert motherboard flow before availability early glance
must_replace(
    CONV,
    '''        # --- Наличие запчасти (ранний ответ: 90% / OOS-пометка) ---
        _avail_early_re = re.compile(
''',
    '''        # --- Материнская плата: каталог + рабочая/swap (не оффер «90%») ---
        mb_flow = await self._try_motherboard_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
        )
        if mb_flow:
            return mb_flow

        # --- Наличие запчасти (ранний ответ: 90% / OOS-пометка) ---
        _avail_early_re = re.compile(
''',
    "conv_wire_before_avail",
)

# Also skip glance when motherboard request slips through
must_replace(
    CONV,
    '''        if _avail_early_re.search(current_message or ""):
            cam_stock0 = answer_main_camera_availability(
                current_message, title=title, description=description
            )
            if cam_stock0:
                return {"text": f"{greeting_prefix}{cam_stock0}"}
            flex_stock0 = answer_flex_availability(
                current_message, title=title, description=description
            )
            if flex_stock0:
                return {"text": f"{greeting_prefix}{flex_stock0}"}
            # Явный поиск другой модели в каталоге — не перехватываем
            if not re.search(
                r"(?:нуж\w*|ищу|поиск\w*|подбер).{0,30}(?:на\s+iphone|iphone\s+\d)",
                (current_message or "").lower(),
            ):
''',
    '''        if _avail_early_re.search(current_message or ""):
            # Конкретный запрос платы+модели — каталог, не glance текущего лота
            if is_motherboard_stock_request(current_message):
                pass
            else:
             cam_stock0 = answer_main_camera_availability(
                current_message, title=title, description=description
            )
            if False:
                pass
            elif False:
                pass
            # placeholder replaced below
            if not is_motherboard_stock_request(current_message):
              cam_stock0 = answer_main_camera_availability(
                current_message, title=title, description=description
              )
              if cam_stock0:
                return {"text": f"{greeting_prefix}{cam_stock0}"}
              flex_stock0 = answer_flex_availability(
                current_message, title=title, description=description
              )
              if flex_stock0:
                return {"text": f"{greeting_prefix}{flex_stock0}"}
            # Явный поиск другой модели в каталоге — не перехватываем
            if (not is_motherboard_stock_request(current_message)) and not re.search(
                r"(?:нуж\w*|ищу|поиск\w*|подбер).{0,30}(?:на\s+iphone|iphone\s+\d)",
                (current_message or "").lower(),
            ):
''',
    "conv_skip_glance_for_mb",
)

print("NOTE: skip glance block may be messy — verify manually if needed")

# Add method to ConversationService — insert before _try_catalog or after seller_catalog
method = r'''
    async def _try_motherboard_stock_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
    ) -> Optional[Dict[str, Any]]:
        """Плата + модель → каталог; затем рабочая / swap follow-up."""
        purpose = answer_motherboard_purpose_followup(current_message, history)
        if purpose == MOTHERBOARD_WORKING_REPLY:
            clear_motherboard_catalog_pending(avito_chat_id)
            return {"text": f"{greeting_prefix}{purpose}"}
        if purpose == "__SWAP__":
            pending = get_motherboard_catalog_pending(avito_chat_id)
            results = (pending or {}).get("results") or []
            query = (pending or {}).get("query")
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
            link_msg = (
                f"{MOTHERBOARD_SWAP_PICK_LINE}\n"
                f"{title_s}"
                + (f" — {price_s}" if price_s else "")
                + f"\n{cheapest.get('url')}"
            )
            return {
                "text": f"{greeting_prefix}{link_msg}",
            }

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

'''

conv = CONV.read_text(encoding="utf-8")
if "_try_motherboard_stock_flow" in conv:
    print("method already present")
else:
    anchor = "    async def seller_catalog_search_reply("
    if anchor not in conv:
        raise SystemExit("seller_catalog_search_reply anchor missing")
    # Ensure Optional, Dict imported - already used
    CONV.write_text(conv.replace(anchor, method + "\n" + anchor), encoding="utf-8")
    print("OK added _try_motherboard_stock_flow")

# Fix the messy avail skip block if we broke indentation - read and fix properly
conv = CONV.read_text(encoding="utf-8")
messy_start = conv.find("        if _avail_early_re.search(current_message or \"\"):")
if messy_start < 0:
    raise SystemExit("avail early block missing")
# Find next unique section
messy_end = conv.find("        # --- Наличие камер / шлейфов: сразу «Да, в наличии» ---", messy_start)
if messy_end < 0:
    raise SystemExit("cam section missing")
clean_block = '''        if _avail_early_re.search(current_message or ""):
            # Конкретный запрос платы — не glance текущего лота
            if not is_motherboard_stock_request(current_message):
                cam_stock0 = answer_main_camera_availability(
                    current_message, title=title, description=description
                )
                if cam_stock0:
                    return {"text": f"{greeting_prefix}{cam_stock0}"}
                flex_stock0 = answer_flex_availability(
                    current_message, title=title, description=description
                )
                if flex_stock0:
                    return {"text": f"{greeting_prefix}{flex_stock0}"}
                # Явный поиск другой модели в каталоге — не перехватываем
                if not re.search(
                    r"(?:нуж\\w*|ищу|поиск\\w*|подбер).{0,30}(?:на\\s+iphone|iphone\\s+\\d)",
                    (current_message or "").lower(),
                ):
                    if not listing_temporarily_unavailable(title, description):
                        pilot = detect_pilot_stock_part(
                            title, description, current_message
                        )
                        if pilot:
                            await self._schedule_stock_followup(
                                avito_chat_id=avito_chat_id,
                                conversation_id=conversation.id,
                                title=title,
                                description=description,
                                current_message=current_message,
                                part=pilot,
                            )
                    return {
                        "text": (
                            f"{greeting_prefix}"
                            f"{availability_glance_reply(current_message, title, description)}"
                        )
                    }

'''
CONV.write_text(conv[:messy_start] + clean_block + conv[messy_end:], encoding="utf-8")
print("OK cleaned avail early block")

# llm prompt note
prompt = PROMPT.read_text(encoding="utf-8")
old_p = "--- НАЛИЧИЕ ---\n"
if "МАТЕРИНСКАЯ ПЛАТА: КАТАЛОГ" not in prompt:
    insert = (
        "--- МАТЕРИНСКАЯ ПЛАТА (ЗАПРОС В КАТАЛОГ) ---\n"
        "Если клиент спрашивает «есть плата / материнская плата на iPhone N?» — "
        "это НЕ оффер «на 90%» по текущему лоту. Ищи в каталоге «материнская плата iPhone N», "
        "покажи ссылки («может, что-то из этого ещё осталось») и спроси: "
        "«Нужна рабочая или для swap?».\n"
        "Swap → предложи самый дешёвый лот из найденных («ну вот это скорее всего пойдёт») + ссылка.\n"
        "Рабочая → объясни, что цена рабочей платы обычно ~70% от б/у устройства; спроси Face ID / бюджет / сроки; "
        "под заказ обычно неделя–две, точную дату не обещай.\n\n"
    )
    prompt = prompt.replace(old_p, insert + old_p, 1)
    PROMPT.write_text(prompt, encoding="utf-8")
    print("OK prompt")
else:
    print("prompt already has mb section")

print("DONE")
