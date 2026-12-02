#!/usr/bin/env python3
"""Housing+display combo labor = empty-housing rate (5000; 12 / 12 Pro Max → 4000)."""
from pathlib import Path
import py_compile

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


must_replace(
    FAQ,
    '''def answer_housing_display_combo_install(
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Корпус + дисплей за визит: одна работа 3000 ₽ + обе запчасти."""
    if not wants_housing_and_display_install(message, title, history):
        return None
    msg = _t(message)
    # Только когда спрашивают про деньги / итог / «и экран и корпус»
    if not (
        re.search(
            r"скольк|итого|получается|на\\s+круг|за\\s+\\d|₽|руб|"
            r"и\\s+(?:экран|дисплей)|корпус\\s+и|оба|работ|установ|постав",
            msg,
        )
        or INSTALL_TOTAL_CONFIRM_RE.search(msg)
        or BARGAIN_RE.search(msg)
    ):
        # «поставить можно?» при уже известном комбо — тоже кратко
        if not re.search(r"постав|установ|замен", msg):
            return None

    prices = _extract_named_part_prices_from_history(history, message)
    housing = prices.get("housing")
    display = prices.get("display")
    # цена корпуса из текущего лота, если не назвали
    if housing is None:
        if re.search(r"корпус", _t(title or "")):
            housing = _listing_part_price(price, title, description)
    labor = 3000
    if housing is not None and display is not None:
        total = housing + display + labor
        return (
            f"Если ставим корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} (не два раза), плюс обе запчасти: "
            f"корпус {_format_rub(housing)} + дисплей {_format_rub(display)} "
            f"+ работа {_format_rub(labor)} = {_format_rub(total)}. "
            f"{INSTALL_ON_SITE_FINAL_ASK}"
        )
    if housing is not None or display is not None:
        known = []
        if housing is not None:
            known.append(f"корпус {_format_rub(housing)}")
        if display is not None:
            known.append(f"дисплей {_format_rub(display)}")
        return (
            "Если ставим корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} (не дважды), плюс стоимость обеих запчастей"
            + (f" ({', '.join(known)})" if known else "")
            + f". {INSTALL_ON_SITE_FINAL_ASK}"
        )
    return (
        "Если ставим корпус и дисплей за один визит — работа одна, "
        f"{_format_rub(labor)} (не оплачивается дважды), плюс стоимость "
        f"обеих запчастей. {INSTALL_ON_SITE_FINAL_ASK}"
    )
''',
    '''def _is_iphone_12_or_12_pro_max(*texts: str) -> bool:
    """iPhone 12 (любой вариант линейки) или явно 12 Pro Max — для комбо-работы 4000."""
    for text in texts:
        if not text:
            continue
        t = _t(text)
        # 12 Pro Max отдельно и вся 12-я линейка
        if re.search(
            r"\\b(?:iphone\\s*)?12\\s*pro\\s*max\\b|\\b12\\s*про\\s*макс\\b",
            t,
        ):
            return True
        if re.search(r"\\b(?:iphone\\s*)?12\\b", t) and not re.search(
            r"\\b(?:iphone\\s*)?1[3-9]\\b",
            t,
        ):
            # «12» / «12 pro» / «12 mini» — да; не путать с 12 из «112»
            return True
    return False


def _housing_display_combo_labor(
    message: str = "",
    title: str = "",
    description: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> int:
    """Работа при установке корпуса+дисплея = ставка пустого корпуса.

    Как правило 5000 ₽; для iPhone 12 / 12 Pro Max — 4000 ₽.
    Одна сумма за визит (не 3000+3000).
    """
    hist_texts = [m.get("content") or "" for m in (history or [])]
    if _is_iphone_12_or_12_pro_max(message, title, description, *hist_texts):
        return 4000
    return 5000


def answer_housing_display_combo_install(
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Корпус + дисплей: одна работа по ставке пустого корпуса + обе запчасти."""
    if not wants_housing_and_display_install(message, title, history):
        return None
    msg = _t(message)
    # Только когда спрашивают про деньги / итог / «и экран и корпус»
    if not (
        re.search(
            r"скольк|итого|получается|на\\s+круг|за\\s+\\d|₽|руб|"
            r"и\\s+(?:экран|дисплей)|корпус\\s+и|оба|работ|установ|постав",
            msg,
        )
        or INSTALL_TOTAL_CONFIRM_RE.search(msg)
        or BARGAIN_RE.search(msg)
    ):
        # «поставить можно?» при уже известном комбо — тоже кратко
        if not re.search(r"постав|установ|замен", msg):
            return None

    prices = _extract_named_part_prices_from_history(history, message)
    housing = prices.get("housing")
    display = prices.get("display")
    # цена корпуса из текущего лота, если не назвали
    if housing is None:
        if re.search(r"корпус", _t(title or "")):
            housing = _listing_part_price(price, title, description)
    labor = _housing_display_combo_labor(message, title, description, history)
    labor_note = (
        "как за установку пустого корпуса — одной суммой за визит, "
        "не две работы по 3000"
    )
    if housing is not None and display is not None:
        total = housing + display + labor
        return (
            f"Если ставим корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} ({labor_note}): "
            f"корпус {_format_rub(housing)} + дисплей {_format_rub(display)} "
            f"+ работа {_format_rub(labor)} = {_format_rub(total)}. "
            f"{INSTALL_ON_SITE_FINAL_ASK}"
        )
    if housing is not None or display is not None:
        known = []
        if housing is not None:
            known.append(f"корпус {_format_rub(housing)}")
        if display is not None:
            known.append(f"дисплей {_format_rub(display)}")
        return (
            "Если ставим корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} ({labor_note}), плюс стоимость обеих запчастей"
            + (f" ({', '.join(known)})" if known else "")
            + f". {INSTALL_ON_SITE_FINAL_ASK}"
        )
    return (
        "Если ставим корпус и дисплей за один визит — работа одна, "
        f"{_format_rub(labor)} ({labor_note}), плюс стоимость "
        f"обеих запчастей. {INSTALL_ON_SITE_FINAL_ASK}"
    )
''',
    "combo_labor",
)


must_replace(
    FAQ,
    '''    if wants_housing_and_display_install(message, title, history):
        combo = answer_housing_display_combo_install(
            message, title, description, price, history
        )
        if combo:
            return combo
        return (
            f"Стоимость замены — 3000 ₽ плюс стоимость запчастей.{note}"
            " Если ставите корпус и дисплей за один визит — работа одна "
            "(3000 ₽), не дважды, плюс обе детали."
        )
''',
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
    "install_pricing_fallback",
)


must_replace(
    FAQ,
    '''    """Клиент ставит корпус и дисплей за один визит — работа одна, не 2×3000."""
''',
    '''    """Клиент ставит корпус и дисплей за один визит — одна работа (ставка пустого корпуса)."""
''',
    "wants_doc",
)


must_replace(
    PROMPT,
    '''--- КОРПУС + ДИСПЛЕЙ ЗА ОДИН ВИЗИТ ---
Если клиент ставит и корпус, и дисплей (экран) за один визит — работа ОДНА: 3000 ₽ (не 3000+3000).
Итого = цена корпуса + цена дисплея + 3000 ₽ работы. Не удваивай работу.
''',
    '''--- КОРПУС + ДИСПЛЕЙ ЗА ОДИН ВИЗИТ ---
Если клиент спрашивает, сколько стоит установить и корпус, и дисплей (экран) за один визит —
работа ОДНА, по ставке замены пустого корпуса (это примерно вдвое дороже обычной модульной 3000):
как правило 5000 ₽; для iPhone 12 и 12 Pro Max — 4000 ₽.
Итого = цена корпуса + цена дисплея + эта работа. НЕ бери 3000+3000 и НЕ оставляй просто 3000.
''',
    "prompt_combo",
)

for p in (FAQ, PROMPT):
    py_compile.compile(str(p), doraise=True)
    print(f"COMPILE_OK {p.name}")
