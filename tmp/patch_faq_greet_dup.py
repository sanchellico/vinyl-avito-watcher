#!/usr/bin/env python3
from pathlib import Path

faq = Path("/root/avito-bot/app/services/faq_rules.py")
t = faq.read_text(encoding="utf-8")
old = """def pick_duplicate_short_reply(seed: str = "") -> str:
    if not DUPLICATE_SHORT_REPLIES:
        return "Как писал выше."
    idx = sum(ord(c) for c in (seed or "x")) % len(DUPLICATE_SHORT_REPLIES)
    return DUPLICATE_SHORT_REPLIES[idx]
"""
new = """_GREETING_ONLY_RE = re.compile(
    r"^(?:здравств|добрый\\s+день|добр\\w+\\s+(?:день|вечер|утро)|"
    r"привет|хай|hello|hi)\\b",
    re.I,
)

_GREETING_FRESH_REPLIES = (
    "Здравствуйте. Чем помочь?",
    "Добрый день. Что у вас за вопрос?",
    "Привет. Напишите, что нужно по телефону или запчасти.",
)


def pick_duplicate_short_reply(seed: str = "") -> str:
    s = _t(seed or "")
    if s and _GREETING_ONLY_RE.search(s):
        idx = sum(ord(c) for c in (seed or "x")) % len(_GREETING_FRESH_REPLIES)
        return _GREETING_FRESH_REPLIES[idx]
    if not DUPLICATE_SHORT_REPLIES:
        return "Как писал выше."
    idx = sum(ord(c) for c in (seed or "x")) % len(DUPLICATE_SHORT_REPLIES)
    return DUPLICATE_SHORT_REPLIES[idx]
"""
if old not in t:
    raise SystemExit("not found")
t = t.replace('    "Ответ выше в чате.",\n', "", 1)
faq.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")