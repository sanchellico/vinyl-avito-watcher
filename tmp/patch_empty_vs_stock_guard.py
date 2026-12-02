#!/usr/bin/env python3
"""Don't let empty-vs-assembled explain steal «есть корпус в сборе?» — dump catalog instead."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
faq = FAQ.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}")
    return text.replace(old, new, 1)


# Guard: availability / stock ask for assembled → leave to housing catalog flow
faq = must(
    faq,
    '''def answer_empty_vs_assembled_housing(
    message: str,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """Почему пустой корпус дороже / дольше; почему в сборе — топовый вариант."""
    msg = message or ""
    t = _t(msg)
    if not t:
        return None
    # чистая длительность — отдельный ответ
    if is_repair_duration_question(msg) and (
        _EMPTY_HOUSING_DURATION_PART_RE.search(t)
        or _ASSEMBLED_HOUSING_DURATION_PART_RE.search(t)
    ):
        return None
    # Чистый прайс установки — оставляем answer_install_pricing
    if INSTALL_Q_RE.search(t) and not re.search(
        r"почему|отлича|разниц|лучше\\s+ли|топ\\w*\\s+вариант|в\\s+ч[её]м",
        t,
    ):
        return None
    asked = bool(_EMPTY_VS_ASSEMBLED_Q_RE.search(t))
''',
    '''def wants_assembled_housing_stock(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент ищет именно корпус в сборе / со шлейфами (наличие), не сравнение типов."""
    blob = _t(message or "")
    if history:
        for m in reversed(history[-8:]):
            if m.get("role") == "user":
                blob += " " + _t(m.get("content") or "")
    if not re.search(r"в\\s+сборе|со\\s+шлейф|внутрянк", blob):
        return False
    if re.search(
        r"почему|отлича|разниц|чем\\s+лучше|в\\s+ч[её]м|дорож|сложн|долож",
        _t(message or ""),
    ):
        return False
    return bool(
        re.search(
            r"\\bесть\\b|в\\s+наличии|найд|ищу|нужн|интересу|подбер|покаж|скин|"
            r"вариант|цвет|чёрн|черн|бел|золот|сереб|титан|син|красн|фиолет|зелён|зелен",
            _t(message or ""),
        )
    )


def answer_empty_vs_assembled_housing(
    message: str,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """Почему пустой корпус дороже / дольше; почему в сборе — топовый вариант."""
    msg = message or ""
    t = _t(msg)
    if not t:
        return None
    # «А есть корпус в сборе? Чёрный» — это наличие/каталог, не лекция про пустой vs в сборе
    if wants_assembled_housing_stock(msg):
        return None
    # чистая длительность — отдельный ответ
    if is_repair_duration_question(msg) and (
        _EMPTY_HOUSING_DURATION_PART_RE.search(t)
        or _ASSEMBLED_HOUSING_DURATION_PART_RE.search(t)
    ):
        return None
    # Чистый прайс установки — оставляем answer_install_pricing
    if INSTALL_Q_RE.search(t) and not re.search(
        r"почему|отлича|разниц|лучше\\s+ли|топ\\w*\\s+вариант|в\\s+ч[её]м",
        t,
    ):
        return None
    asked = bool(_EMPTY_VS_ASSEMBLED_Q_RE.search(t))
''',
    "empty_vs stock guard",
)

# Prefer assembled lots in catalog when client asked for в сборе
faq = must(
    faq,
    '''def format_housing_catalog_block(
    results: List[Dict[str, Any]],
    *,
    color: Optional[str] = None,
    max_items: int = 4,
) -> str:
    """Keep under Avito messenger ~1000 char limit (400 if longer)."""
    ranked = rank_housing_results_by_color(results, color)
    matched = [sr for sr in ranked if sr.get("color_match")]
    # Если цвет найден — шлём только его (обычно 1–2 лота), не разбавляя другими
    show = matched[: max(1, int(max_items or 4))] if matched else ranked[: max(1, int(max_items or 4))]
''',
    '''def prefer_assembled_housing_results(
    results: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Сначала «в сборе» / «со шлейфами», без «пустой»."""
    if not results:
        return results

    def _rank(sr: Dict[str, Any]) -> tuple:
        tl = _t(sr.get("title") or "")
        empty = 1 if re.search(r"пуст", tl) else 0
        assembled = 0 if re.search(r"в\\s+сборе|со\\s+шлейф|внутрянк", tl) else 1
        return (empty, assembled, sr.get("price") or 10**9)

    return sorted(results, key=_rank)


def format_housing_catalog_block(
    results: List[Dict[str, Any]],
    *,
    color: Optional[str] = None,
    max_items: int = 4,
    prefer_assembled: bool = False,
) -> str:
    """Keep under Avito messenger ~1000 char limit (400 if longer)."""
    pool = prefer_assembled_housing_results(results) if prefer_assembled else results
    if prefer_assembled:
        only_asm = [
            sr
            for sr in pool
            if re.search(r"в\\s+сборе|со\\s+шлейф", _t(sr.get("title") or ""))
            and not re.search(r"пуст", _t(sr.get("title") or ""))
        ]
        if only_asm:
            pool = only_asm
    ranked = rank_housing_results_by_color(pool, color)
    matched = [sr for sr in ranked if sr.get("color_match")]
    # Если цвет найден — шлём только его (обычно 1–2 лота), не разбавляя другими
    show = matched[: max(1, int(max_items or 4))] if matched else ranked[: max(1, int(max_items or 4))]
''',
    "prefer assembled format",
)

# Availability on empty lot must not claim «есть» when client asks for в сборе
faq = must(
    faq,
    '''    if not (
        AVAILABILITY_Q_RE.search(t)
        or re.search(r"не\\s+продали|ещ[её]\\s+есть", t)
    ):
        return None
    # Явный поиск другого/варианта корпуса — старый confirm/каталог flow
    if extract_requested_housing_color(t) and re.search(
        r"есть|найд|ищу|нужн|хотел", t
    ):
        return None
''',
    '''    if not (
        AVAILABILITY_Q_RE.search(t)
        or re.search(r"не\\s+продали|ещ[её]\\s+есть", t)
    ):
        return None
    # «есть корпус в сборе?» на лоте пустого — это поиск другого лота, не наличие текущего
    if wants_assembled_housing_stock(message) or re.search(
        r"в\\s+сборе|со\\s+шлейф|внутрянк", t
    ):
        return None
    # Явный поиск другого/варианта корпуса — старый confirm/каталог flow
    if extract_requested_housing_color(t) and re.search(
        r"есть|найд|ищу|нужн|хотел", t
    ):
        return None
''',
    "housing avail assembled guard",
)

FAQ.write_text(faq, encoding="utf-8")
print("OK faq")

# Wire prefer_assembled + direct catalog dump for assembled stock asks
CS = Path("/root/avito-bot/app/services/conversation_service.py")
cs = CS.read_text(encoding="utf-8")

old = '''            else:
                block = format_housing_catalog_block(
                    search_results, color=color, max_items=4
                )
                text = f"{greeting_prefix}{block}"
'''
new = '''            else:
                from app.services.faq_rules import wants_assembled_housing_stock
                block = format_housing_catalog_block(
                    search_results,
                    color=color,
                    max_items=4,
                    prefer_assembled=wants_assembled_housing_stock(
                        current_message, history
                    ),
                )
                text = f"{greeting_prefix}{block}"
'''
if old not in cs:
    raise SystemExit("FAIL: housing catalog wire")
cs = cs.replace(old, new, 1)

# Before confirm: if asked for assembled stock — dump catalog immediately
old2 = '''        if not is_housing_stock_request(
            current_message, title, description
        ):
            return None

        q = housing_confirm_question(current_message, title)
        if not q:
            return {"text": f"{greeting_prefix}{HOUSING_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}
'''
new2 = '''        if not is_housing_stock_request(
            current_message, title, description
        ):
            return None

        from app.services.faq_rules import wants_assembled_housing_stock
        if wants_assembled_housing_stock(current_message, history):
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
                    search_results,
                    color=color,
                    max_items=4,
                    prefer_assembled=True,
                )
                text = f"{greeting_prefix}{block}"
                if len(text) > 980:
                    text = text[:960].rsplit("\\n", 1)[0] + "\\n…"
            return {"text": text}

        q = housing_confirm_question(current_message, title)
        if not q:
            return {"text": f"{greeting_prefix}{HOUSING_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}
'''
if old2 not in cs:
    raise SystemExit("FAIL: assembled direct dump wire")
cs = cs.replace(old2, new2, 1)

CS.write_text(cs, encoding="utf-8")
print("OK cs")
