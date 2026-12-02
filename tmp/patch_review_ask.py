#!/usr/bin/env python3
"""Use seller's review-exchange ask on post-receipt thanks."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")

REVIEW = (
    "Надеюсь на взаимный обмен отзывами, не сочтите за труд."
)
THANKS_WITH_REVIEW = (
    "Отлично. Рад, что всё дошло и работает. "
    "Спасибо за покупку и всех благ. "
    + REVIEW
)


def _replace(path: Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if old not in src:
        raise SystemExit(f"{path.name}: not found: {label}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"OK {path.name}: {label}")


_replace(
    CONV,
    '''DELIVERY_REVIEW_ASK = (
    "Не сочтите за труд черкнуть отзыв, буду весьма признателен. "
    "С меня взаимный как о покупателе 🤜🤛"
)
''',
    f'''DELIVERY_REVIEW_ASK = (
    "{REVIEW}"
)
''',
    "DELIVERY_REVIEW_ASK",
)

_replace(
    CONV,
    '''    if _is_positive_customer_sentiment(current_message, history):
        chunks.append(DELIVERY_THANKS_POSITIVE)
        if random.random() < 0.45:
            chunks.append(DELIVERY_REVIEW_ASK)
''',
    '''    if _is_positive_customer_sentiment(current_message, history):
        chunks.append(DELIVERY_THANKS_POSITIVE)
        chunks.append(DELIVERY_REVIEW_ASK)
''',
    "always ask review on positive thanks",
)

src = FAQ.read_text(encoding="utf-8")
old_a = (
    '            "Отлично. Рад, что всё дошло и работает. "\n'
    '            "Спасибо за покупку и всех благ."'
)
new_a = f'            "{THANKS_WITH_REVIEW}"'
old_b = (
    '        "Отлично. Рад, что всё дошло и работает. "\n'
    '        "Спасибо за покупку и всех благ."'
)
new_b = f'        "{THANKS_WITH_REVIEW}"'
if old_a not in src or old_b not in src:
    raise SystemExit("faq_rules: thanks blocks not found")
src = src.replace(old_a, new_a, 1).replace(old_b, new_b, 1)
FAQ.write_text(src, encoding="utf-8")
print("OK faq_rules.py: thanks+review (answer + sanitize)")
