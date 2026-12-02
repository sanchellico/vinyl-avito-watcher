#!/usr/bin/env python3
"""Fix chip-transfer answers that never fired (BINDING_Q_RE gate) + typos."""
from __future__ import annotations

import re
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
text = FAQ.read_text()


def must_replace(old: str, new: str, label: str) -> None:
    global text
    if old not in text:
        raise SystemExit(f"FAIL {label}")
    text = text.replace(old, new, 1)
    print(f"OK {label}")


# Replace entire _DISPLAY_CHIP_TRANSFER_Q_RE block
m = re.search(
    r"_DISPLAY_CHIP_TRANSFER_Q_RE = re\.compile\(\n.*?\n    re\.IGNORECASE,\n\)",
    text,
    re.S,
)
if not m:
    raise SystemExit("FAIL find _DISPLAY_CHIP_TRANSFER_Q_RE")

new_re = '''_DISPLAY_CHIP_TRANSFER_Q_RE = re.compile(
    r"перепа[яйё]|перепл[оаяеиы]|перепая|\\bспо[ий]ть\\b|\\bспаять\\b|\\bспая\\w*|"
    r"пайк\\w*.{0,25}(?:чип|камн|микросхем|контроллер)|"
    r"(?:чип|кам[её]н|микросхем|контроллер)\\w*.{0,30}(?:переп|пай|перенес|спо[ий]|спая)|"
    r"установ\\w*.{0,30}без\\s+ошиб|"
    r"без\\s+ошибк\\w*.{0,30}(?:установ|постав|замен|сдела)|"
    r"можно\\s+(?:ли\\s+)?(?:у\\s+вас\\s+)?(?:без\\s+ошиб|перепа)|"
    r"сможет\\w*.{0,35}(?:перепа|перепл|без\\s+ошиб|спо[ий]|спая)|"
    r"чтоб\\w*.{0,45}(?:оригинал|неизвестн|без\\s+ошиб|не\\s+было\\s+(?:уведом|ошиб|неизвестн))|"
    r"неизвестн\\w*\\s+детал\\w*.{0,25}(?:исчез|убер|не\\s+буд|пропа)|"
    r"будет\\s+ли\\s+неизвестн|будет\\s+неизвестн|"
    r"не\\s+было\\s+(?:неизвестн|уведомлен|ошибк|пометк)|"
    r"не\\s+будет\\s+(?:неизвестн|уведомлен|ошибк|пометк)|"
    r"скры\\w*.{0,25}(?:ремонт|замен\\w*\\s+экран|замен\\w*\\s+диспл)|"
    r"с\\s+(?:мо[её]го|вашего|исходн\\w*|родн\\w*)\\s+(?:диспл|экран|модул)|"
    r"с\\s+мо[её]го\\b|"
    r"указывался\\s+оригинал|писало\\s+оригинал|как\\s+оригинал\\w*\\s+в\\s+настройк",
    re.IGNORECASE,
)'''
text = text[: m.start()] + new_re + text[m.end() :]
print("OK expanded chip-transfer regex")

must_replace(
    '''def _answer_binding(
    message: str,
    title: str,
    description: str,
    alternative: Optional[Dict],
) -> Optional[str]:
    msg = _t(message)
    if not _is_binding_question(message):
        return None
    bu_display_q = bool(ORIGINAL_BU_Q_RE.search(msg))

    if WHAT_NO_BIND_RE.search(msg) and re.search(r"без\\s+привяз", msg):''',
    '''def _answer_binding(
    message: str,
    title: str,
    description: str,
    alternative: Optional[Dict],
) -> Optional[str]:
    msg = _t(message)
    # Перепайка микросхемы дисплея — отдельный интент (может не матчить BINDING_Q_RE)
    if _detect_part(message, title) == "display" and is_display_chip_transfer_question(message):
        return DISPLAY_CHIP_TRANSFER_REPLY
    if not _is_binding_question(message):
        return None
    bu_display_q = bool(ORIGINAL_BU_Q_RE.search(msg))

    if WHAT_NO_BIND_RE.search(msg) and re.search(r"без\\s+привяз", msg):''',
    "chip-transfer before binding_q gate",
)

# Broaden no-bind display error trigger: BINDING_Q markers, not only BIND_INTENT
# First occurrence (after 13-14 block)
must_replace(
    '''    if no_bind_listing and BIND_INTENT_RE.search(msg):
        if part == "display" and re.search(r"без\\s+ошиб|неизвестн|ошибк", msg):
            return DISPLAY_CHIP_TRANSFER_REPLY
        return _append_alternative(_no_bind_reply(), alternative)

    if part in ("battery", "display") and num == 11:''',
    '''    if no_bind_listing and (
        BIND_INTENT_RE.search(msg) or re.search(r"неизвестн|без\\s+ошиб|ошибк", msg)
    ):
        if part == "display" and re.search(r"без\\s+ошиб|неизвестн|ошибк", msg):
            return DISPLAY_CHIP_TRANSFER_REPLY
        if BIND_INTENT_RE.search(msg):
            return _append_alternative(_no_bind_reply(), alternative)

    if part in ("battery", "display") and num == 11:''',
    "broaden first no-bind display error trigger",
)

must_replace(
    '''    if part in ("battery", "display"):
        if no_bind_listing and BIND_INTENT_RE.search(msg):
            if part == "display" and re.search(r"без\\s+ошиб|неизвестн|ошибк", msg):
                return DISPLAY_CHIP_TRANSFER_REPLY
            return _append_alternative(_no_bind_reply(), alternative)''',
    '''    if part in ("battery", "display"):
        if no_bind_listing and (
            BIND_INTENT_RE.search(msg) or re.search(r"неизвестн|без\\s+ошиб|ошибк", msg)
        ):
            if part == "display" and re.search(r"без\\s+ошиб|неизвестн|ошибк", msg):
                return DISPLAY_CHIP_TRANSFER_REPLY
            if BIND_INTENT_RE.search(msg):
                return _append_alternative(_no_bind_reply(), alternative)''',
    "broaden later no-bind display error trigger",
)

FAQ.write_text(text)
print("ALL FIXES APPLIED")
