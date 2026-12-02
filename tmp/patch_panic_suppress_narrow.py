#!/usr/bin/env python3
"""Narrow stale-panic suppress: only real «пришлите скрин» asks, not any panic mention."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
t = FAQ.read_text(encoding="utf-8")

old = '''_PANIC_DIAGNOSIS_MARKERS = (
    "глянул по скрину",
    "глянул по логу",
    "расшифровка panic",
    "неисправная деталь",
    "smc panic →",
    "missing sensor →",
    "sep panic",
)

_PANIC_ASK_AGAIN_MARKERS = (
    "panic-full",
    "пришлите сюда скрин",
    "пришлите, пожалуйста, скрин",
    "пришлите скрин",
    "данные аналитики",
)


def is_panic_diagnosis_reply(text: str) -> bool:
    t = _t(text or "")
    return any(m in t for m in _PANIC_DIAGNOSIS_MARKERS)


def is_panic_screenshot_ask(text: str) -> bool:
    # Bot message that asks client to send panic-full screenshot.
    t = _t(text or "")
    if not t:
        return False
    if PANIC_PHOTO_ASK_MARKER in t and PANIC_FULL_MARKER in t:
        return True
    has_ask = any(m in t for m in _PANIC_ASK_AGAIN_MARKERS)
    return bool(has_ask and ("скрин" in t or "panic" in t or "аналитик" in t))


def should_suppress_stale_panic_ask(
    outgoing: str,
    recent_bot_texts: Optional[List[str]] = None,
) -> bool:
    # After typing delay: don't re-ask for screenshot if diagnosis already went out.
    if not is_panic_screenshot_ask(outgoing or ""):
        return False
    if is_panic_diagnosis_reply(outgoing or ""):
        return False
    for prev in recent_bot_texts or []:
        if is_panic_diagnosis_reply(prev or ""):
            return True
    return False
'''

new = '''_PANIC_DIAGNOSIS_MARKERS = (
    "глянул по скрину",
    "глянул по логу",
    "расшифровка panic-лога",
    "расшифровка panic",
    "неисправная деталь",
    "smc panic → датчик",
    "missing sensor →",
)

# Только явная просьба прислать скрин — не любое упоминание panic-full в ответе.
_PANIC_SCREENSHOT_ASK_RE = re.compile(
    r"(пришлите|скиньте|отправьте|жду)\\s[^.]{0,40}скрин|"
    r"пришлите\\s+сюда\\s+скрин|"
    r"скрин\\s+самого\\s+свежего|"
    r"файл\\s+panic-full.{0,40}(пришлите|скиньте|отправьте|жду)",
    re.IGNORECASE,
)


def is_panic_diagnosis_reply(text: str) -> bool:
    t = _t(text or "")
    return any(m in t for m in _PANIC_DIAGNOSIS_MARKERS)


def is_panic_screenshot_ask(text: str) -> bool:
    # Только просьба прислать скрин panic-full, не обсуждение уже сделанной расшифровки.
    raw = text or ""
    t = _t(raw)
    if not t:
        return False
    if is_panic_diagnosis_reply(raw):
        return False
    if PANIC_PHOTO_ASK_MARKER in t:
        return True
    if not _PANIC_SCREENSHOT_ASK_RE.search(raw):
        return False
    return bool("panic" in t or "аналитик" in t or "panic-full" in t)


def should_suppress_stale_panic_ask(
    outgoing: str,
    recent_bot_texts: Optional[List[str]] = None,
) -> bool:
    # After typing delay: don't re-ask for screenshot if diagnosis already went out.
    if not is_panic_screenshot_ask(outgoing or ""):
        return False
    for prev in recent_bot_texts or []:
        if is_panic_diagnosis_reply(prev or ""):
            return True
    return False
'''

if old not in t:
    raise SystemExit("anchor missing")
FAQ.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
