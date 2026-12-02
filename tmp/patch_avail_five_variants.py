#!/usr/bin/env python3
"""Five availability-glance variants; drop disliked; restore legacy; add delivery ask."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")
WATCH = Path("/root/avito-bot/app/services/pending_reply_watch.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found in {path}")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


must_replace(
    FAQ,
    '''# Маркеры оффера наличия (история + legacy «на 90%»).
AVAIL_STOCK_OFFER_CORE = "90% этот товар ещё продаётся"  # legacy
AVAIL_STOCK_OFFER_MARKERS = (
    AVAIL_STOCK_OFFER_CORE,
    "скорее всего ещё в продаже",
    "почти наверняка есть",
    "вероятно ещё продаётся",
)
# Короткие ротационные ответы на «в наличии?» (без «на 90%» — путаница с ёмкостью АКБ).
AVAIL_GLANCE_IN_STOCK_VARIANTS = (
    "Скорее всего ещё в продаже. Если берёте — гляну на складе и подтвержу.",
    "Почти наверняка есть. Если нужно — найду на складе и напишу.",
    "Вероятно ещё продаётся. Если серьёзно — уточню на складе.",
)

AVAIL_SERIOUS_PHRASES = (
    "серьёзно настроены на покупку",
    "решительно надумали",
    "уверенно планируете",
    "точно хотите купить",
    "планируете купить",
)
''',
    '''# Маркеры оффера наличия → follow-up «серьёзно?» / склад (не вопрос про доставку).
AVAIL_STOCK_OFFER_CORE = "90% этот товар ещё продаётся"  # legacy
AVAIL_STOCK_OFFER_MARKERS = (
    AVAIL_STOCK_OFFER_CORE,
    "скорее всего ещё в продаже",
    "почти наверняка есть",
    "вроде ещё есть",
    "гляну на складе и подтвержу",
    "найду на складе и напишу",
    "уже на 100% есть",
)

# Короткие варианты (без «на 90%» в этих фразах).
AVAIL_GLANCE_SHORT_VARIANTS = (
    "Скорее всего ещё в продаже. Если берёте — гляну на складе и подтвержу.",
    "Почти наверняка есть. Если нужно — найду на складе и напишу.",
    "Да, вроде ещё есть. Хотите — гляну на складе и подтвержу.",
)

# Вопрос про доставку после «есть?» — не путать с вызовом склада на «да».
AVAIL_DELIVERY_ASK = "Должен быть, да. Вы доставкой хотите?"
AVAIL_DELIVERY_ASK_MARKER = "доставкой хотите"

AVAIL_SERIOUS_PHRASES = (
    "серьёзно настроены на покупку",
    "решительно надумали",
    "уверенно планируете",
    "точно хотите купить",
    "планируете купить",
)
''',
    "avail_constants",
)

must_replace(
    FAQ,
    '''def availability_glance_reply(
    message: str = "",
    title: str = "",
    description: str = "",
) -> str:
    """Ответ на «в наличии?»: OOS-пометка или короткий оффер + проверка склада."""
    if listing_temporarily_unavailable(title, description):
        noun, sold = _oos_sold_noun_phrase(message, title, description)
        return (
            f"Вероятнее всего, именно {noun} уже {sold}. "
            f"Но я могу посмотреть для вас {AVAIL_OOS_SIMILAR_MARKER} — "
            "хотите, найду и пришлю ссылки?"
        )
    return random.choice(AVAIL_GLANCE_IN_STOCK_VARIANTS)


def _last_bot_offered_stock_check(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return any(marker in c for marker in AVAIL_STOCK_OFFER_MARKERS)
    return False
''',
    '''def _availability_glance_legacy(
    message: str = "",
    title: str = "",
    description: str = "",
) -> str:
    """Старый развёрнутый оффер «на 90%… / с вероятностью 90%…»."""
    if _availability_part_feminine(message, title, description):
        pron_acc, pron_nom = "её", "она"
    else:
        pron_acc, pron_nom = "его", "он"
    serious = random.choice(AVAIL_SERIOUS_PHRASES)
    blob = f"{_t(message)} {_t(title)} {_t(description)}"
    # АКБ: «на 90%» клиенты читают как ёмкость
    if re.search(r"аккумулятор|\\bакб\\b|батаре", blob):
        avail_phrase = f"с вероятностью {AVAIL_STOCK_OFFER_CORE}"
    else:
        avail_phrase = f"на {AVAIL_STOCK_OFFER_CORE}"
    return (
        "Если в объявлении нет пометки «временно нет в наличии» — "
        f"то {avail_phrase}. "
        f"Если вы прям {serious}, то я с удовольствием "
        f"найду {pron_acc} на складе и сообщу вам — {pron_nom} уже на 100% есть."
    )


def availability_glance_reply(
    message: str = "",
    title: str = "",
    description: str = "",
) -> str:
    """Ответ на «в наличии?»: OOS или один из 5 офферов (короткие / legacy / доставка)."""
    if listing_temporarily_unavailable(title, description):
        noun, sold = _oos_sold_noun_phrase(message, title, description)
        return (
            f"Вероятнее всего, именно {noun} уже {sold}. "
            f"Но я могу посмотреть для вас {AVAIL_OOS_SIMILAR_MARKER} — "
            "хотите, найду и пришлю ссылки?"
        )
    kind = random.choice(("short0", "short1", "short2", "legacy", "delivery"))
    if kind == "delivery":
        return AVAIL_DELIVERY_ASK
    if kind == "legacy":
        return _availability_glance_legacy(message, title, description)
    return AVAIL_GLANCE_SHORT_VARIANTS[int(kind[-1])]


def _last_bot_asked_avail_delivery(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return AVAIL_DELIVERY_ASK_MARKER in c
    return False


def answer_avail_delivery_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После «Должен быть… Вы доставкой хотите?» — да/доставка / самовывоз / нет."""
    if not _last_bot_asked_avail_delivery(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if re.search(r"самовывоз|забер|приед|подъед|лично|сам\s+забер", t):
        return (
            "Хорошо, можете оформить самовывоз в Авито — как удобнее."
        )
    if _SERIOUS_STOCK_NO_RE.search(t) or re.match(
        r"^(?:нет|неа|не)[.!]?$", t
    ):
        return "Хорошо. Если понадобится — напишите."
    if (
        _SERIOUS_STOCK_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or re.search(r"доставк", t)
    ):
        return pick_delivery_send_reply()
    return None


def _last_bot_offered_stock_check(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        # «доставкой хотите?» — не складской оффер
        if AVAIL_DELIVERY_ASK_MARKER in c:
            return False
        return any(marker in c for marker in AVAIL_STOCK_OFFER_MARKERS)
    return False
''',
    "avail_glance_fn",
)

# Wire delivery follow-up before serious stock in conversation_service
must_replace(
    CONV,
    '''    availability_glance_reply,
    answer_serious_stock_check,
''',
    '''    availability_glance_reply,
    answer_avail_delivery_followup,
    answer_serious_stock_check,
''',
    "conv_import",
)

must_replace(
    CONV,
    '''        # --- После оффера «на 90%»: серьёзный интерес → звать продавца ---
        serious_stock = answer_serious_stock_check(current_message, history)
''',
    '''        # --- После «Должен быть… доставкой хотите?» ---
        avail_delivery = answer_avail_delivery_followup(current_message, history)
        if avail_delivery:
            return {"text": f"{greeting_prefix}{avail_delivery}"}

        # --- После оффера наличия (склад): серьёзный интерес → звать продавца ---
        serious_stock = answer_serious_stock_check(current_message, history)
''',
    "conv_wire_delivery_followup",
)

must_replace(
    PROMPT,
    '''- Если пометки нет → выбери СЛУЧАЙНО одну короткую фразу (не выдумывай свои):
  1) «Скорее всего ещё в продаже. Если берёте — гляну на складе и подтвержу.»
  2) «Почти наверняка есть. Если нужно — найду на складе и напишу.»
  3) «Вероятно ещё продаётся. Если серьёзно — уточню на складе.»
  Не пиши «на 90%» / «с вероятностью 90%» — на АКБ путают с ёмкостью.
''',
    '''- Если пометки нет → выбери СЛУЧАЙНО одну из фраз (не выдумывай свои):
  1) «Скорее всего ещё в продаже. Если берёте — гляну на складе и подтвержу.»
  2) «Почти наверняка есть. Если нужно — найду на складе и напишу.»
  3) «Да, вроде ещё есть. Хотите — гляну на складе и подтвержу.»
  4) старый развёрнутый: «Если в объявлении нет пометки «временно нет в наличии» — то на 90% этот товар ещё продаётся…» (для АКБ: «с вероятностью 90%», не «на 90%») + приглашение найти на складе.
  5) «Должен быть, да. Вы доставкой хотите?»
''',
    "prompt_avail",
)

must_replace(
    WATCH,
    '''    r"скорее\\s+всего\\s+ещё\\s+в\\s+продаже|"
    r"почти\\s+наверняка\\s+есть|"
    r"вероятно\\s+ещё\\s+продаётся|"
    r"гляну\\s+на\\s+складе\\s+и\\s+подтвержу|"
    r"найду\\s+на\\s+складе\\s+и\\s+напишу|"
    r"если\\s+серьёзно\\s+[—\\-]\\s+уточню\\s+на\\s+складе|"
''',
    '''    r"скорее\\s+всего\\s+ещё\\s+в\\s+продаже|"
    r"почти\\s+наверняка\\s+есть|"
    r"вроде\\s+ещё\\s+есть|"
    r"гляну\\s+на\\s+складе\\s+и\\s+подтвержу|"
    r"найду\\s+на\\s+складе\\s+и\\s+напишу|"
    r"должен\\s+быть,\\s+да|"
    r"доставкой\\s+хотите|"
''',
    "watch_false",
)

print("DONE")
