#!/usr/bin/env python3
"""Battery availability: «с вероятностью 90%» so clients don't read it as capacity %."""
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
    '''AVAIL_STOCK_OFFER_MARKER = "на 90% этот товар ещё продаётся"
''',
    '''# Общий хвост — и «на 90%…», и «с вероятностью 90%…» (АКБ: не путать с ёмкостью).
AVAIL_STOCK_OFFER_CORE = "90% этот товар ещё продаётся"
AVAIL_STOCK_OFFER_MARKER = f"на {AVAIL_STOCK_OFFER_CORE}"
AVAIL_STOCK_OFFER_MARKER_BATTERY = f"с вероятностью {AVAIL_STOCK_OFFER_CORE}"
''',
    "battery 90% markers",
)


_replace(
    FAQ,
    '''    serious = random.choice(AVAIL_SERIOUS_PHRASES)
    return (
        "Если в объявлении нет пометки «временно нет в наличии» — "
        f"то {AVAIL_STOCK_OFFER_MARKER}. "
        f"Если вы прям {serious}, то я с удовольствием "
        f"найду {pron_acc} на складе и сообщу вам — {pron_nom} уже на 100% есть."
    )
''',
    '''    serious = random.choice(AVAIL_SERIOUS_PHRASES)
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
''',
    "glance reply battery wording",
)


_replace(
    FAQ,
    '''        return AVAIL_STOCK_OFFER_MARKER in _t(msg.get("content") or "")
''',
    '''        c = _t(msg.get("content") or "")
        return AVAIL_STOCK_OFFER_CORE in c
''',
    "detect both 90% phrasings",
)


_replace(
    PROMPT,
    '''- Если пометки нет → «…на 90% этот товар ещё продаётся. Если вы прям {серьёзно настроены на покупку | решительно надумали | уверенно планируете | точно хотите купить | планируете купить}, то я с удовольствием найду её/его на складе…» (случайный вариант; род согласовать).
''',
    '''- Если пометки нет → «…на 90% этот товар ещё продаётся. Если вы прям {серьёзно настроены на покупку | решительно надумали | уверенно планируете | точно хотите купить | планируете купить}, то я с удовольствием найду её/его на складе…» (случайный вариант; род согласовать).
- ИСКЛЮЧЕНИЕ для АКБ / аккумулятора / батареи: пиши «с вероятностью 90% этот товар ещё продаётся» (не «на 90%») — иначе клиент путает с процентом ёмкости.
''',
    "prompt battery 90% wording",
)

print("DONE")
