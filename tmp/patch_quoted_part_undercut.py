#!/usr/bin/env python3
"""Don't undercut a part price already quoted in chat (display 9000 → «могу за 5000»).

Root cause (05.11.2026, корпус 11 Pro Max 3000₽):
- Bot earlier said «подскажу по наличию и установке» → sticky REPAIR_CONTEXT
- Seller quoted display «9000₽ в состоянии нового»
- Client: «дороговато я думал за 5»
- is_parts_price_bargain blocked by sticky install context
- answer_install_total_followup treated it as housing install bargain
  (part 3000 + labor floor 2000) → «Могу за 5 000 ₽»
"""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def _replace(path: Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if old not in src:
        raise SystemExit(f"{path.name}: not found: {label}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"OK {path.name}: {label}")


# --- 1) Helpers + install_total guard + parts_bargain override + sanitizer ---

_replace(
    FAQ,
    '''def _history_has_install_quote(history: Optional[List[Dict[str, Any]]] = None) -> bool:
    for m in history or []:
        if m.get("role") != "assistant":
            continue
        if INSTALL_CONTEXT_HINT_RE.search(_t(m.get("content") or "")):
            return True
        if re.search(r"работа\\s+[\\d\\s]+.*запчаст|итого\\s+[\\d\\s]+\\s*₽", _t(m.get("content") or "")):
            return True
    return False
''',
    '''def _history_has_install_quote(history: Optional[List[Dict[str, Any]]] = None) -> bool:
    for m in history or []:
        if m.get("role") != "assistant":
            continue
        if INSTALL_CONTEXT_HINT_RE.search(_t(m.get("content") or "")):
            return True
        if re.search(r"работа\\s+[\\d\\s]+.*запчаст|итого\\s+[\\d\\s]+\\s*₽", _t(m.get("content") or "")):
            return True
    return False


# Цена ЗАПЧАСТИ, уже названная продавцом/ботом в чате (не работа, не итог под ключ).
_QUOTED_PART_PRICE_RE = re.compile(
    r"(\\d[\\d\\s\\u00a0]{2,7})\\s*(?:₽|руб)",
    re.IGNORECASE,
)
_QUOTED_PART_LABOR_NEAR_RE = re.compile(
    r"работ|установк|замен\\w*|итого|под\\s+ключ|доставк|самовывоз|"
    r"плюс\\s+стоимость|за\\s+работу",
    re.IGNORECASE,
)
# В текущем сообщении клиент явно про установку/итог — не перехватываем как торг по детали.
_EXPLICIT_INSTALL_BARGAIN_RE = re.compile(
    r"замен|установк|под\\s+ключ|работ\\w*|на\\s+круг|итого|"
    r"вс[её]\\s+вместе|перекин|перенес|пересад",
    re.IGNORECASE,
)


def _quoted_part_price_in_history(
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[int]:
    """Последняя озвученная цена детали (9000₽ дисплей) — пол для торга по запчасти."""
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        text = m.get("content") or ""
        t = _t(text)
        if not t:
            continue
        # Каталожные списки «• … — 7900₽» — не единый оффер по позиции в чате
        if re.search(r"[•·]\\s*.{0,80}\\d[\\d\\s]{2,6}\\s*(?:₽|руб)", t) and t.count("₽") + t.count("руб") > 1:
            continue
        found = None
        for match in _QUOTED_PART_PRICE_RE.finditer(t):
            start = max(0, match.start() - 40)
            window = t[start:match.start()]
            if _QUOTED_PART_LABOR_NEAR_RE.search(window):
                continue
            # «работа будет 2000 ₽» — labor, не деталь
            if re.search(r"работ\\w*[^\\d]{0,30}$", window):
                continue
            val = int(re.sub(r"\\D", "", match.group(1)))
            if 500 <= val <= 500_000:
                found = val
        if found is not None:
            return found
    return None


def _soft_client_price_vs_quote(
    message: str,
    quoted: Optional[int],
) -> Optional[int]:
    """«за 5» / «за 5к» при уже названных тысячах → 5000 (только для детекта уценки)."""
    offer = _extract_client_price_offer(message)
    if offer is not None:
        return offer
    if not quoted or quoted < 1000:
        return None
    msg = _t(message)
    m = re.search(
        r"(?:за|до|по)\\s*(\\d{1,3})\\s*(?:к\\b|тыс\\w*|тысяч)",
        msg,
    )
    if m:
        return int(m.group(1)) * 1000
    m = re.search(r"(?:за|до|по)\\s*(\\d{1,2})(?!\\d)", msg)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 99:
            approx = n * 1000
            # только если явно ниже уже названной цены детали
            if approx < quoted:
                return approx
    return None


def is_quoted_part_price_pushback(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент торгуется/«дорого» про уже названную цену детали, не про установку."""
    quoted = _quoted_part_price_in_history(history)
    if quoted is None:
        return False
    msg = _t(message)
    if not msg or _EXPLICIT_INSTALL_BARGAIN_RE.search(msg):
        return False
    if INSTALL_Q_RE.search(msg):
        return False
    if not BARGAIN_RE.search(msg):
        # голое «за 5» без «дорог» тоже pushback, если явно ниже квоты
        soft = _soft_client_price_vs_quote(message, quoted)
        return bool(soft is not None and soft < quoted)
    soft = _soft_client_price_vs_quote(message, quoted)
    if soft is not None and soft < quoted:
        return True
    # «дороговато» / торг без числа — всё равно про квоту детали, не про пол установки лота
    return bool(
        re.search(
            r"дорог|много\\s+стоит|не\\s+устраива|дешевле|скидк|уступ|торг|"
            r"по\\s+меньш|финальн|скин",
            msg,
        )
    )
''',
    "quoted_part_price helpers",
)


_replace(
    FAQ,
    '''def answer_install_total_followup(
    *,
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """«Получается 26600 на круг?» / торг по установке — без «доставка финальная»."""
    msg = _t(message)
    if not is_install_service_context(message, title, history):
        return None

    raw = _raw_install_total(title, description, price, message, history)
    if raw is None:
        return None
''',
    '''def answer_install_total_followup(
    *,
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """«Получается 26600 на круг?» / торг по установке — без «доставка финальная»."""
    msg = _t(message)
    if not is_install_service_context(message, title, history):
        return None
    # Sticky «установке» в истории + торг по уже названной цене ДЕТАЛИ
    # (дисплей 9000 → «дороговато за 5») — НЕ сбрасывать в пол установки лота.
    if is_quoted_part_price_pushback(message, history):
        return None

    raw = _raw_install_total(title, description, price, message, history)
    if raw is None:
        return None
''',
    "install_total guard vs quoted part",
)


_replace(
    FAQ,
    '''def is_parts_price_bargain(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> bool:
    """Haggle on listing price — not a catalog search for cheaper parts."""
    if is_install_service_context(message, title, history):
        return False
    if is_cheaper_alternatives_request(message, history, title):
        return False
    if _detect_part_type(message) or _detect_part_type(title):
        if CHEAPER_ALTERNATIVES_RE.search(_t(message)):
            return False
    t = _t(message)
    if CHEAPER_ALTERNATIVES_RE.search(t):
        return False
    if re.search(r"вариант", t) and _detect_part_type(title):
        return False
    return bool(BARGAIN_RE.search(t))
''',
    '''def is_parts_price_bargain(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> bool:
    """Haggle on listing price — not a catalog search for cheaper parts."""
    if is_cheaper_alternatives_request(message, history, title):
        return False
    if _detect_part_type(message) or _detect_part_type(title):
        if CHEAPER_ALTERNATIVES_RE.search(_t(message)):
            return False
    t = _t(message)
    if CHEAPER_ALTERNATIVES_RE.search(t):
        return False
    if re.search(r"вариант", t) and _detect_part_type(title):
        return False
    # Уже назвали цену детали — «дорого / за 5» это торг по ней, даже если
    # в истории мелькнуло слово «установка» (sticky repair context).
    if is_quoted_part_price_pushback(message, history):
        return True
    if is_install_service_context(message, title, history):
        return False
    return bool(BARGAIN_RE.search(t))
''',
    "parts_bargain respects quoted part pushback",
)


_replace(
    FAQ,
    '''def sanitize_delivery_final_in_install_context(
    text: str,
    *,
    message: str = "",
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """«Для доставки цена финальная» не к месту, когда речь о работе и самовывозе."""
''',
    '''_UNDERCUT_AGREE_RE = re.compile(
    r"(?:могу|сделаем|сделаю|отдам|прода[мшь]|договорим\\w*|готов\\w*)\\s+"
    r"(?:под\\s+ключ\\s+)?за\\s+(\\d[\\d\\s\\u00a0]{2,7})\\s*(?:₽|руб)?",
    re.IGNORECASE,
)


def sanitize_undercut_quoted_part_price(
    text: str,
    *,
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Нельзя соглашаться на цену ниже уже названной в чате цены детали."""
    if not text:
        return text
    quoted = _quoted_part_price_in_history(history)
    if quoted is None:
        return text
    # Явный торг по установке в этом сообщении — санитайзер не трогает смету работ
    if _EXPLICIT_INSTALL_BARGAIN_RE.search(_t(message or "")):
        return text
    m = _UNDERCUT_AGREE_RE.search(_t(text))
    if not m:
        return text
    offered = int(re.sub(r"\\D", "", m.group(1)))
    # допускаем только крошечную скидку самовывоза (~6–7%), не «9000→5000»
    if offered < int(quoted * 0.90):
        return parts_bargain_reply()
    return text


def sanitize_delivery_final_in_install_context(
    text: str,
    *,
    message: str = "",
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """«Для доставки цена финальная» не к месту, когда речь о работе и самовывозе."""
''',
    "sanitize_undercut_quoted_part_price",
)


# --- 2) conversation_service: import + wire sanitizer ---

_replace(
    CONV,
    '''    sanitize_delivery_final_in_install_context,
''',
    '''    sanitize_delivery_final_in_install_context,
    sanitize_undercut_quoted_part_price,
''',
    "import sanitize_undercut",
)


_replace(
    CONV,
    '''            text = sanitize_delivery_final_in_install_context(
                text,
                message=current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            text = _strip_phone_numbers(text)
''',
    '''            text = sanitize_delivery_final_in_install_context(
                text,
                message=current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            text = sanitize_undercut_quoted_part_price(
                text,
                message=current_message,
                history=history,
            )
            text = _strip_phone_numbers(text)
''',
    "wire sanitize_undercut in LLM chain",
)


# --- 3) prompt backstop ---

_replace(
    PROMPT,
    '''--- АРИФМЕТИКА И УЖЕ НАЗВАННЫЕ ЦЕНЫ (ЖЁСТКОЕ ПРАВИЛО) ---
Цену работы, названную тобой в этом чате, менять задним числом НЕЛЬЗЯ. Сказал «для iPhone 12 Pro работа будет 2000 ₽» — дальше считаешь от 2000 ₽, а не от верхней границы диапазона.
''',
    '''--- УЖЕ НАЗВАННАЯ ЦЕНА ДЕТАЛИ (ЖЁСТКОЕ ПРАВИЛО) ---
Если ты или продавец УЖЕ назвали цену запчасти в этом чате («дисплей 9000 ₽», «9000₽ в состоянии нового») — это пол.
Клиент говорит «дороговато», «я думал за 5», «за 5000 отдадите?» — НЕ соглашайся, НЕ пиши «могу за 5000», НЕ снижай названную цену детали до его цифры.
Отвечай как на торг по запчасти: для доставки цена финальная, при самовывозе возможна небольшая скидка (6–7%). Либо зови мастера на 3–5% — но не режь цену сам.
Не путай это с торгом по УСТАНОВКЕ лота из объявления: если обсуждали отдельную деталь (экран/дисплей на лоте корпуса) — торг про НЕЁ, а не «работа+корпус».

--- АРИФМЕТИКА И УЖЕ НАЗВАННЫЕ ЦЕНЫ (ЖЁСТКОЕ ПРАВИЛО) ---
Цену работы, названную тобой в этом чате, менять задним числом НЕЛЬЗЯ. Сказал «для iPhone 12 Pro работа будет 2000 ₽» — дальше считаешь от 2000 ₽, а не от верхней границы диапазона.
''',
    "prompt quoted part floor",
)

print("DONE")
