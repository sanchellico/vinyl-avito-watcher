#!/usr/bin/env python3
"""Fix: корпус + задняя крышка turnkey; intact display must not trigger display combo/catalog."""
from __future__ import annotations

import re
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")

faq = FAQ.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")


def must_replace(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"FAIL: {label}")
    return text.replace(old, new, 1)


# --- 1) Replace wants_housing_and_display_install with helpers + cover intent ---
faq = must_replace(
    faq,
    '''def wants_housing_and_display_install(
    message: str = "",
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент ставит корпус и дисплей за один визит — одна работа (ставка пустого корпуса)."""
    blob = _history_blob_user(history, message)
    title_l = _t(title or "")
    has_display = bool(re.search(r"дисплей|экран", blob))
    has_housing = bool(
        re.search(r"корпус", blob)
        or re.search(r"корпус", title_l)
    )
    if not (has_display and has_housing):
        return False
    # явный «оба / и то и то / ещё дисплей» или просто оба упоминания в смете
    if re.search(
        r"и\\s+(?:экран|дисплей)|и\\s+корпус|оба|заодно|"
        r"корпус\\s+и\\s+(?:экран|дисплей)|(?:экран|дисплей)\\s+и\\s+корпус|"
        r"ещ[её]\\s+(?:же\\s+)?(?:дисплей|экран)|вместе",
        blob,
    ):
        return True
    # оба фигурируют в переписке про установку
    return bool(
        re.search(r"установ|замен|поставить|работ", blob)
        and has_display
        and has_housing
    )
''',
    '''_DISPLAY_INTACT_RE = re.compile(
    r"(?:дисплей|экран).{0,40}(?:выжил|уцелел|цел(?:ый|ая|ое|ы|а)?\\b|не\\s+разбит|"
    r"не\\s+надо|не\\s+нуж|не\\s+менят|жив\\b)|"
    r"(?:выжил|уцелел|цел(?:ый|ая|ое)?\\b|не\\s+разбит|не\\s+надо|не\\s+нуж).{0,40}"
    r"(?:дисплей|экран)|"
    r"хорошо\\s+что\\s+(?:его|дисплей|экран)\\s+не\\s+надо|"
    r"дисплей\\s+у\\s+меня\\s+цел",
    re.IGNORECASE,
)


def display_declined_in_dialog(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент явно сказал, что дисплей целый / не нужен — не комбо корпус+экран."""
    blob = _history_blob_user(history, message)
    return bool(_DISPLAY_INTACT_RE.search(blob))


def wants_housing_and_display_install(
    message: str = "",
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент ставит корпус и дисплей за один визит — одна работа (ставка пустого корпуса)."""
    if display_declined_in_dialog(message, history):
        return False
    blob = _history_blob_user(history, message)
    title_l = _t(title or "")
    has_display = bool(re.search(r"дисплей|экран", blob))
    has_housing = bool(
        re.search(r"корпус", blob)
        or re.search(r"корпус", title_l)
    )
    if not (has_display and has_housing):
        return False
    if re.search(
        r"и\\s+(?:экран|дисплей)|и\\s+корпус|оба|заодно|"
        r"корпус\\s+и\\s+(?:экран|дисплей)|(?:экран|дисплей)\\s+и\\s+корпус|"
        r"ещ[её]\\s+(?:же\\s+)?(?:дисплей|экран)|вместе",
        blob,
    ):
        return True
    return bool(
        re.search(r"установ|замен|поставить|работ", blob)
        and has_display
        and has_housing
    )


_HOUSING_COVER_COMBO_RE = re.compile(
    r"корпус.{0,25}(?:и|,|/|\\+|плюс).{0,15}(?:задн\\w*\\s+)?(?:крышк|панел|стекл)|"
    r"(?:задн\\w*\\s+)?(?:крышк|панел).{0,25}(?:и|,|/|\\+|плюс).{0,15}корпус|"
    r"корпус\\s+и\\s+крышк|крышк\\s+и\\s+корпус|"
    r"рам[ауеы].{0,20}крышк|крышк.{0,20}рам[ауеы]",
    re.IGNORECASE,
)


def wants_housing_and_rear_cover_install(
    message: str = "",
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент меняет корпус (раму) и заднюю крышку/панель за один визит."""
    blob = _history_blob_user(history, message)
    msg = _t(message or "")
    if _HOUSING_COVER_COMBO_RE.search(msg) or _HOUSING_COVER_COMBO_RE.search(blob):
        return True
    has_housing = bool(
        re.search(r"корпус|рам[ауеы]\\b|средн\\w*\\s+част", blob)
        or re.search(r"корпус|рам", _t(title or ""))
    )
    has_cover = bool(
        re.search(r"задн\\w*\\s+(?:крышк|панел|стекл)|\\bкрышк", blob)
    )
    if not (has_housing and has_cover):
        return False
    if wants_housing_and_display_install(message, title, history):
        return False
    return bool(
        re.search(
            r"установ|замен|работ|скольк|итого|под\\s*ключ|вместе|обе|оба|"
            r"финальн|на\\s+круг",
            blob,
        )
    )
''',
    "wants_housing_and_display",
)

# --- 2) Price extraction: add cover ---
faq = must_replace(
    faq,
    '''def _extract_named_part_prices_from_history(
    history: Optional[List[Dict[str, Any]]] = None,
    message: str = "",
) -> Dict[str, int]:
    """Достаёт цены корпуса/дисплея из реплик клиента и бота."""
    out: Dict[str, int] = {}
    texts = []
    for m in history or []:
        texts.append(_t(m.get("content") or ""))
    texts.append(_t(message or ""))
    blob = "\\n".join(texts)
    # «корпус , 5100» / «5100 корпус» / «дисплей за 5900»
    for kind, pat in (
        (
            "housing",
            r"(?:корпус\\w*.{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*корпус)",
        ),
        (
            "display",
            r"(?:дисплей\\w*|экран\\w*).{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*(?:дисплей|экран)|"
            r"который\\s+за\\s+(\\d[\\d\\s]{2,6})",
        ),
    ):
''',
    '''def _extract_named_part_prices_from_history(
    history: Optional[List[Dict[str, Any]]] = None,
    message: str = "",
) -> Dict[str, int]:
    """Достаёт цены корпуса/дисплея/крышки из реплик клиента и бота."""
    out: Dict[str, int] = {}
    texts = []
    for m in history or []:
        texts.append(_t(m.get("content") or ""))
    texts.append(_t(message or ""))
    blob = "\\n".join(texts)
    # «корпус , 5100» / «дисплей за 5900» / «крышка — 6400»
    for kind, pat in (
        (
            "housing",
            r"(?:корпус\\w*.{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*корпус)",
        ),
        (
            "display",
            r"(?:дисплей\\w*|экран\\w*).{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*(?:дисплей|экран)|"
            r"который\\s+за\\s+(\\d[\\d\\s]{2,6})",
        ),
        (
            "cover",
            r"(?:задн\\w*\\s+)?(?:крышк\\w*|панел\\w*).{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*(?:задн\\w*\\s+)?(?:крышк|панел)",
        ),
    ):
''',
    "extract prices",
)

# --- 3) Insert new functions after answer_housing_display_combo_install ---
ANCHOR = (
    '        f"обеих запчастей. {INSTALL_ON_SITE_FINAL_ASK}"\n'
    "    )\n"
)
# Find the LAST occurrence inside answer_housing_display_combo (the final return)
pos = faq.find("def answer_housing_display_combo_install")
if pos < 0:
    raise SystemExit("FAIL: combo fn missing")
pos2 = faq.find(ANCHOR, pos)
if pos2 < 0:
    raise SystemExit("FAIL: combo fn end anchor missing")
insert_at = pos2 + len(ANCHOR)

COMBO_FNS = '''

def answer_housing_rear_cover_combo_install(
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Корпус (рама) + задняя крышка: одна работа + обе запчасти. Не корпус+дисплей."""
    if not wants_housing_and_rear_cover_install(message, title, history):
        return None
    if wants_housing_and_display_install(message, title, history):
        return None
    msg = _t(message)
    if not (
        re.search(
            r"скольк|итого|получается|на\\s+круг|под\\s*ключ|за\\s+\\d|₽|руб|"
            r"корпус\\s+и|крышк\\s+и|оба|обе|работ|установ|постав|финальн|"
            r"вместе\\s+с\\s+работ|5000|пять\\s*тысяч",
            msg,
        )
        or INSTALL_TOTAL_CONFIRM_RE.search(msg)
        or BARGAIN_RE.search(msg)
        or _HOUSING_COVER_COMBO_RE.search(msg)
    ):
        if not re.search(r"постав|установ|замен|крышк|корпус|панел", msg):
            return None

    prices = _extract_named_part_prices_from_history(history, message)
    housing = prices.get("housing")
    cover = prices.get("cover")
    if housing is None and re.search(r"корпус|рам", _t(title or "")):
        housing = _listing_part_price(price, title, description)
    labor = _housing_display_combo_labor(message, title, description, history)
    labor_note = (
        "одной суммой за визит за корпус и заднюю крышку, "
        "не две отдельные работы"
    )
    if housing is not None and cover is not None:
        total = housing + cover + labor
        return (
            f"Если ставим корпус и заднюю крышку за один визит — работа одна, "
            f"{_format_rub(labor)} ({labor_note}): "
            f"корпус {_format_rub(housing)} + крышка {_format_rub(cover)} "
            f"+ работа {_format_rub(labor)} = {_format_rub(total)}. "
            f"Дисплей в эту смету не входит. {INSTALL_ON_SITE_FINAL_ASK}"
        )
    known = []
    if housing is not None:
        known.append(f"корпус {_format_rub(housing)}")
    if cover is not None:
        known.append(f"крышка {_format_rub(cover)}")
    known_s = f" ({', '.join(known)})" if known else ""
    return (
        f"Если ставим корпус и заднюю крышку за один визит — работа одна, "
        f"{_format_rub(labor)} ({labor_note}), плюс стоимость обеих запчастей"
        f"{known_s}. Дисплей в эту смету не входит. {INSTALL_ON_SITE_FINAL_ASK}"
    )


def answer_display_intact_aside(
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """«Дисплей выжил / целый» на фоне корпуса/крышки — не каталог дисплеев."""
    msg = message or ""
    t = _t(msg)
    if not t or not _DISPLAY_INTACT_RE.search(t):
        return None
    blob = _history_blob_user(history, msg)
    housing_cover_ctx = bool(
        re.search(r"корпус|крышк|панел|рам[ауеы]|задн", blob)
        or re.search(r"корпус|рам|крышк", _t(title or ""))
    )
    if not housing_cover_ctx:
        return None
    combo = answer_housing_rear_cover_combo_install(
        message="корпус и крышка сколько с работой",
        title=title,
        description=description,
        price=price,
        history=history,
    )
    if combo:
        return f"Хорошо, что дисплей целый — его не считаем. {combo}"
    return (
        "Хорошо, что дисплей целый. Тогда ориентир — замена корпуса и задней крышки: "
        "работа одна (обычно 5 000 ₽ за визит) плюс стоимость обеих запчастей. "
        "Напишите «корпус и крышка» — посчитаю под ключ по лотам из каталога."
    )

'''

if "def answer_housing_rear_cover_combo_install" not in faq:
    faq = faq[:insert_at] + COMBO_FNS + faq[insert_at:]
    print("OK inserted cover combo fns")
else:
    print("OK cover combo fns already present")

# --- 4) answer_install_pricing ---
faq = must_replace(
    faq,
    '''    if wants_housing_and_display_install(message, title, history):
        combo = answer_housing_display_combo_install(
            message, title, description, price, history
        )
        if combo:
            return combo
        labor = _housing_display_combo_labor(message, title, description, history)
        return (
            f"Если ставите корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} (как за пустой корпус, не две работы по 3000), "
            f"плюс стоимость обеих запчастей.{note}"
        )
''',
    '''    if wants_housing_and_rear_cover_install(message, title, history):
        cover_combo = answer_housing_rear_cover_combo_install(
            message, title, description, price, history
        )
        if cover_combo:
            return cover_combo
    if wants_housing_and_display_install(message, title, history):
        combo = answer_housing_display_combo_install(
            message, title, description, price, history
        )
        if combo:
            return combo
        labor = _housing_display_combo_labor(message, title, description, history)
        return (
            f"Если ставите корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} (как за пустой корпус, не две работы по 3000), "
            f"плюс стоимость обеих запчастей.{note}"
        )
''',
    "install_pricing combo",
)

# --- 5) answer_install_total_followup ---
faq = must_replace(
    faq,
    '''    combo = answer_housing_display_combo_install(
        message, title, description, price, history
    )
    if combo and (
        wants_housing_and_display_install(message, title, history)
        and re.search(
            r"и\\s+(?:экран|дисплей)|корпус\\s+и|оба|ещ[её]\\s+(?:же\\s+)?(?:дисплей|экран)|"
            r"8100|12000|итого|получается|за\\s+\\d",
            msg,
        )
    ):
        return combo
''',
    '''    cover_combo = answer_housing_rear_cover_combo_install(
        message, title, description, price, history
    )
    if cover_combo:
        return cover_combo

    combo = answer_housing_display_combo_install(
        message, title, description, price, history
    )
    if combo and (
        wants_housing_and_display_install(message, title, history)
        and re.search(
            r"и\\s+(?:экран|дисплей)|корпус\\s+и|оба|ещ[её]\\s+(?:же\\s+)?(?:дисплей|экран)|"
            r"8100|12000|итого|получается|за\\s+\\d",
            msg,
        )
    ):
        return combo
''',
    "total_followup",
)

# --- 6) rear glass yields ---
faq = must_replace(
    faq,
    '''def answer_rear_glass_service_quote(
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
''',
    '''def answer_rear_glass_service_quote(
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
    if wants_housing_and_rear_cover_install(msg, title, history):
        return None
    if not is_rear_glass_service_price_question(msg):
        # без явной цены — не перехватываем «оригинал будет?» (chinese-vs)
        return None
''',
    "rear glass yield",
)

# --- 7) is_display_stock_request ---
faq = must_replace(
    faq,
    '''def is_display_stock_request(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Запрос экрана/дисплея на модель — в т.ч. «дисплей на него» с моделью из лота."""
    msg = message or ""
    t = _t(msg)
    if not t or not _DISPLAY_STOCK_PART_RE.search(t):
        return False
    if _DISPLAY_NOT_MODULE_RE.search(t):
        return False
''',
    '''def is_display_stock_request(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Запрос экрана/дисплея на модель — в т.ч. «дисплей на него» с моделью из лота."""
    msg = message or ""
    t = _t(msg)
    if not t or not _DISPLAY_STOCK_PART_RE.search(t):
        return False
    if _DISPLAY_INTACT_RE.search(t):
        return False
    if _DISPLAY_NOT_MODULE_RE.search(t):
        return False
''',
    "display stock intact",
)

FAQ.write_text(faq, encoding="utf-8")
print("OK faq_rules.py written")

# --- conversation_service ---
if "answer_housing_rear_cover_combo_install" not in cs.split("from app.services.faq_rules import")[1][:2500]:
    cs = must_replace(
        cs,
        "answer_housing_display_combo_install,",
        "answer_housing_display_combo_install,\n    answer_housing_rear_cover_combo_install,\n    answer_display_intact_aside,",
        "cs import",
    )

cs = must_replace(
    cs,
    '''        # --- Заднее стекло/крышка: lcd-fix + дожим к корпусу + каталог ---
        rear_svc = answer_rear_glass_service_quote(
            current_message, title=title, history=history
        )
''',
    '''        # --- Дисплей целый на фоне корпуса/крышки — не каталог дисплеев ---
        intact = answer_display_intact_aside(
            current_message,
            title=title,
            description=description,
            price=price,
            history=history,
        )
        if intact:
            return {"text": f"{greeting_prefix}{intact}"}

        cover_combo_early = answer_housing_rear_cover_combo_install(
            current_message,
            title=title,
            description=description,
            price=price,
            history=history,
        )
        if cover_combo_early:
            return {"text": f"{greeting_prefix}{cover_combo_early}"}

        # --- Заднее стекло/крышка: lcd-fix + дожим к корпусу + каталог ---
        rear_svc = answer_rear_glass_service_quote(
            current_message, title=title, history=history
        )
''',
    "cs early intact/cover",
)

cs = must_replace(
    cs,
    '''            combo_install = answer_housing_display_combo_install(
                current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            if combo_install:
                return {"text": f"{greeting_prefix}{combo_install}"}
''',
    '''            cover_combo_install = answer_housing_rear_cover_combo_install(
                current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            if cover_combo_install:
                return {"text": f"{greeting_prefix}{cover_combo_install}"}

            combo_install = answer_housing_display_combo_install(
                current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            if combo_install:
                return {"text": f"{greeting_prefix}{combo_install}"}
''',
    "cs mid cover combo",
)

CS.write_text(cs, encoding="utf-8")
print("OK conversation_service.py written")

prompt = PROMPT.read_text(encoding="utf-8")
needle = "--- КОРПУС + ДИСПЛЕЙ ЗА ОДИН ВИЗИТ ---"
if needle in prompt and "КОРПУС + ЗАДНЯЯ КРЫШКА ЗА ОДИН ВИЗИТ" not in prompt:
    block = (
        "--- КОРПУС + ЗАДНЯЯ КРЫШКА ЗА ОДИН ВИЗИТ ---\n"
        "Если клиент хочет корпус (раму) И заднюю крышку/панель (не дисплей):\n"
        "- Это НЕ «корпус + дисплей».\n"
        "- Если дисплей «выжил / целый / не надо» — не предлагай дисплей и не кидай каталог дисплеев.\n"
        "- Работа одна за визит (обычно 5000 ₽; на iPhone 12 / 12 Pro Max — 4000 ₽) плюс обе запчасти.\n"
        "- Назови ориентир под ключ: корпус + крышка + работа. Не путай с одиночным прайсом «заднее стекло».\n\n"
    )
    PROMPT.write_text(prompt.replace(needle, block + needle, 1), encoding="utf-8")
    print("OK llm_prompts.py")
else:
    print("WARN prompt skip")
