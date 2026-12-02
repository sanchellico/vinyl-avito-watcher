#!/usr/bin/env python3
"""Avito sale price correction + no delivery-final on install quotes."""
from pathlib import Path
import py_compile

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# --- 1) Helpers after _bare_price_offer ---
must_replace(
    FAQ,
    '''def _bare_price_offer(message: str) -> Optional[int]:
    """Голое четырёх-пятизначное число в контексте сметы = названная цена."""
    msg = _t(message).replace("\\u00a0", " ")
    if _BARE_PRICE_UNIT_RE.search(msg):
        return None
    nums = re.findall(r"(?<![\\d.,])(\\d{4,5})(?![\\d.,])", msg)
    vals = [int(n) for n in nums if 1_000 <= int(n) <= 99_999]
    if len(vals) != 1:
        return None
    return vals[0]


def _install_total_breakdown(
''',
    '''def _bare_price_offer(message: str) -> Optional[int]:
    """Голое четырёх-пятизначное число в контексте сметы = названная цена."""
    msg = _t(message).replace("\\u00a0", " ")
    if _BARE_PRICE_UNIT_RE.search(msg):
        return None
    nums = re.findall(r"(?<![\\d.,])(\\d{4,5})(?![\\d.,])", msg)
    vals = [int(n) for n in nums if 1_000 <= int(n) <= 99_999]
    if len(vals) != 1:
        return None
    return vals[0]


_SUM_EXPR_RE = re.compile(
    r"(\\d[\\d\\s\\u00a0]{2,6})\\s*\\+\\s*(\\d[\\d\\s\\u00a0]{2,6})",
)


def extract_client_sum_expression(message: str) -> Optional[int]:
    """«2125+3000» / «2125 + 3000» → 5125."""
    msg = _t(message or "").replace("\\u00a0", " ")
    m = _SUM_EXPR_RE.search(msg)
    if not m:
        return None
    a = int(re.sub(r"\\D", "", m.group(1)))
    b = int(re.sub(r"\\D", "", m.group(2)))
    total = a + b
    if 500 <= total <= 5_000_000:
        return total
    return None


def _last_bot_quoted_amount(
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[int]:
    """Последняя крупная сумма, которую назвал бот (итог/цена)."""
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        text = _t(msg.get("content") or "").replace("\\u00a0", " ")
        if not text:
            continue
        # Каталожные списки с кучей цен — пропускаем
        if text.count("₽") + text.count("руб") > 3:
            continue
        vals = []
        for m in re.finditer(
            r"(\\d[\\d\\s]{2,7})\\s*(?:₽|руб)",
            text,
            re.IGNORECASE,
        ):
            val = int(re.sub(r"\\D", "", m.group(1)))
            if 500 <= val <= 5_000_000:
                vals.append(val)
        if not vals:
            continue
        # Берём наибольшую (обычно итог), иначе единственную
        return max(vals)
    return None


_SALE_HINT_RE = re.compile(
    r"скидк|распродаж|акци[яи]|в\\s+объявлен|на\\s+авито|"
    r"авито.{0,20}скид|же\\s*[)！!]|же\\s*$",
    re.IGNORECASE,
)

AVITO_SALE_APOLOGY = (
    "Я не учёл распродажу, которую запустила Авито — совершенно забыл про скидку, "
    "извините пожалуйста. Да, вы совершенно правы — цена {price} будет актуальной. "
    "Прошу прощения за мою невнимательность."
)

INSTALL_ON_SITE_FINAL_ASK = (
    "Финальную сумму можем обсудить уже на месте, когда приедете ко мне в мастерскую — "
    "кстати, да, когда планируете?"
)


def _looks_like_avito_sale_price(client: int, bot: int) -> bool:
    """Клиент называет чуть меньше каталожной — типичная распродажа Авито 5–20%."""
    if client <= 0 or bot <= 0 or client >= bot:
        return False
    # слишком большой «торг» — не распродажа
    if client < int(bot * 0.80):
        return False
    return True


def _is_uneven_price(amount: int) -> bool:
    """Некруглая сумма (не кратна 100) — часто цена со скидкой Авито."""
    return amount % 100 != 0


def answer_avito_sale_price_correction(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> Optional[str]:
    """Клиент поправляет цену бота на сумму со скидкой Авито (универсально)."""
    t = _t(message or "").strip()
    if not t or len(t) > 280:
        return None
    bot_amount = _last_bot_quoted_amount(history)
    if bot_amount is None:
        return None
    client_amount = (
        extract_client_sum_expression(message)
        or _extract_client_price_offer(message)
        or _bare_price_offer(message)
    )
    if client_amount is None:
        return None
    if not _looks_like_avito_sale_price(client_amount, bot_amount):
        return None
    # Нужен намёк: неровная сумма / «же)» / скидка / распродажа / правка после сметы
    install = is_install_service_context(message, title, history)
    hinted = (
        _is_uneven_price(client_amount)
        or bool(_SALE_HINT_RE.search(t))
        or install
    )
    if not hinted:
        return None
    reply = AVITO_SALE_APOLOGY.format(price=_format_rub(client_amount))
    if install:
        reply = f"{reply} {INSTALL_ON_SITE_FINAL_ASK}"
    return reply


def _install_total_breakdown(
''',
    "helpers_sale",
)


# --- 2) Fix is_quoted_part_price_pushback: don't steal install total corrections ---
must_replace(
    FAQ,
    '''def is_quoted_part_price_pushback(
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
''',
    '''def is_quoted_part_price_pushback(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент торгуется/«дорого» про уже названную цену детали, не про установку."""
    # Правка итога установки / сумма со скидкой Авито — не «торг по детали»
    if _history_has_install_quote(history):
        bot_amt = _last_bot_quoted_amount(history)
        client_amt = (
            extract_client_sum_expression(message)
            or _extract_client_price_offer(message)
            or _bare_price_offer(message)
        )
        if (
            bot_amt
            and client_amt
            and _looks_like_avito_sale_price(client_amt, bot_amt)
        ):
            return False
        if extract_client_sum_expression(message):
            return False
    quoted = _quoted_part_price_in_history(history)
    if quoted is None:
        return False
    msg = _t(message)
    if not msg or _EXPLICIT_INSTALL_BARGAIN_RE.search(msg):
        return False
    if INSTALL_Q_RE.search(msg):
        return False
''',
    "pushback_guard",
)


# --- 3) answer_install_total_followup: sale correction + trust N+M ---
must_replace(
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
    # Sticky «установке» в истории + торг по уже названной цене ДЕТАЛИ
    # (дисплей 9000 → «дороговато за 5») — НЕ сбрасывать в пол установки лота.
    if is_quoted_part_price_pushback(message, history):
        return None

    raw = _raw_install_total(title, description, price, message, history)
    if raw is None:
        return None

    confirm = bool(INSTALL_TOTAL_CONFIRM_RE.search(msg))
    offer = _extract_client_price_offer(message)
    if offer is None and _history_has_install_quote(history):
        # «Мм, 6500» — смета уже названа, голое число тоже про деньги
        offer = _bare_price_offer(message)
    bargaining = bool(BARGAIN_RE.search(msg) or (offer is not None and (confirm or "договор" in msg or msg.startswith("за "))))

    # Clarifying total / «на круг»
    if confirm and not (offer and bargaining and re.search(r"договор|уступ|дешев|скин", msg)):
        # Client asks about total → may silently round >20k down to thousand
        quoted = _quoted_install_total(raw, allow_round=True)
        if offer is not None:
            # клиент сам посчитал итог — сверяем с ним, а не называем своё число
            if abs(offer - quoted) <= 100:
                return (
                    "Да, всё верно — с удовольствием сделаем "
                    f"за {_format_rub(offer)} для вас."
                )
            if offer > quoted:
                return (
                    f"Да, с удовольствием сделаем за {_format_rub(quoted)} для вас."
                )
            return _install_total_breakdown(
                title, description, price, message, history, quoted
            )
        # Don't re-list 4000+22600 — только итог
        return f"Да, {_format_rub(quoted)}."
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

    # Распродажа Авито: клиент поправляет итог на неровную/скидочную сумму
    sale = answer_avito_sale_price_correction(message, history, title=title)
    if sale:
        return sale

    # Sticky «установке» в истории + торг по уже названной цене ДЕТАЛИ
    # (дисплей 9000 → «дороговато за 5») — НЕ сбрасывать в пол установки лота.
    if is_quoted_part_price_pushback(message, history):
        return None

    raw = _raw_install_total(title, description, price, message, history)
    if raw is None:
        return None

    confirm = bool(INSTALL_TOTAL_CONFIRM_RE.search(msg))
    sum_expr = extract_client_sum_expression(message)
    offer = sum_expr or _extract_client_price_offer(message)
    if offer is None and _history_has_install_quote(history):
        # «Мм, 6500» — смета уже названа, голое число тоже про деньги
        offer = _bare_price_offer(message)
    bargaining = bool(BARGAIN_RE.search(msg) or (offer is not None and (confirm or "договор" in msg or msg.startswith("за "))))

    # Clarifying total / «на круг»
    if confirm and not (offer and bargaining and re.search(r"договор|уступ|дешев|скин", msg)):
        # Client asks about total → may silently round >20k down to thousand
        quoted = _quoted_install_total(raw, allow_round=True)
        if offer is not None:
            # «2125+3000?» — доверяем арифметике клиента (цена со скидкой Авито)
            if sum_expr is not None:
                if abs(sum_expr - quoted) <= 100:
                    return (
                        "Да, всё верно — с удовольствием сделаем "
                        f"за {_format_rub(sum_expr)} для вас."
                    )
                if _looks_like_avito_sale_price(sum_expr, quoted) or sum_expr < quoted:
                    return (
                        f"Да, {_format_rub(sum_expr)}. "
                        f"{INSTALL_ON_SITE_FINAL_ASK}"
                    )
            # клиент сам посчитал итог — сверяем с ним, а не называем своё число
            if abs(offer - quoted) <= 100:
                return (
                    "Да, всё верно — с удовольствием сделаем "
                    f"за {_format_rub(offer)} для вас."
                )
            if offer > quoted:
                return (
                    f"Да, с удовольствием сделаем за {_format_rub(quoted)} для вас."
                )
            if _looks_like_avito_sale_price(offer, quoted):
                return answer_avito_sale_price_correction(
                    message, history, title=title
                ) or (
                    f"Да, {_format_rub(offer)}. {INSTALL_ON_SITE_FINAL_ASK}"
                )
            return _install_total_breakdown(
                title, description, price, message, history, quoted
            )
        # Don't re-list 4000+22600 — только итог
        return f"Да, {_format_rub(quoted)}."
''',
    "install_total_sale",
)


# --- 4) parts bargain: never delivery-final in install context ---
must_replace(
    FAQ,
    '''    if not is_parts_price_bargain(message, history, title):
        return None

    # Повторный торг после дежурной фразы — предложить уточнить 3–5%
    if _last_bot_parts_bargain_final(history):
        return PARTS_BARGAIN_INSIST_REPLY

    return parts_bargain_reply()
''',
    '''    if not is_parts_price_bargain(message, history, title):
        return None

    # Установка/запись на ремонт — не «доставка финальная»
    if is_install_service_context(message, title, history):
        sale = answer_avito_sale_price_correction(message, history, title=title)
        if sale:
            return sale
        return (
            "По установке без доставки — финальную сумму можем обсудить уже на месте, "
            "когда приедете ко мне в мастерскую. Кстати, когда планируете?"
        )

    # Повторный торг после дежурной фразы — предложить уточнить 3–5%
    if _last_bot_parts_bargain_final(history):
        return PARTS_BARGAIN_INSIST_REPLY

    return parts_bargain_reply()
''',
    "parts_bargain_install",
)


# --- 5) sanitize delivery-final fallback ---
must_replace(
    FAQ,
    '''    out = _DELIVERY_FINAL_SENTENCE_RE.sub(" ", text)
    out = re.sub(r"\\s{2,}", " ", out).strip()
    if out:
        return out
    raw = _raw_install_total(title, description, price, message, history)
    if raw is None:
        return "По установке цена та же, что называл выше."
    total = _quoted_install_total(raw, allow_round=True)
    return f"Да, с удовольствием сделаем за {_format_rub(total)} для вас."
''',
    '''    out = _DELIVERY_FINAL_SENTENCE_RE.sub(" ", text)
    out = re.sub(r"\\s{2,}", " ", out).strip()
    if out:
        return out
    sale = answer_avito_sale_price_correction(message, history, title=title)
    if sale:
        return sale
    return (
        "По установке без доставки — финальную сумму можем обсудить уже на месте, "
        f"когда приедете ко мне в мастерскую. {INSTALL_ON_SITE_FINAL_ASK}"
    )
''',
    "sanitize_fallback",
)


# --- 6) conversation_service imports + wire sale correction before parts bargain ---
must_replace(
    CONV,
    '''    answer_parts_price_bargain,
''',
    '''    answer_parts_price_bargain,
    answer_avito_sale_price_correction,
''',
    "conv_import",
)

must_replace(
    CONV,
            '''            # --- Итого / «на круг» / торг по установке (самовывоз, без «доставка финальная») ---
            install_total = answer_install_total_followup(
                message=current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            if install_total:
                return {"text": f"{greeting_prefix}{install_total}"}
''',
            '''            # --- Распродажа Авито: клиент поправляет цену бота ---
            sale_fix = answer_avito_sale_price_correction(
                current_message, history, title=title
            )
            if sale_fix:
                return {"text": f"{greeting_prefix}{sale_fix}"}

            # --- Итого / «на круг» / торг по установке (самовывоз, без «доставка финальная») ---
            install_total = answer_install_total_followup(
                message=current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            if install_total:
                return {"text": f"{greeting_prefix}{install_total}"}
''',
            "conv_early_sale",
)

must_replace(
    CONV,
    '''        install_total2 = answer_install_total_followup(
            message=current_message,
            title=title,
            description=description,
            price=price,
            history=history,
        )
        if install_total2:
            return {"text": f"{greeting_prefix}{install_total2}"}

        parts_bargain = answer_parts_price_bargain(
            current_message, history, title
        )
''',
    '''        install_total2 = answer_install_total_followup(
            message=current_message,
            title=title,
            description=description,
            price=price,
            history=history,
        )
        if install_total2:
            return {"text": f"{greeting_prefix}{install_total2}"}

        sale_fix2 = answer_avito_sale_price_correction(
            current_message, history, title=title
        )
        if sale_fix2:
            return {"text": f"{greeting_prefix}{sale_fix2}"}

        parts_bargain = answer_parts_price_bargain(
            current_message, history, title
        )
''',
    "conv_late_sale",
)


# --- 7) prompt backstop ---
must_replace(
    PROMPT,
    '''ВАЖНО: Вопрос про стоимость ЗАМЕНЫ / УСТАНОВКИ уже подразумевает самовывоз в сервис — НЕ говори «для доставки цена финальная».
''',
    '''ВАЖНО: Вопрос про стоимость ЗАМЕНЫ / УСТАНОВКИ уже подразумевает самовывоз в сервис — НЕ говори «для доставки цена финальная».
Если клиент записывается на ремонт / уточняет стоимость установки и называет сумму — НЕ отвечай про финальную цену доставки. Скажи, что финальную сумму можете обсудить на месте в мастерской, и спроси, когда планирует приехать.

Цены в нашей базе часто БЕЗ текущей распродажи Авито (реальная цена лота может быть на 10–15% ниже). Если клиент называет неровную сумму или поправляет твой итог («5125₽ же», «в объявлении скидка», «2125+3000») — НЕ спорь каталожной ценой и НЕ уходи в торг «доставка финальная». Извинись: не учёл распродажу Авито, забыл про скидку; подтверди сумму клиента как актуальную.
''',
    "prompt_sale",
)

for p in (FAQ, CONV, PROMPT):
    py_compile.compile(str(p), doraise=True)
    print(f"COMPILE_OK {p.name}")
