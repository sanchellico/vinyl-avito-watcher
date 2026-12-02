#!/usr/bin/env python3
"""Shorter rotating variants for the «в наличии?» glance offer."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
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
    '''# Общий хвост — и «на 90%…», и «с вероятностью 90%…» (АКБ: не путать с ёмкостью).
AVAIL_STOCK_OFFER_CORE = "90% этот товар ещё продаётся"
AVAIL_STOCK_OFFER_MARKER = f"на {AVAIL_STOCK_OFFER_CORE}"
AVAIL_STOCK_OFFER_MARKER_BATTERY = f"с вероятностью {AVAIL_STOCK_OFFER_CORE}"

AVAIL_SERIOUS_PHRASES = (
    "серьёзно настроены на покупку",
    "решительно надумали",
    "уверенно планируете",
    "точно хотите купить",
    "планируете купить",
)
''',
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
    "avail_constants",
)

must_replace(
    FAQ,
    '''def availability_glance_reply(
    message: str = "",
    title: str = "",
    description: str = "",
) -> str:
    """Ответ на «в наличии?»: OOS-пометка или 90% + предложение проверить склад."""
    if listing_temporarily_unavailable(title, description):
        noun, sold = _oos_sold_noun_phrase(message, title, description)
        return (
            f"Вероятнее всего, именно {noun} уже {sold}. "
            f"Но я могу посмотреть для вас {AVAIL_OOS_SIMILAR_MARKER} — "
            "хотите, найду и пришлю ссылки?"
        )
    if _availability_part_feminine(message, title, description):
        pron_acc, pron_nom = "её", "она"
    else:
        pron_acc, pron_nom = "его", "он"
    serious = random.choice(AVAIL_SERIOUS_PHRASES)
    blob = f"{_t(message)} {_t(title)} {_t(description)}"
    # АКБ: «на 90%» клиенты читают как ёмкость, не как вероятность наличия
    if re.search(r"аккумулятор|\\bакб\\b|батаре", blob):
        avail_phrase = AVAIL_STOCK_OFFER_MARKER_BATTERY
    else:
        avail_phrase = AVAIL_STOCK_OFFER_MARKER
    return (
        "Если в объявлении нет пометки «временно нет в наличии» — "
        f"то {avail_phrase}. "
        f"Если вы прям {serious}, то я с удовольствием "
        f"найду {pron_acc} на складе и сообщу вам — {pron_nom} уже на 100% есть."
    )


def _last_bot_offered_stock_check(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        return AVAIL_STOCK_OFFER_CORE in c
    return False
''',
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
    "avail_glance_fn",
)

must_replace(
    PROMPT,
    '''- Если пометки нет → «…на 90% этот товар ещё продаётся. Если вы прям {серьёзно настроены на покупку | решительно надумали | уверенно планируете | точно хотите купить | планируете купить}, то я с удовольствием найду её/его на складе…» (случайный вариант; род согласовать).
- ИСКЛЮЧЕНИЕ для АКБ / аккумулятора / батареи: пиши «с вероятностью 90% этот товар ещё продаётся» (не «на 90%») — иначе клиент путает с процентом ёмкости.
''',
    '''- Если пометки нет → выбери СЛУЧАЙНО одну короткую фразу (не выдумывай свои):
  1) «Скорее всего ещё в продаже. Если берёте — гляну на складе и подтвержу.»
  2) «Почти наверняка есть. Если нужно — найду на складе и напишу.»
  3) «Вероятно ещё продаётся. Если серьёзно — уточню на складе.»
  Не пиши «на 90%» / «с вероятностью 90%» — на АКБ путают с ёмкостью.
''',
    "prompt_avail",
)

must_replace(
    WATCH,
    '''    r"на\\s+90%\\s+этот\\s+товар|"
    r"с\\s+вероятностью\\s+90%|"
    r"уже\\s+на\\s+100%\\s+есть|"
''',
    '''    r"на\\s+90%\\s+этот\\s+товар|"
    r"с\\s+вероятностью\\s+90%|"
    r"уже\\s+на\\s+100%\\s+есть|"
    r"скорее\\s+всего\\s+ещё\\s+в\\s+продаже|"
    r"почти\\s+наверняка\\s+есть|"
    r"вероятно\\s+ещё\\s+продаётся|"
    r"гляну\\s+на\\s+складе\\s+и\\s+подтвержу|"
    r"найду\\s+на\\s+складе\\s+и\\s+напишу|"
    r"если\\s+серьёзно\\s+[—\\-]\\s+уточню\\s+на\\s+складе|"
''',
    "watch_false_positives",
)

print("DONE")
