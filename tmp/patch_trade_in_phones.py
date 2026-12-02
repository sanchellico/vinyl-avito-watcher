#!/usr/bin/env python3
"""Trade-in on phone listings — allow with Apple appraisal ask (not blanket exchange refuse)."""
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


must_replace(
    FAQ,
    '''def is_phone_listing(category: str = "", title: str = "") -> bool:
    """True for whole devices (iPhone/смартфон), not spare parts.

    Avito sheet «Телефоны» often contains parts — never trust category alone.
    Whole phones look like «iPhone 13 Pro, 128 ГБ, SIM + eSIM».
    """
''',
    '''TRADE_IN_REPLY = (
    "В некоторых случаях бывает возможно, если речь идёт о технике Apple — "
    "можем рассмотреть варианты обмена как с нашей доплатой, так и с вашей. "
    "А чтобы оценить примерную стоимость именно вашего аппарата, напишите, "
    "пожалуйста, его модель, память и какое состояние более детально — "
    "и мы попробуем сообщить вам такую возможность и предполагаемую сумму "
    "доплаты в ближайшее время."
)

_TRADE_IN_Q_RE = re.compile(
    r"trade\\s*-?\\s*in|tradein|"
    r"трейд\\s*-?\\s*ин|трейдин|"
    r"обменя\\w*.{0,30}(?:ваш|свой|телефон|айфон|iphone|аппарат)|"
    r"обмен\\w*.{0,40}(?:ваш|свой|телефон|айфон|iphone|аппарат|доплат)|"
    r"(?:ваш|свой)\\w*.{0,30}(?:обмен|сдат|зачёт|зачет)|"
    r"сдат\\w*.{0,30}(?:старый|свой|телефон|айфон|iphone)|"
    r"зачёт\\w*|зачет\\w*|"
    r"в\\s+трейд|по\\s+трейд|"
    r"в\\s+сч[её]т\\s+(?:покупк|этого|телефона)|"
    r"доплат\\w*.{0,25}обмен",
    re.IGNORECASE,
)


def is_trade_in_question(message: str) -> bool:
    return bool(_TRADE_IN_Q_RE.search(_t(message or "")))


def answer_trade_in_question(
    message: str,
    title: str = "",
    category: str = "",
) -> Optional[str]:
    """Trade-in / обмен своего Apple на лоте целого телефона."""
    if not is_trade_in_question(message):
        return None
    if not is_phone_listing(category, title):
        return None
    return TRADE_IN_REPLY


def is_phone_listing(category: str = "", title: str = "") -> bool:
    """True for whole devices (iPhone/смартфон), not spare parts.

    Avito sheet «Телефоны» often contains parts — never trust category alone.
    Whole phones look like «iPhone 13 Pro, 128 ГБ, SIM + eSIM».
    """
''',
    "faq trade-in helpers",
)

# try_faq: trade-in before generic «обмен не интересен»
must_replace(
    FAQ,
    '''    face_id_part = answer_face_id_part_question(message, title, description)
    if face_id_part:
        return face_id_part

    rules: List[tuple] = [
''',
    '''    face_id_part = answer_face_id_part_question(message, title, description)
    if face_id_part:
        return face_id_part

    trade_in = answer_trade_in_question(message, title=title, category="")
    if trade_in:
        return trade_in

    rules: List[tuple] = [
''',
    "faq try_faq wire trade-in",
)
must_replace(
    CONV,
    """    answer_pickup_item_price,
""",
    """    answer_pickup_item_price,
    answer_trade_in_question,
""",
    "conv import trade-in",
)

# Wire early — after off-platform / before install; near pickup_price is good
# Prefer before generic exchange / early in seller_handoff-safe block
must_replace(
    CONV,
            """            # --- Цена товара при самовывозе (телефоны ≤1500₽ скидки; запчасти ~6.5%) ---
            pickup_price = answer_pickup_item_price(
                current_message,
                price=price,
                category=category,
                title=title,
                description=description,
                history=history,
                is_front_glass=is_fg_early,
            )
            if pickup_price:
                return {"text": f"{greeting_prefix}{pickup_price}"}
""",
            """            # --- Trade-in на объявлении телефона ---
            trade_in = answer_trade_in_question(
                current_message, title=title, category=category
            )
            if trade_in:
                return {"text": f"{greeting_prefix}{trade_in}"}

            # --- Цена товара при самовывозе (телефоны ≤1500₽ скидки; запчасти ~6.5%) ---
            pickup_price = answer_pickup_item_price(
                current_message,
                price=price,
                category=category,
                title=title,
                description=description,
                history=history,
                is_front_glass=is_fg_early,
            )
            if pickup_price:
                return {"text": f"{greeting_prefix}{pickup_price}"}
""",
    "conv wire trade-in",
)

# Also wire outside seller_handoff / early path — check if pickup is only inside `if not seller_handoff`
# Looking at context it was inside early install block. Also add a top-level early check near wrong_item.

# Find a reliable early spot after face_id / on_site
must_replace(
    CONV,
    """        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
        chinese_vs = answer_chinese_vs_original_rear_glass(
            current_message, title=title, history=history
        )
        if chinese_vs:
            return {"text": f"{greeting_prefix}{chinese_vs}"}
""",
    """        # --- Trade-in на лоте целого телефона ---
        trade_in_early = answer_trade_in_question(
            current_message, title=title, category=category
        )
        if trade_in_early:
            return {"text": f"{greeting_prefix}{trade_in_early}"}

        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
        chinese_vs = answer_chinese_vs_original_rear_glass(
            current_message, title=title, history=history
        )
        if chinese_vs:
            return {"text": f"{greeting_prefix}{chinese_vs}"}
""",
    "conv trade-in early",
)

must_replace(
    PROMPT,
    """--- ОБМЕН ---
Вопрос: Обмен возможен? / Рассматриваете обмен?
Ответ: К сожалению, обмен не интересен, только продажа.
ВАЖНО: НЕ предлагай приехать и обсудить при встрече. Просто откажи вежливо.
""",
    """--- ОБМЕН ---
Вопрос: Обмен возможен? / Рассматриваете обмен?
Ответ: К сожалению, обмен не интересен, только продажа.
ВАЖНО: НЕ предлагай приехать и обсудить при встрече. Просто откажи вежливо.

ИСКЛЮЧЕНИЕ — Trade-in / трейд-ин / обмен своего аппарата на объявлении ЦЕЛОГО телефона (iPhone и т.п.):
Ответ дословно по смыслу: в некоторых случаях бывает возможно, если речь о технике Apple — рассмотрим обмен с нашей или вашей доплатой; чтобы оценить, пусть клиент напишет модель, память и состояние подробнее — сообщим возможность и сумму доплаты в ближайшее время.
На запчастях trade-in НЕ предлагай — там обычный отказ по обмену.
""",
    "prompt trade-in",
)

print("DONE")
