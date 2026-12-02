#!/usr/bin/env python3
"""«скидка?» after flex FAQ mentioning «при установке» must not dump install floor.

Incident 05.11.2026, Дисплей iPhone 15 pro 18 000₽:
- Bot: «…при установке используется ваш родной верхний шлейф…»
- Sticky REPAIR_CONTEXT (установк)
- Client: «скидка возможна?»
- answer_install_total_followup: 18000+3000=21000, floor 21000−900 → «Могу за 20 100 ₽»
  (выше цены лота — это смета под ключ, не скидка на дисплей)
"""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def _replace(path: Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if old not in src:
        raise SystemExit(f"{path.name}: not found: {label}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"OK {path.name}: {label}")


_replace(
    FAQ,
    '''    # Bargaining after install quote
    if not bargaining and offer is None:
        return None
    if not (_history_has_install_quote(history) or INSTALL_Q_RE.search(msg) or confirm):
        if not BARGAIN_RE.search(msg):
            return None
''',
    '''    # Bargaining after install quote
    if not bargaining and offer is None:
        return None
    # Нужна реальная смета/вопрос про установку — не «скидка?» после
    # образовательного «при установке» в ответе про шлейф/комплектацию.
    if not (
        _history_has_install_quote(history)
        or INSTALL_Q_RE.search(msg)
        or confirm
        or _EXPLICIT_INSTALL_BARGAIN_RE.search(msg)
    ):
        return None
''',
    "install_total needs real install intent",
)


_replace(
    FAQ,
    '''    # Уже назвали цену детали — «дорого / за 5» это торг по ней, даже если
    # в истории мелькнуло слово «установка» (sticky repair context).
    if is_quoted_part_price_pushback(message, history):
        return True
    if is_install_service_context(message, title, history):
        return False
    return bool(BARGAIN_RE.search(t))
''',
    '''    # Уже назвали цену детали — «дорого / за 5» это торг по ней, даже если
    # в истории мелькнуло слово «установка» (sticky repair context).
    if is_quoted_part_price_pushback(message, history):
        return True
    # «Скидка возможна?» на лоте запчасти — торг по цене товара, даже если
    # бот ранее сказал «при установке…» (без сметы работ в чате).
    if (
        BARGAIN_RE.search(t)
        and _detect_part_type(title)
        and not _EXPLICIT_INSTALL_BARGAIN_RE.search(t)
        and not INSTALL_Q_RE.search(t)
        and not _history_has_install_quote(history)
    ):
        return True
    if is_install_service_context(message, title, history):
        return False
    return bool(BARGAIN_RE.search(t))
''',
    "parts bargain despite sticky install mention",
)


# Backstop: «Могу за N» где N > цены лота и нет сметы — подмена на parts bargain
_replace(
    FAQ,
    '''def sanitize_undercut_quoted_part_price(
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
''',
    '''def sanitize_undercut_quoted_part_price(
    text: str,
    *,
    message: str = "",
    title: str = "",
    price: str = "",
    description: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Нельзя соглашаться на цену ниже уже названной в чате цены детали.

    Также ловит сбой «скидка?» → «Могу за 20 100» (пол под ключ выше цены лота).
    """
    if not text:
        return text
    msg_t = _t(message or "")
    # Явный торг по установке — не трогаем смету работ
    if _EXPLICIT_INSTALL_BARGAIN_RE.search(msg_t) or INSTALL_Q_RE.search(msg_t):
        return text

    m = _UNDERCUT_AGREE_RE.search(_t(text))
    if m:
        offered = int(re.sub(r"\\D", "", m.group(1)))
        listing = _listing_part_price(price, title, description)
        # «Могу за N» дороже лота и без сметы установки = ошибочный install-floor
        if (
            listing is not None
            and offered > listing
            and not _history_has_install_quote(history)
            and BARGAIN_RE.search(msg_t)
        ):
            return parts_bargain_reply()

    quoted = _quoted_part_price_in_history(history)
    if quoted is None:
        return text
    if not m:
        m = _UNDERCUT_AGREE_RE.search(_t(text))
    if not m:
        return text
    offered = int(re.sub(r"\\D", "", m.group(1)))
    # допускаем только крошечную скидку самовывоза (~6–7%), не «9000→5000»
    if offered < int(quoted * 0.90):
        return parts_bargain_reply()
    return text
''',
    "sanitize inflated install floor vs listing",
)


# Update call site — conversation_service already passes message/history; add title/price
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
_replace(
    CONV,
    '''            text = sanitize_undercut_quoted_part_price(
                text,
                message=current_message,
                history=history,
            )
''',
    '''            text = sanitize_undercut_quoted_part_price(
                text,
                message=current_message,
                title=title,
                price=price,
                description=description,
                history=history,
            )
''',
    "sanitize undercut pass listing price",
)


_replace(
    PROMPT,
    '''--- УЖЕ НАЗВАННАЯ ЦЕНА ДЕТАЛИ (ЖЁСТКОЕ ПРАВИЛО) ---
Если ты или продавец УЖЕ назвали цену запчасти в этом чате («дисплей 9000 ₽», «9000₽ в состоянии нового») — это пол.
Клиент говорит «дороговато», «я думал за 5», «за 5000 отдадите?» — НЕ соглашайся, НЕ пиши «могу за 5000», НЕ снижай названную цену детали до его цифры.
Отвечай как на торг по запчасти: для доставки цена финальная, при самовывозе возможна небольшая скидка (6–7%). Либо зови мастера на 3–5% — но не режь цену сам.
Не путай это с торгом по УСТАНОВКЕ лота из объявления: если обсуждали отдельную деталь (экран/дисплей на лоте корпуса) — торг про НЕЁ, а не «работа+корпус».
''',
    '''--- УЖЕ НАЗВАННАЯ ЦЕНА ДЕТАЛИ (ЖЁСТКОЕ ПРАВИЛО) ---
Если ты или продавец УЖЕ назвали цену запчасти в этом чате («дисплей 9000 ₽», «9000₽ в состоянии нового») — это пол.
Клиент говорит «дороговато», «я думал за 5», «за 5000 отдадите?» — НЕ соглашайся, НЕ пиши «могу за 5000», НЕ снижай названную цену детали до его цифры.
Отвечай как на торг по запчасти: для доставки цена финальная, при самовывозе возможна небольшая скидка (6–7%). Либо зови мастера на 3–5% — но не режь цену сам.
Не путай это с торгом по УСТАНОВКЕ лота из объявления: если обсуждали отдельную деталь (экран/дисплей на лоте корпуса) — торг про НЕЁ, а не «работа+корпус».
«Скидка возможна?» / «торг?» после вопроса про комплектацию (шлейф, «без верхнего») — это торг по ЦЕНЕ ТОВАРА из объявления, НЕ смета «работа+запчасть». ЗАПРЕЩЕНО отвечать «могу за …» суммой выше цены лота.
''',
    "prompt: discount after flex FAQ is parts bargain",
)

print("DONE")
