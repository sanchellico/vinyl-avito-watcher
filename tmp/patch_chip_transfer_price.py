#!/usr/bin/env python3
"""Chip-transfer reply: +1000₽ to quoted install labor + tomorrow/resale notes."""
from __future__ import annotations

from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"OK {label}")


# Replace constant reply with builder
must_replace(
    FAQ,
    '''DISPLAY_CHIP_TRANSFER_REPLY = (
    "Да, можем установить без ошибки: перепаять микросхему дисплея с вашего исходного на наш. "
    "Тогда в настройках не будет уведомления «Неизвестная деталь» — вообще не будет сказано "
    "о замене экрана. По времени 2–3 часа; лучше производить такой процесс по будням "
    "с 14:00 до 19:30. Если по будням не получается — другие дни и интервалы можем "
    "обговорить и уточнить возможность."
)


def is_display_chip_transfer_question(message: str) -> bool:
    return bool(_DISPLAY_CHIP_TRANSFER_Q_RE.search(_t(message)))
''',
    '''CHIP_TRANSFER_SURCHARGE_RUB = 1000


def _display_install_labor_rub(
    message: str = "",
    title: str = "",
    description: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> int:
    """Обычная установка дисплея: уже озвученная в чате цена работы или прайс по модели."""
    quoted = _labor_quoted_in_history(history)
    if quoted is not None:
        return quoted
    hist_texts = [m.get("content") or "" for m in (history or [])]
    bucket = _install_model_bucket(message, title, description, *hist_texts)
    return _labor_price(bucket, bargaining=False)


def build_display_chip_transfer_reply(
    message: str = "",
    title: str = "",
    description: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Перенос чипа дисплея: обычная работа + 1000 ₽."""
    base = _display_install_labor_rub(message, title, description, history)
    total = base + CHIP_TRANSFER_SURCHARGE_RUB
    return (
        "Да, можем установить без ошибки: перепаять микросхему дисплея с вашего "
        "исходного на наш. Тогда в настройках не будет уведомления «Неизвестная деталь» — "
        "вообще не будет сказано о замене экрана. "
        f"Обычная установка (экран, сохранить/обновить влагозащиту, прописать True Tone) — "
        f"{base} ₽. Перенос чипа — плюс {CHIP_TRANSFER_SURCHARGE_RUB} ₽ к этой стоимости, "
        f"итого работа {total} ₽. "
        "По времени 2–3 часа; лучше по будням с 14:00 до 19:30. "
        "Можем сделать и завтрашним днём — для этого сохраните у себя родной исходный "
        "дисплей от вашего телефона. Если экран снова разобьёте — потребуется повторный "
        "перенос микросхемы. "
        "Напомню: само уведомление «Неизвестная деталь» ни на что не влияет, кроме "
        "стоимости устройства на вторичном рынке — в настройках будет видно факт "
        "вмешательства в исходную конфигурацию и замены экрана. "
        "Если по будням не получается — другие дни и интервалы обговорим."
    )


# Совместимость со старыми вызовами константы (без цены из истории)
DISPLAY_CHIP_TRANSFER_REPLY = build_display_chip_transfer_reply()


def is_display_chip_transfer_question(message: str) -> bool:
    return bool(_DISPLAY_CHIP_TRANSFER_Q_RE.search(_t(message)))
''',
    "builder with +1000 labor surcharge",
)


# Update answer_binding_question signature + early returns to use builder with history
must_replace(
    FAQ,
    '''def answer_binding_question(
    message: str,
    title: str = "",
    description: str = "",
    alternative: Optional[Dict] = None,
) -> Optional[str]:
    """Return exact client-facing answer for binding/iCloud questions, or None."""
    return _answer_binding(message, title, description, alternative)


def _answer_binding(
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
        return None''',
    '''def answer_binding_question(
    message: str,
    title: str = "",
    description: str = "",
    alternative: Optional[Dict] = None,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Return exact client-facing answer for binding/iCloud questions, or None."""
    return _answer_binding(message, title, description, alternative, history=history)


def _answer_binding(
    message: str,
    title: str,
    description: str,
    alternative: Optional[Dict],
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    msg = _t(message)

    def _chip_transfer_reply() -> str:
        return build_display_chip_transfer_reply(
            message=message,
            title=title,
            description=description,
            history=history,
        )

    # Перепайка микросхемы дисплея — отдельный интент (может не матчить BINDING_Q_RE)
    if _detect_part(message, title) == "display" and is_display_chip_transfer_question(message):
        return _chip_transfer_reply()
    if not _is_binding_question(message):
        return None''',
    "binding API accepts history for priced chip reply",
)


# Replace remaining DISPLAY_CHIP_TRANSFER_REPLY returns inside _answer_binding
# with _chip_transfer_reply() — but _chip_transfer_reply only exists after our patch
# in the early part. The later returns still use the constant.

faq = FAQ.read_text()
# The second early branch still uses constant
old_second = '''    # Дисплей: «установить без ошибки» / перепаять микросхему — ДА, делаем
    # (не путать с «привяжется через ассистент» на лоте без привязки).
    if part == "display" and is_display_chip_transfer_question(message):
        return DISPLAY_CHIP_TRANSFER_REPLY
'''
new_second = '''    # Дисплей: «установить без ошибки» / перепаять микросхему — ДА, делаем
    # (не путать с «привяжется через ассистент» на лоте без привязки).
    if part == "display" and is_display_chip_transfer_question(message):
        return _chip_transfer_reply()
'''
if old_second not in faq:
    raise SystemExit("FAIL second chip branch")
faq = faq.replace(old_second, new_second, 1)

# Replace all remaining `return DISPLAY_CHIP_TRANSFER_REPLY` in faq with chip builder
# But only inside _answer_binding — use a careful replace for the no-bind branches
count = faq.count("return DISPLAY_CHIP_TRANSFER_REPLY")
print(f"remaining DISPLAY_CHIP_TRANSFER_REPLY returns: {count}")
faq = faq.replace(
    "return DISPLAY_CHIP_TRANSFER_REPLY",
    "return _chip_transfer_reply()",
)
# Fix the module-level DISPLAY_CHIP_TRANSFER_REPLY = build... which shouldn't become function call
# Wait - we replaced ALL including the assignment line's... no, assignment is not `return DISPLAY...`
# But _binding_no_original_bu_text still has inline text - leave it or update.

# Problem: build_display_chip_transfer_reply is defined BEFORE _labor_quoted_in_history
# and _labor_price / _install_model_bucket. At runtime that's fine (called later),
# but DISPLAY_CHIP_TRANSFER_REPLY = build_display_chip_transfer_reply() at module load
# will FAIL because _labor_quoted_in_history isn't defined yet!

# Fix: don't call at module load — use lazy property or None and only builder.
faq = faq.replace(
    '''# Совместимость со старыми вызовами константы (без цены из истории)
DISPLAY_CHIP_TRANSFER_REPLY = build_display_chip_transfer_reply()
''',
    '''def DISPLAY_CHIP_TRANSFER_REPLY() -> str:  # noqa: N802 — legacy name as callable
    """Legacy alias; prefer build_display_chip_transfer_reply(...)."""
    return build_display_chip_transfer_reply()
''',
)

# Now `return _chip_transfer_reply()` is correct inside _answer_binding.
# Any `return DISPLAY_CHIP_TRANSFER_REPLY` became `return _chip_transfer_reply()` already.
# If something still calls DISPLAY_CHIP_TRANSFER_REPLY as constant without (), fix smoke later.

FAQ.write_text(faq)
print("OK rewired chip-transfer returns")


# Soften _binding_no_original_bu_text to point at priced reply briefly
must_replace(
    FAQ,
    '''def _binding_no_original_bu_text() -> str:
    return (
        "В объявлении указано «без привязки»: через ассистент ремонта сам по себе модуль "
        "не станет подлинной деталью «б/у» — будет unverified («неизвестная деталь»). "
        "Но установить без ошибки можем: перепаять микросхему дисплея с вашего исходного "
        "на наш — тогда уведомления о замене экрана не будет. 2–3 часа, лучше по будням "
        "с 14:00 до 19:30; если будни не подходят — день и время обговорим."
    )
''',
    '''def _binding_no_original_bu_text(
    message: str = "",
    title: str = "",
    description: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    # Полный текст с ценой — через builder переноса чипа
    return build_display_chip_transfer_reply(
        message=message,
        title=title,
        description=description,
        history=history,
    )
''',
    "no-original-bu uses priced chip reply",
)


# Update call sites of _binding_no_original_bu_text() inside _no_bind_reply
must_replace(
    FAQ,
    '''    def _no_bind_reply() -> str:
        if FMI_NO_BIND_RE.search(_t(description)):
            return _binding_no_fmi_text()
        if bu_display_q:
            return _binding_no_original_bu_text()
        return _binding_no_text()
''',
    '''    def _no_bind_reply() -> str:
        if FMI_NO_BIND_RE.search(_t(description)):
            return _binding_no_fmi_text()
        if bu_display_q:
            return _binding_no_original_bu_text(
                message=message,
                title=title,
                description=description,
                history=history,
            )
        return _binding_no_text()
''',
    "pass history into no-original-bu",
)


# conversation_service: pass history into answer_binding_question
must_replace(
    CONV,
    '''        binding_answer = answer_binding_question(
            current_message,
            title=title,
            description=bind_description,
            alternative=alternative or None,
        )
''',
    '''        binding_answer = answer_binding_question(
            current_message,
            title=title,
            description=bind_description,
            alternative=alternative or None,
            history=history,
        )
''',
    "pass history to binding answer",
)


# LLM prompt: add price +1000 note
must_replace(
    PROMPT,
    '''ИСКЛЮЧЕНИЕ ДЛЯ ДИСПЛЕЯ: если клиент спрашивает про установку БЕЗ ОШИБКИ / перепаять микросхему (камень/чип) с его исходного дисплея на наш — отвечай ДА: можем установить без ошибки перепайкой микросхемы; уведомления «Неизвестная деталь» и записи о замене экрана не будет; 2–3 часа; лучше по будням 14:00–19:30, иначе день/время обговорим. НЕ пиши «не делаем» / «без ошибки не получится» на такой вопрос по дисплею.''',
    '''ИСКЛЮЧЕНИЕ ДЛЯ ДИСПЛЕЯ: если клиент спрашивает про установку БЕЗ ОШИБКИ / перепаять микросхему (камень/чип) с его исходного дисплея на наш — отвечай ДА: можем установить без ошибки перепайкой микросхемы; уведомления «Неизвестная деталь» и записи о замене экрана не будет.
Цена: обычная установка (экран + влагозащита + True Tone) — та стоимость работы, что уже озвучена / стандарт по модели; перенос чипа = эта сумма + 1000 ₽.
Время 2–3 часа; лучше будни 14:00–19:30; можно завтрашним днём, если клиент сохранит родной исходный дисплей. Если экран снова разобьёт — нужен повторный перенос микросхемы.
Уведомление без переноса чипа ни на что не влияет, кроме цены на вторичном рынке (в настройках видно факт замены). НЕ пиши «не делаем» / «без ошибки не получится» на такой вопрос по дисплею.''',
    "llm prompt price + tomorrow notes",
)

print("ALL PATCHES APPLIED")
