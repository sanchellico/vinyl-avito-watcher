#!/usr/bin/env python3
"""Display «без ошибки» → offer chip transfer (перепайка микросхемы), not hard «не делаем»."""
from __future__ import annotations

from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"OK {label}")


# Insert helpers after BIND_INTENT_RE block (before WHAT_NO_BIND_RE)
INSERT_AFTER = '''BIND_INTENT_RE = re.compile(
    r"привяж|привяз|будет\\s+ошиб|ошибк|можно\\s+привяз|с\\s+привяз|без\\s+ошиб|"
    r"подлинн|определ\\w+|поддерж\\w*|истори\\w*\\s+обслужив|"
    r"пометк\\w*\\s+о\\s+ремонт|"
    r"показыва\\w*.{0,30}(?:оригинал|б/?\\s*у|подлинн)|ассистент",
    re.IGNORECASE,
)
WHAT_NO_BIND_RE = re.compile('''

INSERT = '''BIND_INTENT_RE = re.compile(
    r"привяж|привяз|будет\\s+ошиб|ошибк|можно\\s+привяз|с\\s+привяз|без\\s+ошиб|"
    r"подлинн|определ\\w+|поддерж\\w*|истори\\w*\\s+обслужив|"
    r"пометк\\w*\\s+о\\s+ремонт|"
    r"показыва\\w*.{0,30}(?:оригинал|б/?\\s*у|подлинн)|ассистент",
    re.IGNORECASE,
)

# Установка дисплея «без ошибки» через перенос микросхемы (не путать с ассистентом ремонта)
_DISPLAY_CHIP_TRANSFER_Q_RE = re.compile(
    r"перепа[яйё]|перепл[оаяеиы]|перепая|"
    r"пайк\\w*.{0,25}(?:чип|камн|микросхем|контроллер)|"
    r"(?:чип|кам[её]н|микросхем|контроллер)\\w*.{0,30}(?:переп|пай|перенес)|"
    r"установ\\w*.{0,30}без\\s+ошиб|"
    r"без\\s+ошибк\\w*.{0,30}(?:установ|постав|замен|сдела)|"
    r"можно\\s+(?:ли\\s+)?(?:у\\s+вас\\s+)?(?:без\\s+ошиб|перепа)|"
    r"сможет\\w*.{0,35}(?:перепа|перепл|без\\s+ошиб)|"
    r"чтоб\\w*.{0,45}(?:оригинал|неизвестн|без\\s+ошиб|не\\s+было\\s+(?:уведом|ошиб|неизвестн))|"
    r"неизвестн\\w*\\s+детал\\w*.{0,25}(?:исчез|убер|не\\s+буд|пропа)|"
    r"не\\s+было\\s+(?:неизвестн|уведомлен|ошибк|пометк)|"
    r"не\\s+будет\\s+(?:неизвестн|уведомлен|ошибк|пометк)|"
    r"скры\\w*.{0,25}(?:ремонт|замен\\w*\\s+экран|замен\\w*\\s+диспл)|"
    r"с\\s+(?:мо[её]го|вашего|исходн\\w*|родн\\w*)\\s+(?:диспл|экран|модул)|"
    r"указывался\\s+оригинал|писало\\s+оригинал|как\\s+оригинал\\w*\\s+в\\s+настройк",
    re.IGNORECASE,
)

DISPLAY_CHIP_TRANSFER_REPLY = (
    "Да, можем установить без ошибки: перепаять микросхему дисплея с вашего исходного на наш. "
    "Тогда в настройках не будет уведомления «Неизвестная деталь» — вообще не будет сказано "
    "о замене экрана. По времени 2–3 часа; лучше производить такой процесс по будням "
    "с 14:00 до 19:30. Если по будням не получается — другие дни и интервалы можем "
    "обговорить и уточнить возможность."
)


def is_display_chip_transfer_question(message: str) -> bool:
    return bool(_DISPLAY_CHIP_TRANSFER_Q_RE.search(_t(message)))


WHAT_NO_BIND_RE = re.compile('''

must_replace(FAQ, INSERT_AFTER, INSERT, "chip-transfer regex + reply text")


# Early branch in _answer_binding — after part/model detection, before no_bind hard rejects
BRANCH_OLD = '''    part = _detect_part(message, title)
    model = _parse_model(f"{message} {title}")
    no_bind_listing = _listing_no_binding(description)
    with_bind_listing = _listing_with_binding(description)

    def _no_bind_reply() -> str:
        if FMI_NO_BIND_RE.search(_t(description)):
            return _binding_no_fmi_text()
        if bu_display_q:
            return _binding_no_original_bu_text()
        return _binding_no_text()'''

BRANCH_NEW = '''    part = _detect_part(message, title)
    model = _parse_model(f"{message} {title}")
    no_bind_listing = _listing_no_binding(description)
    with_bind_listing = _listing_with_binding(description)

    # Дисплей: «установить без ошибки» / перепаять микросхему — ДА, делаем
    # (не путать с «привяжется через ассистент» на лоте без привязки).
    if part == "display" and is_display_chip_transfer_question(message):
        return DISPLAY_CHIP_TRANSFER_REPLY

    def _no_bind_reply() -> str:
        if FMI_NO_BIND_RE.search(_t(description)):
            return _binding_no_fmi_text()
        if bu_display_q:
            return _binding_no_original_bu_text()
        return _binding_no_text()'''

must_replace(FAQ, BRANCH_OLD, BRANCH_NEW, "early chip-transfer branch in _answer_binding")


# Soften display «без привязки» absolute «без ошибки не получится» when question is about error
# — _binding_no_original_bu_text is used for bu_display_q; update that text for honesty
NO_BU_OLD = '''def _binding_no_original_bu_text() -> str:
    return (
        "Нет — в объявлении указано «без привязки». Запчасть оригинальная, "
        "но в настройках не определится как подлинная деталь «б/у» через ассистент ремонта — "
        "будет unverified («неизвестная деталь»). Настроить без ошибки не получится."
    )'''

NO_BU_NEW = '''def _binding_no_original_bu_text() -> str:
    return (
        "В объявлении указано «без привязки»: через ассистент ремонта сам по себе модуль "
        "не станет подлинной деталью «б/у» — будет unverified («неизвестная деталь»). "
        "Но установить без ошибки можем: перепаять микросхему дисплея с вашего исходного "
        "на наш — тогда уведомления о замене экрана не будет. 2–3 часа, лучше по будням "
        "с 14:00 до 19:30; если будни не подходят — день и время обговорим."
    )'''

must_replace(FAQ, NO_BU_OLD, NO_BU_NEW, "soften no-bind original-bu text")


# Also when display 13-14 no_bind returns _no_bind_reply — chip transfer questions already
# handled earlier. For plain «привяжется?» on no-bind display, append short transfer hint.
# Change the display 13-14 no_bind path and the generic no_bind+BIND_INTENT for display.

DISPLAY_13_14_OLD = '''    # Дисплеи iPhone 13–14: всегда с привязкой, кроме явного «без привязки»
    # в объявлении (например модуль без верхнего шлейфа).
    if part == "display" and num is not None and num in (13, 14):
        if no_bind_listing:
            return _append_alternative(_no_bind_reply(), alternative)
        return _yes_battery_or_display()

    if no_bind_listing and BIND_INTENT_RE.search(msg):
        return _append_alternative(_no_bind_reply(), alternative)'''

DISPLAY_13_14_NEW = '''    # Дисплеи iPhone 13–14: всегда с привязкой, кроме явного «без привязки»
    # в объявлении (например модуль без верхнего шлейфа).
    if part == "display" and num is not None and num in (13, 14):
        if no_bind_listing:
            # «без ошибки?» на дисплее без привязки → перепайка, не жёсткий отказ
            if re.search(r"без\\s+ошиб|неизвестн|ошибк", msg):
                return DISPLAY_CHIP_TRANSFER_REPLY
            return _append_alternative(_no_bind_reply(), alternative)
        return _yes_battery_or_display()

    if no_bind_listing and BIND_INTENT_RE.search(msg):
        if part == "display" and re.search(r"без\\s+ошиб|неизвестн|ошибк", msg):
            return DISPLAY_CHIP_TRANSFER_REPLY
        return _append_alternative(_no_bind_reply(), alternative)'''

must_replace(FAQ, DISPLAY_13_14_OLD, DISPLAY_13_14_NEW, "no-bind display error Q → chip transfer")


# Later battery/display no_bind block
LATER_OLD = '''    if part in ("battery", "display"):
        if no_bind_listing and BIND_INTENT_RE.search(msg):
            return _append_alternative(_no_bind_reply(), alternative)'''

LATER_NEW = '''    if part in ("battery", "display"):
        if no_bind_listing and BIND_INTENT_RE.search(msg):
            if part == "display" and re.search(r"без\\s+ошиб|неизвестн|ошибк", msg):
                return DISPLAY_CHIP_TRANSFER_REPLY
            return _append_alternative(_no_bind_reply(), alternative)'''

must_replace(FAQ, LATER_OLD, LATER_NEW, "later no-bind display error → chip transfer")


PROMPT_OLD = '''ВАЖНО (фразы «без привязки» в описании объявления): Если в КОНТЕКСТЕ ТЕКУЩЕГО ДИАЛОГА (описание объявления) есть ЛЮБАЯ из этих фраз: «без привязки», «не подходит для привязки», «для привязки не подходит», «привязку не поддерживает», «не поддерживает привязку», «нет данных учетной записи iCloud» — неважно какая это запчасть (дисплей, аккумулятор, камера, шлейф и т.д.) — на вопросы про привязку и ошибку ответ по смыслу один: через ассистент ремонта «без ошибки» НЕ настроить, привязка НЕ получится.'''

PROMPT_NEW = '''ВАЖНО (фразы «без привязки» в описании объявления): Если в описании есть «без привязки» / «не подходит для привязки» и т.п. — через ассистент ремонта привязка НЕ получится, деталь будет unverified.
ИСКЛЮЧЕНИЕ ДЛЯ ДИСПЛЕЯ: если клиент спрашивает про установку БЕЗ ОШИБКИ / перепаять микросхему (камень/чип) с его исходного дисплея на наш — отвечай ДА: можем установить без ошибки перепайкой микросхемы; уведомления «Неизвестная деталь» и записи о замене экрана не будет; 2–3 часа; лучше по будням 14:00–19:30, иначе день/время обговорим. НЕ пиши «не делаем» / «без ошибки не получится» на такой вопрос по дисплею.'''

must_replace(PROMPT, PROMPT_OLD, PROMPT_NEW, "llm prompt display chip transfer exception")

print("ALL PATCHES APPLIED")
