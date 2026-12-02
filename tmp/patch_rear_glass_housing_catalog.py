#!/usr/bin/env python3
"""Rear glass/cover → lcd-fix + housing pitch/catalog; model from history; seller «посмотрю»."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: count={text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# 1) Rear glass triggers include задняя крышка / замена задней
must_replace(
    FAQ,
    '''_REAR_GLASS_SERVICE_RE = re.compile(
    r"задн\\w*\\s+стекл|"
    r"стекл\\w*\\s+(?:сзади|задн)|"
    r"стекл\\w*.{0,30}корпус|"
    r"корпус\\w*.{0,30}стекл|"
    r"на\\s+корпусе\\s+стекл|"
    r"стекл\\w*\\s+отдельн",
    re.IGNORECASE,
)
''',
    '''_REAR_GLASS_SERVICE_RE = re.compile(
    r"задн\\w*\\s+стекл|"
    r"задн\\w*\\s+крышк|"
    r"стекл\\w*\\s+(?:сзади|задн)|"
    r"крышк\\w*\\s+(?:сзади|задн)|"
    r"стекл\\w*.{0,30}корпус|"
    r"корпус\\w*.{0,30}стекл|"
    r"на\\s+корпусе\\s+стекл|"
    r"стекл\\w*\\s+отдельн|"
    r"замен\\w*\\s+задн",
    re.IGNORECASE,
)
''',
    "rear glass triggers",
)

# 2) Model from history when part known
must_replace(
    FAQ,
    '''    model = _extract_model_from_texts(message)
    if not model and inherit_ctx:
        model = _extract_model_from_texts(title_n)
    if not model and inherit_ctx:
        model = _extract_model_from_texts(*user_texts[1:], *assistant_texts)
    if part and model:
''',
    '''    model = _extract_model_from_texts(message)
    # Follow-up без модели («а корпус в какую цену?») — модель из первого сообщения
    if not model:
        model = _extract_model_from_texts(*user_texts[1:])
    if not model and inherit_ctx:
        model = _extract_model_from_texts(title_n)
    if not model:
        model = _extract_model_from_texts(*assistant_texts)
    if not model and title_n:
        model = _extract_model_from_texts(title_n)
    if part and model:
''',
    "model from history",
)

# 3) Seller catalog verbs
must_replace(
    FAQ,
    '''_SELLER_PART_WORDS = (
    r"крышк|дисплей|экран|акб|аккумулятор|батаре|корпус|камер|шлейф|разъем"
)

_SELLER_CATALOG_CMD_RE = re.compile(
    r"(?is)"
    # «поищу крышку…» / «гляну что есть…»
    r"(?:сейчас\\s+)?(?:поищу|гляну|найду|подберу|покажу)"
    r".{0,120}(?:что\\s+есть|наличи|каталог|вариант|запрос|"
    + _SELLER_PART_WORDS
    + r")|"
    # «…по аккумуляторам iphone 16 pro, сейчас гляну»
    r"(?:"
    + _SELLER_PART_WORDS
    + r").{0,140}(?:сейчас\\s+)?(?:поищу|гляну|найду|подберу|покажу)|"
    r"что\\s+есть\\s+по\\b"
)
''',
    '''_SELLER_PART_WORDS = (
    r"крышк|дисплей|экран|акб|аккумулятор|батаре|корпус|камер|шлейф|разъем|стекл"
)

_SELLER_LOOK_VERBS = (
    r"поищу|гляну|найду|подберу|покажу|посмотрю|предложу|предлож"
)

_SELLER_CATALOG_CMD_RE = re.compile(
    r"(?is)"
    # «поищу крышку…» / «посмотрю что предложить из корпусов…»
    r"(?:сейчас\\s+)?(?:"
    + _SELLER_LOOK_VERBS
    + r")"
    r".{0,160}(?:что\\s+есть|что\\s+(?:вам\\s+)?можно\\s+предлож|предлож|"
    r"наличи|каталог|вариант|запрос|из\\s+(?:корпус|крышк|дисплей|экран)|"
    + _SELLER_PART_WORDS
    + r")|"
    r"(?:"
    + _SELLER_PART_WORDS
    + r").{0,140}(?:сейчас\\s+)?(?:"
    + _SELLER_LOOK_VERBS
    + r")|"
    r"что\\s+есть\\s+по\\b|"
    r"из\\s+корпус\\w*.{0,80}(?:iphone|айфон|оригинал)"
)
''',
    "seller catalog verbs",
)

must_replace(
    FAQ,
    '''_SELLER_CATALOG_CONTEXT_RE = re.compile(
    r"(?is)"
    r"(?:поищу|гляну|найду|подберу|покажу)"
    r".{0,100}(?:"
    r"по\\s+вашему\\s+запросу|"
    r"по\\s+запросу(?:\\s+клиента)?|"
    r"что\\s+есть\\s+по\\s+(?:вашему\\s+)?запросу|"
    r"по\\s+тому\\s+что\\s+(?:просил|нужен|нужна|ищете)|"
    r"что\\s+есть\\s+по\\s+вашему"
    r")"
)

_SELLER_CATALOG_SHORT_RE = re.compile(
    r"(?is)^\\s*(?:ок[,.]?\\s+|хорошо[,.]?\\s+)?"
    r"(?:сейчас\\s+)?"
    r"(?:поищу|гляну|найду|подберу|покажу)"
    r"(?:\\s+на\\s+складе|\\s+в\\s+каталоге)?[.!…]?\\s*$"
)
''',
    '''_SELLER_CATALOG_CONTEXT_RE = re.compile(
    r"(?is)"
    r"(?:поищу|гляну|найду|подберу|покажу|посмотрю|предложу)"
    r".{0,120}(?:"
    r"по\\s+вашему\\s+запросу|"
    r"по\\s+запросу(?:\\s+клиента)?|"
    r"что\\s+есть\\s+по\\s+(?:вашему\\s+)?запросу|"
    r"что\\s+(?:вам\\s+)?можно\\s+предлож|"
    r"по\\s+тому\\s+что\\s+(?:просил|нужен|нужна|ищете)|"
    r"что\\s+есть\\s+по\\s+вашему"
    r")"
)

_SELLER_CATALOG_SHORT_RE = re.compile(
    r"(?is)^\\s*(?:ок[,.]?\\s+|хорошо[,.]?\\s+)?"
    r"(?:сейчас\\s+)?"
    r"(?:поищу|гляну|найду|подберу|покажу|посмотрю)"
    r"(?:\\s+на\\s+складе|\\s+в\\s+каталоге)?[.!…]?\\s*$"
)
''',
    "seller context/short",
)

# 4) Rear glass service quote helpers + install guard
must_replace(
    FAQ,
    '''CHINESE_REAR_GLASS_NOTE = (
    "Важно: отдельно клеим неоригинальное (китайское) заднее стекло. "
    "Родное оригинальное на этой модели — только с заменой корпуса целиком."
)
''',
    '''CHINESE_REAR_GLASS_NOTE = (
    "Важно: отдельно клеим неоригинальное (китайское) заднее стекло. "
    "Родное оригинальное на этой модели — только с заменой корпуса целиком."
)

REAR_GLASS_HOUSING_PITCH = (
    "Надёжнее менять корпус целиком — так будет родное оригинальное заднее стекло, "
    "лучше прочность и герметичность. Сейчас покажу варианты корпусов из каталога."
)


def _resolve_model_from_dialog(
    message: str = "",
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    model = _extract_model_from_texts(message or "")
    if model:
        return model
    for m in reversed(history or []):
        if m.get("role") != "user":
            continue
        model = _extract_model_from_texts(m.get("content") or "")
        if model:
            return model
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        model = _extract_model_from_texts(m.get("content") or "")
        if model:
            return model
    return _extract_model_from_texts(title or "")


def is_rear_glass_service_price_question(message: str) -> bool:
    """«Сколько стоит замена задней крышки/стекла?» — услуга lcd-fix, не 3000+запчасть."""
    t = _t(message or "")
    if not t:
        return False
    if not (
        INSTALL_Q_RE.search(t)
        or re.search(r"сколько|стоимост|стоит|цена|прайс|почем|почём", t)
    ):
        return False
    return bool(
        _REAR_GLASS_SERVICE_RE.search(t)
        or re.search(r"задн\\w*\\s+(?:стекл|крышк)", t)
    )


def answer_rear_glass_service_quote(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    """Прайс заднего стекла/крышки (lcd-fix) + дожим к корпусу. housing_model → каталог."""
    msg = message or ""
    t = _t(msg)
    if not t:
        return None
    if is_lot_perekley_question(msg) or is_buy_part_not_glass(msg):
        return None
    if not is_rear_glass_service_price_question(msg):
        # без явной цены — не перехватываем «оригинал будет?» (chinese-vs)
        return None

    model = _resolve_model_from_dialog(msg, title, history)
    if not model:
        return {
            "text": (
                "Заднее стекло/крышку меняем отдельно — ориентир по прайсу модели "
                "(на линейке 11–14 Pro/Max отдельно это неоригинал). "
                "Подскажите модель iPhone — назову сумму и сразу покажу корпуса "
                "целиком из каталога: так надёжнее."
            )
        }

    lines = [_format_rear_glass_price_line(model)]
    if is_one_piece_rear_glass_model(model):
        lines.append(CHINESE_REAR_GLASS_NOTE)
        pretty = _pretty_iphone_model(model)
        lines.append(
            CHINESE_VS_ORIGINAL_REAR_REPLY.replace(
                "на этих моделях", f"на {pretty}", 1
            )
        )
    lines.append(REAR_GLASS_HOUSING_PITCH)
    return {"text": " ".join(lines).strip(), "housing_model": model}
''',
    "rear glass service quote",
)

# Install pricing must yield to rear glass/cover service
must_replace(
    FAQ,
    '''    """Work/installation pricing and bargaining — not parts purchase."""
    if is_front_glass:
        return None
    if is_repair_duration_question(message):
        return None

    msg = _t(message)
''',
    '''    """Work/installation pricing and bargaining — not parts purchase."""
    if is_front_glass:
        return None
    if is_repair_duration_question(message):
        return None
    # Заднее стекло/крышка — прайс lcd-fix, не «3000 + запчасть»
    if is_rear_glass_service_price_question(message):
        return None

    msg = _t(message)
''',
    "install yield rear glass",
)

# try_faq generic 3000 also — the INSTALL_Q fallback
must_replace(
    FAQ,
    '''    if INSTALL_Q_RE.search(msg) and not is_front_glass_context:
        note = (
            f" {BUDGET_VARIANTS_NOTE}"
            if has_budget_variants(message, title, description)
            else ""
        )
        return (
            f"Стоимость замены — 3000 ₽ плюс стоимость запчасти.{note}"
            " Если меняют несколько деталей сразу — скидка на работу."
        )
''',
    '''    if INSTALL_Q_RE.search(msg) and not is_front_glass_context:
        if is_rear_glass_service_price_question(message):
            rg = answer_rear_glass_service_quote(
                message, title=title, history=None
            )
            if rg and rg.get("text"):
                return rg["text"]
        note = (
            f" {BUDGET_VARIANTS_NOTE}"
            if has_budget_variants(message, title, description)
            else ""
        )
        return (
            f"Стоимость замены — 3000 ₽ плюс стоимость запчасти.{note}"
            " Если меняют несколько деталей сразу — скидка на работу."
        )
''',
    "try_faq rear glass before 3000",
)

# 5) Wire conversation_service
must_replace(
    CONV,
    """    answer_empty_vs_assembled_housing,
    bot_asked_damage_clarify,
""",
    """    answer_empty_vs_assembled_housing,
    answer_rear_glass_service_quote,
    bot_asked_damage_clarify,
""",
    "conv import",
)

must_replace(
    CONV,
    """        # --- Trade-in на лоте целого телефона ---
        trade_in_early = answer_trade_in_question(
            current_message, title=title, category=category
        )
        if trade_in_early:
            return {"text": f"{greeting_prefix}{trade_in_early}"}

        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
""",
    """        # --- Trade-in на лоте целого телефона ---
        trade_in_early = answer_trade_in_question(
            current_message, title=title, category=category
        )
        if trade_in_early:
            return {"text": f"{greeting_prefix}{trade_in_early}"}

        # --- Заднее стекло/крышка: lcd-fix + дожим к корпусу + каталог ---
        rear_svc = answer_rear_glass_service_quote(
            current_message, title=title, history=history
        )
        if rear_svc and rear_svc.get("text"):
            text = f"{greeting_prefix}{rear_svc['text']}"
            housing_model = rear_svc.get("housing_model")
            if housing_model:
                try:
                    results = await self.avito.search_items(
                        f"корпус {housing_model}", limit=CATALOG_SEARCH_LIMIT
                    )
                except Exception:
                    results = []
                if results:
                    lines = [
                        text,
                        "",
                        f"Вот варианты корпусов на {_format_iphone_model(housing_model)}:",
                    ]
                    for sr in results:
                        bind_info = ""
                        if sr.get("bind_status"):
                            bind_info = f" ({sr['bind_status']})"
                        lines.append(
                            f"• {sr['title']} — {sr['price']}₽{bind_info}\\n{sr['url']}"
                        )
                    text = "\\n".join(lines)
            return {"text": text}

        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
""",
    "conv wire rear glass + catalog",
)

print("DONE")
