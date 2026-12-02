#!/usr/bin/env python3
"""Chinese rear glass vs original full housing — explain for 11–14 Pro/Max (not 14/14 Plus)."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: count={text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# Insert helpers + answer near glass damage block (after DAMAGE_MORE_ASK)
must_replace(
    FAQ,
    '''DAMAGE_MORE_ASK = (
    "Ещё уточните: рамка/корпус погнут или только стёкла? "
    "И разбито ли что-то ещё кроме того, что уже назвали?"
)
''',
    '''DAMAGE_MORE_ASK = (
    "Ещё уточните: рамка/корпус погнут или только стёкла? "
    "И разбито ли что-то ещё кроме того, что уже назвали?"
)

# Модели, где родное заднее стекло — одно целое с корпусом:
# iPhone 11–13 (все) и 14 Pro / 14 Pro Max. НЕ 14 и НЕ 14 Plus.
_ONE_PIECE_REAR_GEN_RE = re.compile(
    r"iphone\\s+(1[1-3])(?:\\s|$)|"
    r"iphone\\s+14\\s+pro",
    re.IGNORECASE,
)

_CHINESE_VS_ORIG_REAR_Q_RE = re.compile(
    r"(?:китай|копи|аналог|неоригинал|не\\s+оригинал).{0,40}(?:стекл|крышк|корпус)|"
    r"(?:стекл|крышк).{0,40}(?:китай|копи|аналог|неоригинал)|"
    r"(?:сильн\\w*|больш\\w*|заметн\\w*|есть\\s+ли)\\s+разниц|"
    r"разниц\\w*.{0,30}(?:сильн|больш|заметн|оригинал|китай)|"
    r"(?:чем\\s+отлича|в\\s+ч[её]м\\s+разниц|отличие).{0,40}(?:стекл|крышк|корпус|оригинал|китай)|"
    r"(?:стекл|крышк).{0,40}(?:оригинал|родн)|"
    r"оригинал\\w*\\s+(?:только|лишь)\\s+(?:корпус|целиком)|"
    r"только\\s+(?:корпус\\w*|целиком).{0,20}(?:оригинал|стекл)|"
    r"лучше\\s+(?:корпус|целиком|стекл)",
    re.IGNORECASE,
)

CHINESE_VS_ORIGINAL_REAR_REPLY = (
    "Да, разница заметная. Отдельная замена заднего стекла на этих моделях — это "
    "китайское (неоригинальное) стекло: оно не закалённое как заводское, как правило "
    "без олеофобного покрытия, герметичность хуже, и разбить повторно гораздо проще — "
    "иногда даже от небольшого удара. "
    "Родное оригинальное заднее стекло здесь одно целое с корпусом: получить именно "
    "оригинал можно только заменив корпус целиком. Корпус дороже, но так сохраняются "
    "прочность, посадка, герметичность и «ощущение» настоящего iPhone."
)

CHINESE_REAR_GLASS_NOTE = (
    "Важно: отдельно клеим неоригинальное (китайское) заднее стекло. "
    "Родное оригинальное на этой модели — только с заменой корпуса целиком."
)


def is_one_piece_rear_glass_model(model: str) -> bool:
    """True for 11–13 all + 14 Pro / 14 Pro Max (not plain 14 / 14 Plus)."""
    m = _normalize_model_text(model or "")
    if not m:
        return False
    if re.search(r"iphone\\s+14(?!\\s+pro)\\b", m) and "pro" not in m:
        return False
    if re.search(r"iphone\\s+14\\s+plus", m):
        return False
    return bool(_ONE_PIECE_REAR_GEN_RE.search(m))


def answer_chinese_vs_original_rear_glass(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Сильная ли разница китайское заднее стекло vs корпус целиком (оригинал)."""
    msg = message or ""
    t = _t(msg)
    if not t or not _CHINESE_VS_ORIG_REAR_Q_RE.search(t):
        return None
    # Не перехватывать переклейку экрана
    if re.search(r"переклей|передн\\w*\\s+стекл|экран|дисплей", t) and not re.search(
        r"задн|корпус|крышк|сзади", t
    ):
        return None
    model = (
        _extract_model_from_texts(msg)
        or _extract_model_from_texts(title or "")
        or None
    )
    if not model and history:
        for m in reversed(history):
            model = _extract_model_from_texts(m.get("content") or "")
            if model:
                break
    if model and not is_one_piece_rear_glass_model(model):
        # 14 / 14 Plus / 15+ — коротко без «одно целое»
        return (
            "Отдельное заднее стекло обычно неоригинал (китай): прочность и покрытие "
            "слабее заводского, герметичность другая. Если хотите именно родное "
            "оригинальное стекло/крышку — лучше смотреть оригинальный корпус или "
            "крышку в сборе под вашу модель."
        )
    pretty = _pretty_iphone_model(model) if model else "этих моделях (11–13 и 14 Pro/Pro Max)"
    base = CHINESE_VS_ORIGINAL_REAR_REPLY
    if model:
        base = base.replace("на этих моделях", f"на {pretty}", 1)
        base = base.replace("на этой модели", f"на {pretty}", 1)
    return base
''',
    "faq chinese vs original helpers",
)

# Call from answer_glass_damage_dialog: early if difference Q; note on rear quote
must_replace(
    FAQ,
    '''    if is_lot_perekley_question(msg) or is_buy_part_not_glass(msg):
        return None

    awaiting = bot_asked_damage_clarify(history, last_bot_msg)
''',
    '''    if is_lot_perekley_question(msg) or is_buy_part_not_glass(msg):
        return None

    diff = answer_chinese_vs_original_rear_glass(msg, title=title, history=history)
    if diff:
        return diff

    awaiting = bot_asked_damage_clarify(history, last_bot_msg)
''',
    "faq glass dialog prefer diff answer",
)

must_replace(
    FAQ,
    '''    if rear:
        if model:
            lines.append(_format_rear_glass_price_line(model))
        else:
            lines.append(
                "Заднее стекло на корпусе меняем отдельно — модель подскажите для суммы."
            )
''',
    '''    if rear:
        if model:
            lines.append(_format_rear_glass_price_line(model))
            if is_one_piece_rear_glass_model(model):
                lines.append(CHINESE_REAR_GLASS_NOTE)
        else:
            lines.append(
                "Заднее стекло на корпусе меняем отдельно — модель подскажите для суммы."
            )
''',
    "faq rear quote chinese note",
)

# Wire standalone early in conversation_service (with glass_damage import already)
must_replace(
    CONV,
    """    answer_glass_damage_dialog,
    bot_asked_damage_clarify,
    is_bare_broken_device_notice,
    wants_front_glass_service,
    wants_rear_glass_service,
""",
    """    answer_glass_damage_dialog,
    answer_chinese_vs_original_rear_glass,
    bot_asked_damage_clarify,
    is_bare_broken_device_notice,
    wants_front_glass_service,
    wants_rear_glass_service,
""",
    "conv import chinese vs orig",
)

must_replace(
    CONV,
    """        # --- Разбито / переклейка экрана / заднее стекло (lcd-fix) — не молчать ---
        glass_damage = answer_glass_damage_dialog(
            current_message,
            history=history,
            title=title,
            last_bot_msg=last_bot_msg,
        )
        if glass_damage:
            return {"text": f"{greeting_prefix}{glass_damage}"}
""",
    """        # --- Китайское заднее стекло vs корпус целиком (11–14 Pro/Max) ---
        chinese_vs = answer_chinese_vs_original_rear_glass(
            current_message, title=title, history=history
        )
        if chinese_vs:
            return {"text": f"{greeting_prefix}{chinese_vs}"}

        # --- Разбито / переклейка экрана / заднее стекло (lcd-fix) — не молчать ---
        glass_damage = answer_glass_damage_dialog(
            current_message,
            history=history,
            title=title,
            last_bot_msg=last_bot_msg,
        )
        if glass_damage:
            return {"text": f"{greeting_prefix}{glass_damage}"}
""",
    "conv wire chinese vs orig",
)

# Prompt reinforcement
pt = PROMPT.read_text(encoding="utf-8")
marker = "--- ДЕШЁВАЯ ЗАДНЯЯ КРЫШКА (цена менее 1000 ₽) ---"
insert = (
    "--- КИТАЙСКОЕ ЗАДНЕЕ СТЕКЛО vs КОРПУС ЦЕЛИКОМ ---\n"
    "Для iPhone 11 / 12 / 13 (все) и 14 Pro / 14 Pro Max (НЕ для обычных 14 и 14 Plus):\n"
    "родное оригинальное заднее стекло — одно целое с корпусом; отдельно клеят только "
    "неоригинал (китай). Разница сильная/заметная: китайское не закалённое, часто без "
    "олеофоба, хуже герметичность, легко лопнет снова; оригинал — только заменой корпуса "
    "целиком (дороже, но надёжнее и «как родной»).\n"
    "Вопрос «сильная ли разница?» / «чем отличается китайское стекло от оригинала?» — "
    "отвечай по сути выше, без ухода в переклейку экрана.\n"
    "\n"
    + marker
)
if "--- КИТАЙСКОЕ ЗАДНЕЕ СТЕКЛО vs КОРПУС ЦЕЛИКОМ ---" in pt:
    print("SKIP prompt already")
elif marker not in pt:
    raise SystemExit("FAIL prompt marker")
else:
    PROMPT.write_text(pt.replace(marker, insert, 1), encoding="utf-8")
    print("OK prompt")

print("DONE")
