#!/usr/bin/env python3
"""Empty housing: 2–3h why expensive; assembled = top option (time+cost+quality)."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: count={text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# --- Duration: empty / assembled housing ------------------------------------
must_replace(
    FAQ,
    '''FRONT_GLASS_DURATION_REPLY = (
    "Переклейка переднего стекла обычно занимает около 4 часов."
)

_REAR_GLASS_DURATION_PART_RE = re.compile(
''',
    '''FRONT_GLASS_DURATION_REPLY = (
    "Переклейка переднего стекла обычно занимает около 4 часов."
)

EMPTY_HOUSING_DURATION_REPLY = (
    "Установка пустого корпуса обычно занимает 2–3 часа: нужно аккуратно "
    "перенести и поставить все мелочи, учесть особенности конструкции и сделать "
    "устройство надёжным, безопасным и герметичным — поэтому работа и стоит дороже."
)

ASSEMBLED_HOUSING_DURATION_REPLY = (
    "Корпус в сборе со всей внутрянкой ставится заметно быстрее — обычно как "
    "модульный ремонт, порядка 30–40 минут: внутренняя начинка уже на месте."
)

_EMPTY_HOUSING_DURATION_PART_RE = re.compile(
    r"пуст\\w*\\s+корпус|корпус\\w*\\s+пуст|"
    r"пуст\\w*\\s+рамк|рамк\\w*\\s+пуст|"
    r"empty\\s*(?:frame|body|housing)",
    re.IGNORECASE,
)

_ASSEMBLED_HOUSING_DURATION_PART_RE = re.compile(
    r"корпус\\w*\\s+в\\s+сборе|в\\s+сборе\\w*\\s+корпус|"
    r"со\\s+(?:всей\\s+)?внутрянк|со\\s+всеми\\s+шлейф",
    re.IGNORECASE,
)

_REAR_GLASS_DURATION_PART_RE = re.compile(
''',
    "faq empty/assembled duration consts",
)

must_replace(
    FAQ,
    '''    t = _t(message)
    if _REAR_GLASS_DURATION_PART_RE.search(t):
        return REAR_GLASS_DURATION_REPLY
    if _FRONT_GLASS_DURATION_PART_RE.search(t):
        return FRONT_GLASS_DURATION_REPLY
    return REPAIR_DURATION_REPLY
''',
    '''    t = _t(message)
    if _REAR_GLASS_DURATION_PART_RE.search(t):
        return REAR_GLASS_DURATION_REPLY
    if _FRONT_GLASS_DURATION_PART_RE.search(t):
        return FRONT_GLASS_DURATION_REPLY
    if _EMPTY_HOUSING_DURATION_PART_RE.search(t):
        return EMPTY_HOUSING_DURATION_REPLY
    if _ASSEMBLED_HOUSING_DURATION_PART_RE.search(t):
        return ASSEMBLED_HOUSING_DURATION_REPLY
    return REPAIR_DURATION_REPLY
''',
    "faq duration empty/assembled branch",
)

# --- Explain empty vs assembled (why expensive / top option) ----------------
must_replace(
    FAQ,
    '''def _is_empty_body_listing(title: str, description: str = "") -> bool:
    if not _is_body_part_listing(title, description):
        return False
    text = _listing_text(title, description)
    return bool(EMPTY_BODY_RE.search(text))
''',
    '''EMPTY_VS_ASSEMBLED_HOUSING_EXPLAIN = (
    "Пустой корпус ставить дольше и сложнее: работа обычно 2–3 часа — нужно "
    "качественно установить все мелочи, учесть особенности конструкции и сделать "
    "устройство надёжным, безопасным и герметичным, поэтому работа и стоит дороже "
    "(от 5000 ₽ плюс запчасть). "
    "Если выбрать корпус в сборе со всей внутрянкой — это самый топовый вариант: "
    "исполнение внутренних компонентов сохранилось в исходном качестве, а время и "
    "стоимость установки максимально сократятся (работа обычно 2000–3000 ₽ плюс запчасть)."
)

_EMPTY_VS_ASSEMBLED_Q_RE = re.compile(
    r"пуст\\w*.{0,40}(?:корпус|рамк)|(?:корпус|рамк)\\w*.{0,40}пуст|"
    r"(?:в\\s+сборе|внутрянк|шлейф).{0,40}(?:пуст|корпус)|"
    r"(?:пуст|корпус).{0,40}(?:в\\s+сборе|внутрянк)|"
    r"почему.{0,30}(?:дорож|5000|пять\\s*тысяч)|"
    r"(?:чем|в\\s+ч[её]м).{0,30}(?:отлича|разниц).{0,40}(?:пуст|сборе)|"
    r"(?:лучше|стоит\\s+ли).{0,30}(?:пуст|в\\s+сборе)|"
    r"топ\\w*\\s+вариант|самый\\s+(?:лучш|топ)",
    re.IGNORECASE,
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
    listing_empty = _is_empty_body_listing(title, description)
    why_expensive = bool(
        listing_empty
        and re.search(
            r"почему.{0,25}(?:дорож|долго|сложн|5000|пять)|"
            r"зачем.{0,20}(?:дорож|так\\s+долго)|"
            r"чем.{0,20}(?:сложн|отлича)|разниц",
            t,
        )
    )
    if not asked and not why_expensive:
        return None
    return EMPTY_VS_ASSEMBLED_HOUSING_EXPLAIN


def _is_empty_body_listing(title: str, description: str = "") -> bool:
    if not _is_body_part_listing(title, description):
        return False
    text = _listing_text(title, description)
    return bool(EMPTY_BODY_RE.search(text))
''',
    "faq empty vs assembled explain",
)

# Enrich install pricing copy for empty body
must_replace(
    FAQ,
    '''    if _is_empty_body_listing(title, description):
        total_hint = ""
        if part_price is not None:
            total_hint = f" Итого ориентир — от {_format_rub(5000 + part_price)}."
        return (
            "Цена в объявлении — только за запчасть, без работы."
            f"{part_suffix}"
            " Пустой корпус ставим от 5000 ₽ за работу плюс стоимость детали."
            f"{total_hint}"
            " Лучше рассмотреть корпус в сборе со всеми шлейфами — "
            "установка тогда 2000–3000 ₽ плюс запчасть."
        )
''',
    '''    if _is_empty_body_listing(title, description):
        total_hint = ""
        if part_price is not None:
            total_hint = f" Итого ориентир — от {_format_rub(5000 + part_price)}."
        return (
            "Цена в объявлении — только за запчасть, без работы."
            f"{part_suffix}"
            " Пустой корпус: работа от 5000 ₽ плюс деталь — установка обычно "
            "2–3 часа: нужно качественно поставить все мелочи, учесть конструкцию "
            "и сделать устройство надёжным, безопасным и герметичным, поэтому "
            "работа дороже."
            f"{total_hint}"
            " Самый топовый вариант — корпус в сборе со всей внутрянкой: "
            "внутренние компоненты в исходном качестве, а время и стоимость "
            "установки максимально сократятся (работа обычно 2000–3000 ₽ плюс запчасть)."
        )
''',
    "faq empty install pricing copy",
)

must_replace(
    FAQ,
    '''    if _is_assembled_body_listing(title, description):
        return (
            "Цена в объявлении — только за запчасть, не «под ключ»."
            f"{part_suffix}"
            f" Корпус в сборе: работа {_format_rub(labor)} плюс стоимость запчасти."
        )
''',
    '''    if _is_assembled_body_listing(title, description):
        return (
            "Цена в объявлении — только за запчасть, не «под ключ»."
            f"{part_suffix}"
            f" Корпус в сборе со всей внутрянкой — самый удобный вариант: "
            f"работа {_format_rub(labor)} плюс стоимость запчасти, установка "
            "заметно быстрее, чем у пустого корпуса, а внутренняя начинка "
            "сохранилась в исходном качестве."
        )
''',
    "faq assembled install pricing copy",
)

# Wire in conversation_service — import + early check near duration/housing
must_replace(
    CONV,
    """    answer_chinese_vs_original_rear_glass,
    bot_asked_damage_clarify,
""",
    """    answer_chinese_vs_original_rear_glass,
    answer_empty_vs_assembled_housing,
    bot_asked_damage_clarify,
""",
    "conv import empty vs assembled",
)

must_replace(
    CONV,
    """        # --- Длительность замены стекла / модульного ремонта (до прайса/сравнений) ---
        duration_early = answer_repair_duration_question(current_message)
        if duration_early:
            return {"text": f"{greeting_prefix}{duration_early}"}

        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
""",
    """        # --- Длительность замены стекла / модульного ремонта (до прайса/сравнений) ---
        duration_early = answer_repair_duration_question(current_message)
        if duration_early:
            return {"text": f"{greeting_prefix}{duration_early}"}

        # --- Пустой корпус vs в сборе (почему дороже / топовый вариант) ---
        empty_vs = answer_empty_vs_assembled_housing(
            current_message, title=title, description=description
        )
        if empty_vs:
            return {"text": f"{greeting_prefix}{empty_vs}"}

        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
""",
    "conv wire empty vs assembled",
)

# Prompt
must_replace(
    PROMPT,
    """--- КОРПУС / ЗАДНЯЯ КРЫШКА: ПУСТОЙ vs В СБОРЕ ---
КРИТИЧЕСКИ ВАЖНО: цена в объявлении Avito — это цена ТОЛЬКО запчасти. Никогда не называй её «всё вместе с работой» или «под ключ».
Если в названии или описании объявления есть «пустой», «пустая», «пустое» (пустой корпус, пустая рамка):
- установка — от 5000 ₽ за работу ПЛЮС стоимость запчасти из объявления;
- НИКОГДА не говори, что 2000 ₽ (или другая цена объявления) — это запчасть и работа вместе;
- рекомендуй корпус «в сборе» со шлейфами — установка тогда 2000–3000 ₽ плюс запчасть.
Если в объявлении «в сборе» / «корпус в сборе»:
- работа (стандарт, без торга): iPhone 11–12 — 3000 ₽; 13–15 — 3000 ₽; 16 Pro/Pro Max — 4000 ₽;
- плюс стоимость запчасти из объявления.
- снижение работы (11–12 до 2000 ₽; 16 Pro до 3500 ₽) — ТОЛЬКО если клиент сам торгуется, не предлагай заранее.
""",
    """--- КОРПУС / ЗАДНЯЯ КРЫШКА: ПУСТОЙ vs В СБОРЕ ---
КРИТИЧЕСКИ ВАЖНО: цена в объявлении Avito — это цена ТОЛЬКО запчасти. Никогда не называй её «всё вместе с работой» или «под ключ».
Если в названии или описании объявления есть «пустой», «пустая», «пустое» (пустой корпус, пустая рамка):
- установка — от 5000 ₽ за работу ПЛЮС стоимость запчасти из объявления;
- работа по пустому корпусу обычно 2–3 часа: нужно качественно установить все мелочи, учесть особенности конструкции и сделать устройство надёжным, безопасным и герметичным — поэтому работа дороже;
- НИКОГДА не говори, что 2000 ₽ (или другая цена объявления) — это запчасть и работа вместе;
- рекомендуй корпус «в сборе» со всей внутрянкой / шлейфами — это самый топовый вариант: внутренние компоненты в исходном качестве, время и стоимость установки максимально сократятся (работа обычно 2000–3000 ₽ плюс запчасть).
Если в объявлении «в сборе» / «корпус в сборе»:
- работа (стандарт, без торга): iPhone 11–12 — 3000 ₽; 13–15 — 3000 ₽; 16 Pro/Pro Max — 4000 ₽;
- плюс стоимость запчасти из объявления;
- подчеркни: внутрянка сохранилась в исходном качестве, установка быстрее, чем у пустого корпуса;
- снижение работы (11–12 до 2000 ₽; 16 Pro до 3500 ₽) — ТОЛЬКО если клиент сам торгуется, не предлагай заранее.
На «сколько по времени пустой корпус?» — 2–3 часа (+ почему дороже). На «корпус в сборе по времени?» — порядка 30–40 минут.
""",
    "prompt empty vs assembled",
)

# Also update ВРЕМЯ РЕМОНТА section briefly
must_replace(
    PROMPT,
    """--- ВРЕМЯ РЕМОНТА ---
Вопрос: Сколько по времени займёт ремонт?
Ответ: В среднем любой модульный ремонт занимает около 30-40 минут.

КРИТИЧЕСКИ: Если клиент спрашивает СКОЛЬКО ПО ВРЕМЕНИ / как долго займёт работа — ответь ТОЛЬКО длительностью (около 30–40 минут для модульного ремонта). НЕ повторяй стоимость замены, варианты бюджета, eSIM и советы из предыдущих сообщений.
""",
    """--- ВРЕМЯ РЕМОНТА ---
Вопрос: Сколько по времени займёт ремонт?
Ответ: В среднем любой модульный ремонт занимает около 30-40 минут.
Исключения: пустой корпус — обычно 2–3 часа; корпус в сборе — быстрее, ~30–40 минут; переклейка переднего стекла — ~4 часа; заднее стекло на корпусе — от 4 часов до суток.

КРИТИЧЕСКИ: Если клиент спрашивает СКОЛЬКО ПО ВРЕМЕНИ / как долго займёт работа — ответь длительностью по типу работ выше. НЕ повторяй стоимость замены, варианты бюджета, eSIM и советы из предыдущих сообщений.
""",
    "prompt repair duration exceptions",
)

print("DONE")
