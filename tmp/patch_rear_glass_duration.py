#!/usr/bin/env python3
"""Rear/front glass repair duration — not 30–40 min modular default."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: count={text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


must_replace(
    FAQ,
    '''REPAIR_DURATION_REPLY = (
    "В среднем любой модульный ремонт занимает около 30–40 минут."
)


def is_repair_duration_question(message: str) -> bool:
    return bool(REPAIR_DURATION_Q_RE.search(_t(message)))


def answer_repair_duration_question(message: str) -> Optional[str]:
    """«Сколько по времени займёт работа?» — только длительность, не прайс."""
    if not is_repair_duration_question(message):
        return None
    return REPAIR_DURATION_REPLY
''',
    '''REPAIR_DURATION_REPLY = (
    "В среднем любой модульный ремонт занимает около 30–40 минут."
)

# Замена заднего стекла (аналог/китай на корпусе) — lcd-fix: от 4 ч до суток
REAR_GLASS_DURATION_REPLY = (
    "Замена заднего стекла на корпусе обычно занимает от 4 часов до суток "
    "(разборка, установка стекла, новая влагозащитная проклейка, сборка)."
)

# Переклейка переднего стекла — lcd-fix: ~4 часа
FRONT_GLASS_DURATION_REPLY = (
    "Переклейка переднего стекла обычно занимает около 4 часов."
)

_REAR_GLASS_DURATION_PART_RE = re.compile(
    r"задн\\w*\\s+стекл|"
    r"стекл\\w*.{0,30}корпус|"
    r"корпус\\w*.{0,30}стекл|"
    r"на\\s+корпусе\\s+стекл|"
    r"стекл\\w*\\s+(?:сзади|задн|аналог|китай)",
    re.IGNORECASE,
)

_FRONT_GLASS_DURATION_PART_RE = re.compile(
    r"переклей|"
    r"передн\\w*\\s+стекл|"
    r"стекл\\w*.{0,25}(?:диспл|экран)|"
    r"(?:диспл|экран)\\w*.{0,25}стекл",
    re.IGNORECASE,
)


def is_repair_duration_question(message: str) -> bool:
    return bool(REPAIR_DURATION_Q_RE.search(_t(message)))


def answer_repair_duration_question(message: str) -> Optional[str]:
    """«Сколько по времени займёт работа?» — только длительность, не прайс."""
    if not is_repair_duration_question(message):
        return None
    t = _t(message)
    if _REAR_GLASS_DURATION_PART_RE.search(t):
        return REAR_GLASS_DURATION_REPLY
    if _FRONT_GLASS_DURATION_PART_RE.search(t):
        return FRONT_GLASS_DURATION_REPLY
    return REPAIR_DURATION_REPLY
''',
    "faq glass-aware duration",
)

# Don't steal duration questions into chinese-vs-original
must_replace(
    FAQ,
    '''def answer_chinese_vs_original_rear_glass(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Сильная ли разница китайское заднее стекло vs корпус целиком (оригинал)."""
    msg = message or ""
    t = _t(msg)
    if not t or not _CHINESE_VS_ORIG_REAR_Q_RE.search(t):
        return None
''',
    '''def answer_chinese_vs_original_rear_glass(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Сильная ли разница китайское заднее стекло vs корпус целиком (оригинал)."""
    msg = message or ""
    t = _t(msg)
    if not t or not _CHINESE_VS_ORIG_REAR_Q_RE.search(t):
        return None
    # «Сколько по времени… на аналог» — длительность, не сравнение
    if is_repair_duration_question(msg):
        return None
''',
    "faq chinese vs skip duration",
)

# Ensure duration is checked before chinese/glass in conversation_service
# Currently duration is AFTER glass_damage. Move / add early check.
must_replace(
    CONV,
    """        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
        chinese_vs = answer_chinese_vs_original_rear_glass(
            current_message, title=title, history=history
        )
        if chinese_vs:
            return {"text": f"{greeting_prefix}{chinese_vs}"}

        # --- Разбито / переклейка экрана / заднее стекло (lcd-fix) — не молчать ---
""",
    """        # --- Длительность замены стекла / модульного ремонта (до прайса/сравнений) ---
        duration_early = answer_repair_duration_question(current_message)
        if duration_early:
            return {"text": f"{greeting_prefix}{duration_early}"}

        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
        chinese_vs = answer_chinese_vs_original_rear_glass(
            current_message, title=title, history=history
        )
        if chinese_vs:
            return {"text": f"{greeting_prefix}{chinese_vs}"}

        # --- Разбито / переклейка экрана / заднее стекло (lcd-fix) — не молчать ---
""",
    "conv duration before glass compare",
)

print("DONE")
