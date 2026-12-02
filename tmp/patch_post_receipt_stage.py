#!/usr/bin/env python3
"""Treat post-install feedback («поставил / работает хорошо») as received — never pack/ship."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def _replace(path: Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if old not in src:
        raise SystemExit(f"{path.name}: block not found: {label}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"OK {path.name}: {label}")


# --- faq_rules: expand received + post-install detection ---
_replace(
    FAQ,
    '''ORDER_RECEIVED_RE = re.compile(
    r"\\bполучил\\w*\\b|\\bполучила\\b|\\bзабрал\\w*\\b|\\bзабрала\\b|"
    r"вс[её]\\s+пришл|\\bпришл[оа]\\b|\\bдоехал\\w*\\b",
    re.IGNORECASE,
)
''',
    '''ORDER_RECEIVED_RE = re.compile(
    r"\\bполучил\\w*\\b|\\bполучила\\b|\\bзабрал\\w*\\b|\\bзабрала\\b|"
    r"вс[её]\\s+пришл|\\bпришл[оа]\\b|\\bдоехал\\w*\\b|"
    r"вс[её]\\s+дошл|дошло\\b|дошла\\b",
    re.IGNORECASE,
)
# Клиент уже поставил деталь / пишет что работает — это этап «получил»,
# даже без слова «получил» (частый кейс после Авито-доставки).
ORDER_POST_INSTALL_RE = re.compile(
    r"вс[её]\\s+поставил\\w*|"
    r"\\bпоставил\\w*|"
    r"\\bустановил\\w*|"
    r"\\bвставил\\w*|"
    r"\\bзаменил\\w*.{0,40}(?:динамик|экран|дисплей|акб|батарей|камер|шлейф)|"
    r"работает\\s+(?:хорошо|отлично|норм\\w*|супер|без\\s+хрип)|"
    r"не\\s+хрип\\w*|"
    r"вс[её]\\s+встало|"
    r"встал[оа]?\\s+и\\s+работает",
    re.IGNORECASE,
)
ORDER_PACK_SHIP_BOT_RE = re.compile(
    r"соберу\\s+посылк|упакую|упаку|передам\\s+на\\s+отправ|"
    r"отправлю\\s+в\\s+ближайш|скоро\\s+упак|"
    r"заказ\\s+ваш\\s+вижу.{0,40}(?:отправ|упак)|"
    r"статус\\s+и\\s+трек\\s+появятся",
    re.IGNORECASE,
)
''',
    "ORDER_RECEIVED_RE + POST_INSTALL",
)

_replace(
    FAQ,
    '''def infer_avito_order_stage(
    message: str,
    history: Optional[List[Dict]] = None,
) -> str:
    """none | paid | shipped | received — по переписке про Авито-доставку."""
    user_text, seller_text, all_text = _order_history_texts(message, history)
    if ORDER_RECEIVED_RE.search(user_text):
        return "received"
    if ORDER_SHIPPED_RE.search(all_text):
        return "shipped"
    if (
        ORDER_PAID_RE.search(user_text)
        or ORDER_SELLER_ACK_RE.search(seller_text)
        or re.search(
            r"заказал\\w*|оформил\\w*|авитодостав|купил\\s+с\\s+достав",
            user_text,
        )
    ):
        return "paid"
    return "none"
''',
    '''def _order_was_placed(user_text: str, seller_text: str) -> bool:
    """Был ли уже заказ (оплата / оформление / отправка) — нужно для post-install."""
    if ORDER_PAID_RE.search(user_text) or ORDER_SELLER_ACK_RE.search(seller_text):
        return True
    if ORDER_SHIPPED_RE.search(f"{user_text} {seller_text}"):
        return True
    return bool(
        re.search(
            r"заказал\\w*|оформил\\w*|авитодостав|купил\\s+с\\s+достав|"
            r"соберу\\s+посылк|отправлю\\s+в\\s+ближайш",
            f"{user_text} {seller_text}",
        )
    )


def infer_avito_order_stage(
    message: str,
    history: Optional[List[Dict]] = None,
) -> str:
    """none | paid | shipped | received — по переписке про Авито-доставку."""
    user_text, seller_text, all_text = _order_history_texts(message, history)
    if ORDER_RECEIVED_RE.search(user_text):
        return "received"
    # «Все поставил / работает хорошо» после заказа = уже получил, не «оплатил».
    if ORDER_POST_INSTALL_RE.search(_t(message)) and _order_was_placed(
        user_text, seller_text
    ):
        return "received"
    if ORDER_POST_INSTALL_RE.search(user_text) and _order_was_placed(
        user_text, seller_text
    ):
        return "received"
    if ORDER_SHIPPED_RE.search(all_text):
        return "shipped"
    if (
        ORDER_PAID_RE.search(user_text)
        or ORDER_SELLER_ACK_RE.search(seller_text)
        or re.search(
            r"заказал\\w*|оформил\\w*|авитодостав|купил\\s+с\\s+достав",
            user_text,
        )
    ):
        return "paid"
    return "none"
''',
    "infer_avito_order_stage post-install",
)

_replace(
    FAQ,
    '''    if stage in ("paid", "shipped") and re.search(
        r"где\\s+посылк|когда\\s+прид[её]т|трек",
        msg,
    ):
        return "Трек-номер должен появиться в заказе на Авито, там можно отследить статус."

    return None


def sanitize_premature_delivery_received(
''',
    '''    if stage in ("paid", "shipped") and re.search(
        r"где\\s+посылк|когда\\s+прид[её]т|трек",
        msg,
    ):
        return "Трек-номер должен появиться в заказе на Авито, там можно отследить статус."

    # Клиент уже получил / поставил — благодарность, не «соберу посылку».
    if stage == "received" and (
        ORDER_RECEIVED_RE.search(msg)
        or ORDER_POST_INSTALL_RE.search(msg)
        or re.search(r"спасибо|благодар|отличн|супер|вс[её]\\s+ок", msg)
    ):
        return (
            "Отлично. Рад, что всё дошло и работает. "
            "Спасибо за покупку и всех благ."
        )

    return None


def sanitize_stale_shipping_after_receipt(
    text: str,
    message: str,
    history: Optional[List[Dict]] = None,
) -> str:
    """После получения LLM иногда пишет «упакую / отправлю» — убираем."""
    if not text or not ORDER_PACK_SHIP_BOT_RE.search(text):
        return text
    stage = infer_avito_order_stage(message, history)
    if stage != "received":
        return text
    return (
        "Отлично. Рад, что всё дошло и работает. "
        "Спасибо за покупку и всех благ."
    )


def sanitize_premature_delivery_received(
''',
    "answer received + sanitize stale shipping",
)

# --- conversation_service: patterns + sanitize wire ---
_replace(
    CONV,
    '''from app.services.faq_rules import (
    answer_avito_order_status,
    answer_battery_percent_question,
''',
    '''from app.services.faq_rules import (
    answer_avito_order_status,
    sanitize_stale_shipping_after_receipt,
    answer_battery_percent_question,
''',
    "import sanitize_stale_shipping",
)

_replace(
    CONV,
    '''POSITIVE_CUSTOMER_RE = re.compile(
    r"отличн|супер|класс|круто|довол|понравил|вс[её]\\s+(?:ок|хорошо|супер|отлично|норм)|"
    r"спасибо\\s+больш|большое\\s+спасибо|\\bспасибо\\b|благодар|"
    r"всё\\s+норм|всё\\s+гуд|огонь|топ|рекоменд",
    re.IGNORECASE,
)
''',
    '''POSITIVE_CUSTOMER_RE = re.compile(
    r"отличн|супер|класс|круто|довол|понравил|вс[её]\\s+(?:ок|хорошо|супер|отлично|норм)|"
    r"спасибо\\s+больш|большое\\s+спасибо|\\bспасибо\\b|благодар|"
    r"всё\\s+норм|всё\\s+гуд|огонь|топ|рекоменд|"
    r"работает\\s+(?:хорошо|отлично|норм\\w*|супер)|не\\s+хрип|"
    r"вс[её]\\s+поставил|поставил\\w*.{0,30}работает",
    re.IGNORECASE,
)
''',
    "POSITIVE_CUSTOMER_RE",
)

_replace(
    CONV,
    '''DELIVERY_RECEIVED_PATTERNS = [
    r"\\bполучил\\b", r"\\bполучила\\b", r"\\bзабрал\\b", r"\\bзабрала\\b",
    r"\\bдоехал\\b", r"\\bдоехала\\b", r"вс[её]\\s+пришл", r"\\bпришл[оа]\\b",
]
''',
    '''DELIVERY_RECEIVED_PATTERNS = [
    r"\\bполучил\\b", r"\\bполучила\\b", r"\\bзабрал\\b", r"\\bзабрала\\b",
    r"\\bдоехал\\b", r"\\bдоехала\\b", r"вс[её]\\s+пришл", r"\\bпришл[оа]\\b",
    r"вс[её]\\s+поставил", r"\\bпоставил\\b", r"\\bустановил\\b",
    r"работает\\s+(?:хорошо|отлично|норм\\w*|супер)", r"не\\s+хрип",
    r"вс[её]\\s+встало", r"вс[её]\\s+дошл",
]
''',
    "DELIVERY_RECEIVED_PATTERNS",
)

_replace(
    CONV,
    '''            text = sanitize_premature_delivery_received(text, current_message, history)
            text = sanitize_new_part_claim(text, title=title, description=description)
''',
    '''            text = sanitize_premature_delivery_received(text, current_message, history)
            text = sanitize_stale_shipping_after_receipt(text, current_message, history)
            text = sanitize_new_part_claim(text, title=title, description=description)
''',
    "wire sanitize_stale_shipping",
)

# --- llm_prompts ---
_replace(
    PROMPT,
    '''3. Получено («получил», «забрал», «доехало», «пришло») — клиент получил товар.

КРИТИЧЕСКИ ВАЖНО: «Оплатил» ≠ «получил». Если клиент пишет «оплатил» / «только что оплатил» — НИКОГДА не пиши «рад, что всё дошло», «отлично, что дошло», «без приключений». Посылка ещё не у клиента!
Ответ на «оплатил»: «Спасибо! Заказ вижу — соберу посылку и отправлю в ближайшее время. Статус и трек появятся в заказе на Авито.»
''',
    '''3. Получено («получил», «забрал», «доехало», «пришло», «поставил», «установил», «работает хорошо») — клиент уже получил товар (часто пишет про установку, без слова «получил»).

КРИТИЧЕСКИ ВАЖНО: «Оплатил» ≠ «получил». Если клиент пишет «оплатил» / «только что оплатил» — НИКОГДА не пиши «рад, что всё дошло», «отлично, что дошло», «без приключений». Посылка ещё не у клиента!
Ответ на «оплатил»: «Спасибо! Заказ вижу — соберу посылку и отправлю в ближайшее время. Статус и трек появятся в заказе на Авито.»

КРИТИЧЕСКИ ВАЖНО (обратное): если клиент пишет «поставил» / «установил» / «работает хорошо» / «не хрипит» после заказа — это этап 3. НИКОГДА не пиши «соберу посылку», «упакую», «отправлю в ближайшее время», «трек появится». Товар уже у клиента!
''',
    "prompt stage 3 post-install",
)

_replace(
    PROMPT,
    '''- ТОЛЬКО на этапе 3 («получил», «забрал») — «Отлично. Рад, что всё дошло без приключений.» или «Отлично, что всё дошло. Если при установке вопросы — не стесняйтесь написать.»
- Если клиенту всё понравилось после получения — «Спасибо за покупку и всех благ.» Иногда попроси отзыв.
''',
    '''- ТОЛЬКО на этапе 3 («получил», «забрал», «поставил», «работает хорошо») — «Отлично. Рад, что всё дошло без приключений.» или «Отлично, что всё дошло. Если при установке вопросы — не стесняйтесь написать.»
- Если клиенту всё понравилось после получения / установки — «Спасибо за покупку и всех благ.» Иногда попроси отзыв. НЕ предлагай отправку и упаковку.
''',
    "prompt stage 3 replies",
)

print("All patches applied.")
