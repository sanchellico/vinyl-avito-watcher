#!/usr/bin/env python3
"""Glass damage clarify + lcd-fix.ru prices for front (переклейка) / rear glass."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1 occurrence, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


def insert_before(path: Path, marker: str, block: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if marker not in text:
        raise SystemExit(f"FAIL {label}: marker not found")
    if "answer_glass_damage_dialog" in text and "DAMAGE_CLARIFY_MARKER" in text:
        print(f"SKIP {label}: already present")
        return
    path.write_text(text.replace(marker, block + marker, 1), encoding="utf-8")
    print(f"OK {label}")


# --- faq_rules: confirm marker + glass damage block -------------------------
must_replace(
    FAQ,
    '''_CONFIRM_AWAIT_MARKERS = (
    "правильно ли я",  # любой уточняющий «Правильно ли я понял/понимаю/вас понял»
    "оригинальный корпус на",
    "имеет ли значение цвет",
    "дисплейный модуль для",
    "оригинальный аккумулятор для",
    "оригинальная камера на",
    "нужна материнская плата на",
    "рабочая или для swap",
    "находитесь в санкт-петербурге",
    "у вас не работает face id",
)
''',
    '''_CONFIRM_AWAIT_MARKERS = (
    "правильно ли я",  # любой уточняющий «Правильно ли я понял/понимаю/вас понял»
    "оригинальный корпус на",
    "имеет ли значение цвет",
    "дисплейный модуль для",
    "оригинальный аккумулятор для",
    "оригинальная камера на",
    "нужна материнская плата на",
    "рабочая или для swap",
    "находитесь в санкт-петербурге",
    "у вас не работает face id",
    "что именно разбито",
    "только стёкла или ещё",
)
''',
    "faq confirm markers",
)

GLASS_BLOCK = r'''
# --- СТЕКЛО / ПЕРЕКЛЕЙКА / ЗАДНЕЕ СТЕКЛО (цены lcd-fix.ru) -----------------
# «трещина на экране / можно стекло поменять» = переклейка переднего стекла.
# «стекло на корпусе отдельно» = замена заднего стекла.
# После «что именно разбито?» — не молчать: назвать цены и уточнить детали.

DAMAGE_CLARIFY_MARKER = "что именно разбито"
DAMAGE_CLARIFY_ASK = (
    "Понял, сочувствую. Скажите, что именно разбито — заднее стекло, экран "
    "(переднее стекло дисплея), или ещё что-то? От этого зависит, менять стекло "
    "отдельно или корпус/дисплей целиком."
)
DAMAGE_MORE_ASK = (
    "Ещё уточните: рамка/корпус погнут или только стёкла? "
    "И разбито ли что-то ещё кроме того, что уже назвали?"
)

_BROKEN_DEVICE_RE = re.compile(
    r"\bразбил\w*|\bразбит\w*|\bтреснул\w*|\bтрещин\w*|\bбит\w*\s+(?:экран|дисплей|стекл|корпус)|"
    r"(?:экран|дисплей|стекл|корпус)\w*.{0,15}\bбит",
    re.IGNORECASE,
)

_FRONT_GLASS_SERVICE_RE = re.compile(
    r"переклей|"
    r"передн\w*\s+стекл|"
    r"стекл\w*\s+(?:на\s+)?(?:диспл|экран)|"
    r"(?:диспл|экран)\w*.{0,25}стекл|"
    r"стекл\w*.{0,25}(?:помен|замен|смен)|"
    r"(?:помен|замен|смен)\w*.{0,25}стекл|"
    r"можно\s+(?:ли\s+)?(?:там\s+)?стекл|"
    r"трещин\w*.{0,40}(?:экран|дисплей)|"
    r"(?:экран|дисплей)\w*.{0,40}трещин",
    re.IGNORECASE,
)

_REAR_GLASS_SERVICE_RE = re.compile(
    r"задн\w*\s+стекл|"
    r"стекл\w*\s+(?:сзади|задн)|"
    r"стекл\w*.{0,30}корпус|"
    r"корпус\w*.{0,30}стекл|"
    r"на\s+корпусе\s+стекл|"
    r"стекл\w*\s+отдельн",
    re.IGNORECASE,
)

_SCREEN_CRACK_RE = re.compile(
    r"(?:на\s+)?(?:экране|дисплее).{0,20}трещин|"
    r"трещин\w*.{0,20}(?:на\s+)?(?:экране|дисплее|экран|дисплей)|"
    r"(?:экран|дисплей)\w*.{0,15}(?:разбит|тресн|бит)",
    re.IGNORECASE,
)


def bot_asked_damage_clarify(
    history: Optional[List[Dict[str, Any]]] = None,
    last_bot_msg: Optional[str] = None,
) -> bool:
    blob = _t(last_bot_msg or "")
    if DAMAGE_CLARIFY_MARKER in blob or "только стёкла или ещё" in blob:
        return True
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return DAMAGE_CLARIFY_MARKER in c or "только стёкла или ещё" in c
    return False


def is_bare_broken_device_notice(message: str) -> bool:
    """Короткое «Разбила» / «разбит» без деталей — спросить, что именно."""
    t = _t(message).strip()
    if not t or len(t) > 40:
        return False
    if not _BROKEN_DEVICE_RE.search(t):
        return False
    if _FRONT_GLASS_SERVICE_RE.search(t) or _REAR_GLASS_SERVICE_RE.search(t):
        return False
    if _SCREEN_CRACK_RE.search(t):
        return False
    if re.search(r"сколько|стоимост|цена|прайс|ориентир", t):
        return False
    return True


def wants_front_glass_service(message: str, history: Optional[List[Dict[str, Any]]] = None) -> bool:
    t = _t(message)
    if not t:
        return False
    if is_lot_perekley_question(message) or is_buy_part_not_glass(message):
        return False
    if _FRONT_GLASS_SERVICE_RE.search(t) or _SCREEN_CRACK_RE.search(t):
        # «стекло на корпусе» — заднее, не переклейка
        if _REAR_GLASS_SERVICE_RE.search(t) and not (
            _SCREEN_CRACK_RE.search(t) or re.search(r"экран|дисплей|передн|переклей", t)
        ):
            return False
        return True
    # после уточнения повреждений + короткое «экран/стекло»
    if bot_asked_damage_clarify(history) and re.search(
        r"экран|дисплей|стекл|переклей|трещин", t
    ):
        if _REAR_GLASS_SERVICE_RE.search(t) and not re.search(
            r"экран|дисплей|передн|переклей", t
        ):
            return False
        return True
    return False


def wants_rear_glass_service(message: str, history: Optional[List[Dict[str, Any]]] = None) -> bool:
    t = _t(message)
    if not t:
        return False
    if _REAR_GLASS_SERVICE_RE.search(t):
        return True
    if bot_asked_damage_clarify(history) and re.search(
        r"задн|сзади|крышк|корпус", t
    ) and re.search(r"стекл|разбит|тресн", t):
        return True
    return False


def _format_front_glass_price_line(model: str) -> str:
    try:
        from app.services.lcd_fix_prices import front_glass_quote_parts, format_rub
    except Exception:
        return (
            f"На {_pretty_iphone_model(model)} переклейку переднего стекла делаем — "
            "сумму уточню по состоянию экрана."
        )
    parts = front_glass_quote_parts(model)
    pretty = _pretty_iphone_model(model)
    if not parts:
        return (
            f"На {pretty} переклейку переднего стекла делаем; "
            "точную сумму скажу после модели/фото экрана."
        )
    glass = parts["glass"]
    asm = parts["assembly"]
    line = (
        f"На {pretty} переклейка переднего стекла — ориентир около {format_rub(glass)} ₽"
    )
    if asm:
        line += (
            f" (+{format_rub(asm)} ₽ разборка/сборка с новой влагозащитной проклейкой)"
        )
    line += "."
    return line


def _format_rear_glass_price_line(model: str) -> str:
    try:
        from app.services.lcd_fix_prices import rear_glass_quote, format_rub
    except Exception:
        return (
            f"Заднее стекло на {_pretty_iphone_model(model)} меняем отдельно — "
            "сумму уточню."
        )
    price = rear_glass_quote(model)
    pretty = _pretty_iphone_model(model)
    if not price:
        return f"Заднее стекло на {pretty} меняем отдельно; сумму уточню по модели."
    return (
        f"Замена заднего стекла на корпусе {pretty} отдельно — "
        f"ориентир около {format_rub(price)} ₽."
    )


def answer_glass_damage_dialog(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    last_bot_msg: Optional[str] = None,
) -> Optional[str]:
    """
    Диалог про разбитое стекло / переклейку / заднее стекло.
    Не молчать после «что именно разбито?» — назвать цены и уточнить дальше.
    """
    msg = message or ""
    t = _t(msg)
    if not t:
        return None

    if is_lot_perekley_question(msg) or is_buy_part_not_glass(msg):
        return None

    awaiting = bot_asked_damage_clarify(history, last_bot_msg)
    bare = is_bare_broken_device_notice(msg)
    front = wants_front_glass_service(msg, history)
    rear = wants_rear_glass_service(msg, history)

    if not (awaiting or bare or front or rear):
        return None

    model = (
        _extract_model_from_texts(msg)
        or _extract_model_from_texts(title or "")
        or None
    )
    if not model and history:
        for m in reversed(history):
            model = _extract_model_from_texts(m.get("content") or "")
            if model:
                break
    if not model and title:
        model = _extract_model_from_texts(title)

    if bare and not (front or rear or awaiting):
        return DAMAGE_CLARIFY_ASK

    # После уточнения без деталей про стекло — мягко переспросить / дать оба варианта
    if awaiting and not front and not rear and not _SCREEN_CRACK_RE.search(t):
        # цвет / завтра / wifi — всё равно не молчать
        bits = []
        if re.search(r"завтра|сегодня|смог|удобн|приед|подъед", t):
            bits.append("Насчёт визита — хорошо, напишите удобное время.")
        if re.search(r"вай[\s-]?фай|wi[\s-]?fi|wifi", t):
            bits.append(
                "По Wi‑Fi без осмотра не обещаю: иногда помогает замена корпуса "
                "в сборе со шлейфами, но это не гарантия — смотрим на месте."
            )
        if re.search(r"бел|чёрн|черн|синий|золот|серебр|красн|титан", t) and len(t) < 80:
            bits.append("Цвет учтём при подборе корпуса.")
        bits.append(
            "По повреждениям: если трещина на экране — это переклейка переднего стекла; "
            "если только заднее — меняем заднее стекло отдельно (дешевле полного корпуса). "
            + DAMAGE_MORE_ASK
        )
        if model and (re.search(r"стекл|экран|дисплей|корпус|разбит|трещин|сколько|цен", t) or bits):
            # If they asked price vaguely while awaiting — quote both briefly
            if re.search(r"сколько|стоимост|стоит|цена|прайс|сумм", t):
                lines = []
                if model:
                    lines.append(_format_front_glass_price_line(model))
                    lines.append(_format_rear_glass_price_line(model))
                lines.append(DAMAGE_MORE_ASK)
                return " ".join(lines)
        return " ".join(bits)

    lines: List[str] = []
    if front or _SCREEN_CRACK_RE.search(t):
        lines.append(
            "Да — трещина/стекло на экране это переклейка переднего стекла дисплея, "
            "этим занимаемся."
        )
        if model:
            lines.append(_format_front_glass_price_line(model))
        else:
            lines.append("Подскажите модель iPhone — назову сумму точнее.")
        lines.append(
            "Делаем, если дисплей оригинальный: без пятен, полос и тёмных участков, "
            "тач по всей площади — иначе надёжнее полный модуль."
        )

    if rear:
        if model:
            lines.append(_format_rear_glass_price_line(model))
        else:
            lines.append(
                "Заднее стекло на корпусе меняем отдельно — модель подскажите для суммы."
            )

    if front and rear:
        lines.append(
            "Если нужны оба стекла — можно сделать за один визит; "
            "если рамка погнута — тогда уже корпус целиком."
        )

    if re.search(r"вай[\s-]?фай|wi[\s-]?fi|wifi", t):
        lines.append(
            "Wi‑Fi без осмотра не гарантирую: иногда помогает корпус в сборе, "
            "решение — после диагностики."
        )

    if re.search(r"завтра|сегодня|смог|удобн", t):
        lines.append("По времени визита — напишите, когда удобно.")

    if not any("рамка" in _t(x) or "погнут" in _t(x) for x in lines):
        lines.append(DAMAGE_MORE_ASK)

    if not lines:
        return None
    return " ".join(lines)


'''

insert_before(
    FAQ,
    "\n\n# Короткие «да/нет» после уточняющих вопросов бота — НЕ скипать (SKIP_REGEX).\n",
    GLASS_BLOCK,
    "faq glass damage block",
)

# --- conversation_service imports + front glass patterns + quote + wiring ----
must_replace(
    CONV,
    """    is_perekley_service_question,
    answer_lot_perekley_question,
    pick_duplicate_short_reply,
""",
    """    is_perekley_service_question,
    answer_lot_perekley_question,
    answer_glass_damage_dialog,
    bot_asked_damage_clarify,
    is_bare_broken_device_notice,
    wants_front_glass_service,
    wants_rear_glass_service,
    pick_duplicate_short_reply,
""",
    "conv imports",
)

must_replace(
    CONV,
    """FRONT_GLASS_PATTERNS = [
    r"переклей",
    r"передн\\w*\\s+стекл",
    r"стекл\\w*\\s+диспл",
    r"стекл\\w*\\s+экран",
    r"восстановлен\\w*\\s+диспл",
    r"восстановлен\\w*\\s+экран",
    r"замен\\w*\\s+передн",
    r"замен\\w*\\s+стекл",
    r"замен\\w*\\s+стекл\\w*\\s+(?:диспл|экран|модул)",
    r"ремонт\\w*\\s+стекл",
    r"ремонт\\w*\\s+стекл\\w*\\s+(?:диспл|экран|модул)",
    r"занимает\\w*.{0,20}перекл",
    r"делает\\w*.{0,20}перекл",
    r"срез\\w*\\s+стекл",
    r"(?:сколько|стоимост|стоит|цена|прайс).{0,35}стекл",
    r"стекл\\w*.{0,35}(?:сколько|стоимост|стоит|цена|прайс)",
]
REAR_GLASS_PATTERN = r"задн\\w*\\s+стекл"
""",
    """FRONT_GLASS_PATTERNS = [
    r"переклей",
    r"передн\\w*\\s+стекл",
    r"стекл\\w*\\s+диспл",
    r"стекл\\w*\\s+экран",
    r"восстановлен\\w*\\s+диспл",
    r"восстановлен\\w*\\s+экран",
    r"замен\\w*\\s+передн",
    r"замен\\w*\\s+стекл",
    r"замен\\w*\\s+стекл\\w*\\s+(?:диспл|экран|модул)",
    r"ремонт\\w*\\s+стекл",
    r"ремонт\\w*\\s+стекл\\w*\\s+(?:диспл|экран|модул)",
    r"занимает\\w*.{0,20}перекл",
    r"делает\\w*.{0,20}перекл",
    r"срез\\w*\\s+стекл",
    r"(?:сколько|стоимост|стоит|цена|прайс).{0,35}стекл",
    r"стекл\\w*.{0,35}(?:сколько|стоимост|стоит|цена|прайс)",
    r"стекл\\w*.{0,20}(?:помен|замен|смен)",
    r"(?:помен|замен|смен)\\w*.{0,20}стекл",
    r"можно\\s+(?:ли\\s+)?(?:там\\s+)?стекл",
    r"трещин\\w*.{0,40}(?:экран|дисплей)",
    r"(?:экран|дисплей)\\w*.{0,40}трещин",
]
REAR_GLASS_PATTERN = (
    r"задн\\w*\\s+стекл|"
    r"стекл\\w*\\s+(?:сзади|задн)|"
    r"на\\s+корпусе\\s+стекл|"
    r"стекл\\w*.{0,25}корпус|"
    r"корпус\\w*.{0,25}стекл"
)
""",
    "conv front/rear patterns",
)

must_replace(
    CONV,
    """def _has_front_glass_intent(text: str) -> bool:
    t = (text or "").lower()
    if re.search(REAR_GLASS_PATTERN, t):
        return False
    if _has_face_id_topic_for_exclusion(t):
        return False
""",
    """def _has_rear_glass_intent(text: str) -> bool:
    t = (text or "").lower()
    return bool(re.search(REAR_GLASS_PATTERN, t))


def _has_front_glass_intent(text: str) -> bool:
    t = (text or "").lower()
    # Чисто заднее стекло на корпусе — не переклейка дисплея
    if _has_rear_glass_intent(t) and not re.search(
        r"экран|дисплей|передн|переклей|трещин", t
    ):
        return False
    if _has_face_id_topic_for_exclusion(t):
        return False
""",
    "conv has_front_glass_intent rear guard",
)

must_replace(
    CONV,
    """    async def _quote_front_glass_repair(
        self, model_str: str, greeting_prefix: str
    ) -> Dict[str, Any]:
        results = await self.avito.search_items(f"дисплей {model_str}", limit=15)
        model_label = _format_iphone_model(model_str)
        if not results:
            return {
                "text": (
                    f"{greeting_prefix}Да, занимаемся переклейкой переднего стекла. "
                    f"На {model_label} ориентир — около 40% от стоимости дисплейного модуля "
                    f"для этой модели. Для точной суммы пришлите фото включённого экрана; "
                    f"срок переклейки — 3–4 часа."
                )
            }
        max_item = max(results, key=lambda r: r["price"])
        max_price = max_item["price"]
        repair_price = _round_price_100(max_price * 0.4)
        text = (
            f"{greeting_prefix}Да, занимаемся переклейкой переднего стекла. "
            f"На {model_label} ориентир — около {repair_price:,} ₽ (~40% от стоимости дисплея). "
            "Делаем только если дисплей оригинальный: нет артефактов, пятен, полос, "
            "тёмных участков, тач работает по всей площади — иначе надёжнее полная замена модуля. "
            "Если всё устраивает — пришлите фото включённого экрана для точной оценки; "
            "если сомневаетесь — можем предложить б/у оригинальный модуль с донора. "
            "Срок переклейки — 3–4 часа."
        ).replace(",", " ")
        return {"text": text}
""",
    """    async def _quote_front_glass_repair(
        self, model_str: str, greeting_prefix: str
    ) -> Dict[str, Any]:
        model_label = _format_iphone_model(model_str)
        try:
            from app.services.lcd_fix_prices import front_glass_quote_parts, format_rub
            parts = front_glass_quote_parts(model_str)
        except Exception:
            parts = None
        if parts:
            glass = parts["glass"]
            asm = parts["assembly"]
            price_bit = f"ориентир около {format_rub(glass)} ₽"
            if asm:
                price_bit += (
                    f" (+{format_rub(asm)} ₽ разборка/сборка с новой "
                    f"влагозащитной проклейкой)"
                )
            text = (
                f"{greeting_prefix}Да, занимаемся переклейкой переднего стекла. "
                f"На {model_label} {price_bit}. "
                "Делаем только если дисплей оригинальный: нет артефактов, пятен, полос, "
                "тёмных участков, тач работает по всей площади — иначе надёжнее полная замена модуля. "
                "Если всё устраивает — пришлите фото включённого экрана для точной оценки; "
                "если сомневаетесь — можем предложить б/у оригинальный модуль с донора. "
                "Срок переклейки — 3–4 часа."
            )
            return {"text": text}

        results = await self.avito.search_items(f"дисплей {model_str}", limit=15)
        if not results:
            return {
                "text": (
                    f"{greeting_prefix}Да, занимаемся переклейкой переднего стекла. "
                    f"На {model_label} ориентир — около 40% от стоимости дисплейного модуля "
                    f"для этой модели. Для точной суммы пришлите фото включённого экрана; "
                    f"срок переклейки — 3–4 часа."
                )
            }
        max_item = max(results, key=lambda r: r["price"])
        max_price = max_item["price"]
        repair_price = _round_price_100(max_price * 0.4)
        text = (
            f"{greeting_prefix}Да, занимаемся переклейкой переднего стекла. "
            f"На {model_label} ориентир — около {repair_price:,} ₽ (~40% от стоимости дисплея). "
            "Делаем только если дисплей оригинальный: нет артефактов, пятен, полос, "
            "тёмных участков, тач работает по всей площади — иначе надёжнее полная замена модуля. "
            "Если всё устраивает — пришлите фото включённого экрана для точной оценки; "
            "если сомневаетесь — можем предложить б/у оригинальный модуль с донора. "
            "Срок переклейки — 3–4 часа."
        ).replace(",", " ")
        return {"text": text}
""",
    "conv quote front glass lcd-fix",
)

must_replace(
    CONV,
    """        # --- Переклей лота (родное стекло?) до прайса услуги переклейки ---
        lot_perekley = answer_lot_perekley_question(
            current_message, title=title, description=description
        )
""",
    """        # --- Разбито / переклейка экрана / заднее стекло (lcd-fix) — не молчать ---
        glass_damage = answer_glass_damage_dialog(
            current_message,
            history=history,
            title=title,
            last_bot_msg=last_bot_msg,
        )
        if glass_damage:
            return {"text": f"{greeting_prefix}{glass_damage}"}

        # --- Переклей лота (родное стекло?) до прайса услуги переклейки ---
        lot_perekley = answer_lot_perekley_question(
            current_message, title=title, description=description
        )
""",
    "conv wire glass_damage dialog",
)

# Exempt damage-clarify followups from SKIP
must_replace(
    CONV,
            """            elif is_short_confirm_reply_expected(intake_history, content):
                # «да» после «оригинальный корпус на …?» / цвет / плата / дисплей
                logger.info("confirm_followup_reply", content=content[:50])
            else:
                logger.info("skip_reply", content=content[:50], reason="not_a_question")
                return {"text": None, "skipped": True}
""",
            """            elif is_short_confirm_reply_expected(intake_history, content):
                # «да» после «оригинальный корпус на …?» / цвет / плата / дисплей
                logger.info("confirm_followup_reply", content=content[:50])
            elif bot_asked_damage_clarify(intake_history, last_bot_for_intake):
                logger.info("damage_clarify_reply", content=content[:50])
            elif is_bare_broken_device_notice(content) or wants_front_glass_service(
                content, intake_history
            ) or wants_rear_glass_service(content, intake_history):
                logger.info("glass_service_reply", content=content[:50])
            else:
                logger.info("skip_reply", content=content[:50], reason="not_a_question")
                return {"text": None, "skipped": True}
""",
    "conv skip exempt damage/glass",
)

# --- webhook: cooldown bypass for glass/price/damage ------------------------
must_replace(
    WEBHOOK,
    """def _should_process(chat_id: str, message_id: str) -> bool:
    \"\"\"Check dedup + cooldown (human takeover handled separately).\"\"\"
    now = time.time()

    # Dedup: skip if we've seen this message_id
    if chat_id in _recent_messages:
        _recent_messages[chat_id] = {
            mid: ts for mid, ts in _recent_messages[chat_id].items()
            if now - ts < DEDUP_WINDOW
        }
        if message_id and message_id in _recent_messages[chat_id]:
            logger.info("webhook_dedup_skip", chat_id=chat_id, message_id=message_id)
            return False
    else:
        _recent_messages[chat_id] = {}

    if message_id:
        _recent_messages[chat_id][message_id] = now

    # Cooldown: skip if we responded recently
    if chat_id in _chat_cooldowns:
        elapsed = now - _chat_cooldowns[chat_id]
        if elapsed < COOLDOWN_SECONDS:
            logger.info("webhook_cooldown_skip", chat_id=chat_id, elapsed=round(elapsed, 1))
            return False

    return True
""",
    """def _cooldown_bypass(content: str) -> bool:
    \"\"\"Не терять вопросы про цену/стекло/повреждения из-за 8с cooldown.\"\"\"
    t = (content or "").lower()
    if not t or len(t) < 3:
        return False
    if "?" in t or "？" in t:
        return True
    return bool(
        re.search(
            r"сколько|стоимост|стоит|цена|прайс|сумм|"
            r"стекл|переклей|трещин|разбит|"
            r"экран|дисплей|корпус",
            t,
        )
    )


def _should_process(chat_id: str, message_id: str, content: str = "") -> bool:
    \"\"\"Check dedup + cooldown (human takeover handled separately).\"\"\"
    now = time.time()

    # Dedup: skip if we've seen this message_id
    if chat_id in _recent_messages:
        _recent_messages[chat_id] = {
            mid: ts for mid, ts in _recent_messages[chat_id].items()
            if now - ts < DEDUP_WINDOW
        }
        if message_id and message_id in _recent_messages[chat_id]:
            logger.info("webhook_dedup_skip", chat_id=chat_id, message_id=message_id)
            return False
    else:
        _recent_messages[chat_id] = {}

    if message_id:
        _recent_messages[chat_id][message_id] = now

    # Cooldown: skip if we responded recently (но не режем цену/стекло/вопросы)
    if chat_id in _chat_cooldowns:
        elapsed = now - _chat_cooldowns[chat_id]
        if elapsed < COOLDOWN_SECONDS:
            if _cooldown_bypass(content):
                logger.info(
                    "webhook_cooldown_bypass",
                    chat_id=chat_id,
                    elapsed=round(elapsed, 1),
                )
            else:
                logger.info(
                    "webhook_cooldown_skip", chat_id=chat_id, elapsed=round(elapsed, 1)
                )
                return False

    return True
""",
    "webhook cooldown bypass",
)

# Update _should_process call sites to pass content
must_replace(
    WEBHOOK,
    """    # Anti-spam check (dedup + cooldown)
    if not _should_process(chat_id, message_id):
        return {"status": "ok", "note": "dedup or cooldown"}
""",
    """    # Anti-spam check (dedup + cooldown)
    if not _should_process(chat_id, message_id, content):
        return {"status": "ok", "note": "dedup or cooldown"}
""",
    "webhook should_process content arg",
)
must_replace(
    WEBHOOK,
    """            if not _should_process(chat_id, message_id):
                return {"status": "ok", "note": "continue cue dedup"}
""",
    """            if not _should_process(chat_id, message_id, content or ""):
                return {"status": "ok", "note": "continue cue dedup"}
""",
    "webhook continue cue should_process",
)
must_replace(
    WEBHOOK,
    """            if not _should_process(chat_id, message_id):
                return {"status": "ok", "note": "seller catalog dedup message_id"}
""",
    """            if not _should_process(chat_id, message_id, content or ""):
                return {"status": "ok", "note": "seller catalog dedup message_id"}
""",
    "webhook seller catalog should_process",
)

# --- llm_prompts ------------------------------------------------------------
must_replace(
    PROMPT,
    """- Замена заднего стекла: 3000-8000 ₽
""",
    """- Замена заднего стекла: по прайсу модели (ориентир с lcd-fix.ru), обычно 3500-8000 ₽
- Переклейка переднего стекла (замена стекла на дисплее): по прайсу модели с lcd-fix.ru; это НЕ замена модуля целиком
""",
    "prompt price list glass",
)

# Find perekley prompt section to reinforce
prompt_text = PROMPT.read_text(encoding="utf-8")
needle = "--- ЗАКАЗ ДИСПЛЕЯ ≠ ПЕРЕКЛЕЙКА ---"
if needle in prompt_text and "--- РАЗБИТО / ТРЕЩИНА / СТЕКЛО ---" not in prompt_text:
    insert = (
        "--- РАЗБИТО / ТРЕЩИНА / СТЕКЛО ---\n"
        "Если клиент пишет «разбила», «трещина на экране», «можно стекло поменять», "
        "«заменить стекло на корпусе» — НЕ молчи.\n"
        "• Трещина/стекло на ЭКРАНЕ = переклейка переднего стекла. Назови ориентир по модели "
        "(прайс lcd-fix.ru). Уточни: матрица живая (без пятен/полос, тач ок)? Разбито ли ещё что-то?\n"
        "• Стекло на КОРПУСЕ / заднее отдельно = замена заднего стекла, тоже с ориентиром по модели.\n"
        "• Если сам спросил «что именно разбито?» — на любой ответ клиента продолжай: цены + "
        "«рамка погнута или только стёкла?» + «разбито ли ещё что-то?»\n"
        "• Wi‑Fi после удара без осмотра не обещай исправить заменой корпуса.\n"
        "\n"
        + needle
    )
    PROMPT.write_text(prompt_text.replace(needle, insert, 1), encoding="utf-8")
    print("OK prompt damage section")
else:
    print("SKIP prompt damage section")

print("DONE patch_glass_damage_lcdfix")
