#!/usr/bin/env python3
"""15+/16/17/18: rear cover separate — analog lcd-fix OR original from catalog; never pitch full housing."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")

faq = FAQ.read_text(encoding="utf-8")
prompt = PROMPT.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}")
    return text.replace(old, new, 1)


# --- Constants ---
faq = must(
    faq,
    '''REAR_GLASS_HOUSING_PITCH = (
    "Надёжнее менять корпус целиком — так будет родное оригинальное заднее стекло, "
    "лучше прочность и герметичность. Сейчас покажу варианты корпусов из каталога."
)

REAR_COVER_SEPARATE_NOTE = (
    "На этой модели задняя крышка/панель меняется отдельно — "
    "можно поставить оригинальную крышку в сборе, не обязательно менять корпус целиком."
)

REAR_COVER_CATALOG_PITCH = (
    "Сейчас покажу варианты задних крышек из каталога."
)
''',
    '''REAR_GLASS_HOUSING_PITCH = (
    "Надёжнее менять корпус целиком — так будет родное оригинальное заднее стекло, "
    "лучше прочность и герметичность. Сейчас покажу варианты корпусов из каталога."
)

REAR_COVER_SEPARATE_NOTE = (
    "На этой модели задняя крышка/стекло отдельно от рамы: корпус целиком менять не нужно, "
    "если сама рама не повреждена."
)

REAR_COVER_TWO_OPTIONS = (
    "Два варианта замены:\\n"
    "1) аналог (китай) — по цене услуги lcd-fix;\\n"
    "2) оригинальная крышка/заднее стекло с разборки из каталога — плюс установка.\\n"
    "На линейках iPhone 15 / 16 / 17 / 18 оригинал ставится отдельно, без замены корпуса целиком. "
    "На 15-й серии есть отдельно оригинальные задние стёкла."
)

REAR_COVER_CATALOG_PITCH = (
    "Сейчас покажу оригинальные задние крышки/стёкла с разборки из каталога."
)
''',
    "rear cover constants",
)

# --- answer_rear_glass_service_quote ---
faq = must(
    faq,
    '''    lines = [_format_rear_glass_price_line(model)]
    if is_one_piece_rear_glass_model(model):
        lines.append(CHINESE_REAR_GLASS_NOTE)
        lines.append(REAR_GLASS_HOUSING_PITCH)
        return {"text": " ".join(lines).strip(), "housing_model": model, "catalog": "корпус"}
    # 14 / 14 Plus / 15+ — крышка/панель отдельно, оригинал возможен без корпуса целиком
    lines.append(REAR_COVER_SEPARATE_NOTE)
    lines.append(REAR_COVER_CATALOG_PITCH)
    return {"text": " ".join(lines).strip(), "housing_model": model, "catalog": "крышка"}
''',
    '''    lines = [_format_rear_glass_price_line(model)]
    if is_one_piece_rear_glass_model(model):
        lines.append(CHINESE_REAR_GLASS_NOTE)
        lines.append(REAR_GLASS_HOUSING_PITCH)
        return {"text": " ".join(lines).strip(), "housing_model": model, "catalog": "корпус"}
    # 14 / 14 Plus / 15 / 16 / 17 / 18 — крышка отдельно: аналог (lcd-fix) ИЛИ оригинал с разборки
    lines.append(REAR_COVER_SEPARATE_NOTE)
    lines.append(REAR_COVER_TWO_OPTIONS)
    lines.append(REAR_COVER_CATALOG_PITCH)
    return {"text": " ".join(lines).strip(), "housing_model": model, "catalog": "крышка"}
''',
    "rear quote two options",
)

# --- chinese vs original for separable ---
faq = must(
    faq,
    '''    if model and not is_one_piece_rear_glass_model(model):
        # 14 / 14 Plus / 15+ — коротко без «одно целое»
        return (
            "Отдельное заднее стекло обычно неоригинал (китай): прочность и покрытие "
            "слабее заводского, герметичность другая. Если хотите именно родное "
            "оригинальное стекло/крышку — лучше смотреть оригинальный корпус или "
            "крышку в сборе под вашу модель."
        )
''',
    '''    if model and not is_one_piece_rear_glass_model(model):
        # 14 / 14 Plus / 15+ — крышка отдельно, НЕ «корпус целиком»
        return (
            "На этой модели задняя крышка/стекло отдельно от рамы. Два варианта: "
            "1) аналог (китай) — дешевле по прайсу услуги, но слабее по прочности, "
            "покрытию и герметичности; "
            "2) оригинальная крышка/заднее стекло с разборки — родное качество. "
            "Корпус целиком менять не нужно, если рама целая. "
            "Могу показать оригиналы из каталога."
        )
''',
    "chinese vs orig separable",
)

# --- cheap cover install ---
faq = must(
    faq,
    '''    cheap_cover = _t(title)
    if (
        re.search(r"задн\\w*\\s+крыш", cheap_cover)
        and price
        and re.sub(r"\\D", "", price).isdigit()
        and int(re.sub(r"\\D", "", price)) < 1000
        and INSTALL_Q_RE.search(msg)
    ):
        return (
            "Это китайская крышка — лучше менять корпус целиком для сохранения качества. "
            "Корпус целиком обойдётся примерно вдвое дороже, но быстрее и надёжнее."
        )
''',
    '''    cheap_cover = _t(title)
    if (
        re.search(r"задн\\w*\\s+крыш", cheap_cover)
        and price
        and re.sub(r"\\D", "", price).isdigit()
        and int(re.sub(r"\\D", "", price)) < 1000
        and INSTALL_Q_RE.search(msg)
    ):
        model = _extract_model_from_texts(title) or _extract_model_from_texts(message)
        if model and not is_one_piece_rear_glass_model(model):
            return (
                "Это китайская/аналоговая крышка. На этой модели крышка меняется отдельно "
                "от рамы — корпус целиком не обязателен. Надёжнее оригинал с разборки из "
                "каталога (плюс установка); аналог дешевле, но слабее по качеству. "
                "Могу показать оригинальные крышки под вашу модель."
            )
        return (
            "Это китайская крышка — на моделях, где родное стекло одно целое с корпусом, "
            "надёжнее менять корпус целиком. Корпус обойдётся дороже, но качество как у родного."
        )
''',
    "cheap cover",
)

# --- glass damage: both glasses + bent frame on 15+ ---
faq = must(
    faq,
    '''    if front and rear:
        lines.append(
            "Если нужны оба стекла — можно сделать за один визит; "
            "если рамка погнута — тогда уже корпус целиком."
        )
''',
    '''    if front and rear:
        if model and not is_one_piece_rear_glass_model(model):
            lines.append(
                "Оба стекла можно сделать за один визит. Если ещё и рама/средняя часть "
                "повреждена — меняем раму (корпус-шасси) и заднюю крышку отдельно; "
                "на 15+ это не «корпус целиком со стеклом», крышка всегда отдельная."
            )
        else:
            lines.append(
                "Если нужны оба стекла — можно сделать за один визит; "
                "если рамка погнута — тогда уже корпус целиком."
            )
''',
    "damage both glasses",
)

# --- rear glass only clarify: no housing pitch ---
faq = must(
    faq,
    '''    extra = ""
    if model and not is_one_piece_rear_glass_model(model):
        extra = f" {REAR_COVER_SEPARATE_NOTE} Могу скинуть оригинальные крышки из каталога — напишите цвет."
    return f"Понял, только заднее стекло/крышка, раму целиком не меняем. {line}{extra}".strip()
''',
    '''    extra = ""
    if model and not is_one_piece_rear_glass_model(model):
        extra = (
            f" {REAR_COVER_SEPARATE_NOTE} {REAR_COVER_TWO_OPTIONS} "
            "Могу скинуть оригиналы из каталога — напишите цвет."
        )
    return f"Понял, только заднее стекло/крышка, раму целиком не меняем. {line}{extra}".strip()
''',
    "only glass clarify",
)

# --- sanitizer: never leave «корпус целиком» pitch on 15+ ---
if "def sanitize_full_housing_pitch_on_separate_rear" not in faq:
    faq = must(
        faq,
        '''def sanitize_llm_output(text: str) -> str:
    if not text:
        return text
    if INSTRUCTION_LEAK_RE.search(text):
        return ""
    cleaned = text.strip()
    # Strip common meta prefixes the model echoes
    cleaned = re.sub(r"^(?:Ответ|Шаблон)\\s*:\\s*", "", cleaned, flags=re.IGNORECASE)
    if is_role_label_leak(cleaned):
        return ""
    cleaned = strip_physical_presence_claims(cleaned)
    return cleaned.strip()
''',
        '''def sanitize_full_housing_pitch_on_separate_rear(
    text: str,
    *,
    message: str = "",
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """На 14/15+/16/17/18 не оставлять совет «менять корпус целиком» из‑за крышки."""
    if not text:
        return text
    model = _resolve_model_from_dialog(message, title, history)
    if not model or is_one_piece_rear_glass_model(model):
        return text
    t = _t(text)
    if not re.search(
        r"корпус\\s+целик|меня\\w*\\s+корпус\\s+целик|логичнее\\s+меня\\w*\\s+корпус|"
        r"корпус\\s+в\\s+сборе.{0,40}(?:стекл|крышк|отдельн\\w*\\s+стекл\\w*\\s+не)",
        t,
    ):
        return text
    # выкинуть предложения с этим советом
    parts = re.split(r"(?<=[.!?])\\s+", text.strip())
    kept = []
    for p in parts:
        pl = _t(p)
        if re.search(
            r"корпус\\s+целик|меня\\w*\\s+корпус\\s+целик|логичнее\\s+меня\\w*\\s+корпус|"
            r"отдельно\\s+стекло\\s+клеить\\s+не\\s+придётся",
            pl,
        ):
            continue
        kept.append(p)
    out = " ".join(kept).strip()
    if not out:
        return (
            f"{REAR_COVER_SEPARATE_NOTE} {REAR_COVER_TWO_OPTIONS} "
            "Если повреждена ещё и рама — меняем раму и крышку отдельно."
        )
    if "два варианта" not in _t(out) and re.search(r"крышк|стекл|задн", _t(message or out)):
        out = f"{out} {REAR_COVER_TWO_OPTIONS}"
    return out.strip()


def sanitize_llm_output(text: str) -> str:
    if not text:
        return text
    if INSTRUCTION_LEAK_RE.search(text):
        return ""
    cleaned = text.strip()
    # Strip common meta prefixes the model echoes
    cleaned = re.sub(r"^(?:Ответ|Шаблон)\\s*:\\s*", "", cleaned, flags=re.IGNORECASE)
    if is_role_label_leak(cleaned):
        return ""
    cleaned = strip_physical_presence_claims(cleaned)
    return cleaned.strip()
''',
        "sanitize full housing",
    )

FAQ.write_text(faq, encoding="utf-8")
print("OK faq")

# wire sanitizer in conversation_service
CS = Path("/root/avito-bot/app/services/conversation_service.py")
cs = CS.read_text(encoding="utf-8")
if "sanitize_full_housing_pitch_on_separate_rear" not in cs:
    if "sanitize_llm_output," in cs:
        cs = cs.replace(
            "sanitize_llm_output,",
            "sanitize_llm_output,\n    sanitize_full_housing_pitch_on_separate_rear,",
            1,
        )
    old_s = '''            text = sanitize_llm_output(text)

            raw_llm = text
'''
    new_s = '''            text = sanitize_full_housing_pitch_on_separate_rear(
                text,
                message=current_message,
                title=title,
                history=history,
            )
            text = sanitize_llm_output(text)

            raw_llm = text
'''
    if old_s not in cs:
        raise SystemExit("FAIL: sanitize wire point")
    cs = cs.replace(old_s, new_s, 1)
    CS.write_text(cs, encoding="utf-8")
    print("OK cs sanitizer")

# --- prompts ---
prompt = must(
    prompt,
    '''--- КИТАЙСКОЕ ЗАДНЕЕ СТЕКЛО vs КОРПУС ЦЕЛИКОМ ---
Для iPhone 11 / 12 / 13 (все) и 14 Pro / 14 Pro Max (НЕ для обычных 14 / 14 Plus и НЕ для 15 / 16 / 17 — там крышка/панель отдельно):
родное оригинальное заднее стекло — одно целое с корпусом; отдельно клеят только неоригинал (китай). Разница сильная/заметная: китайское не закалённое, часто без олеофоба, хуже герметичность, легко лопнет снова; оригинал — только заменой корпуса целиком (дороже, но надёжнее и «как родной»).
На iPhone 14 / 14 Plus и всей линейке 15+ задняя крышка/панель меняется отдельно (оригинал возможен без замены корпуса целиком) — не говори, что оригинал только с корпусом.
Вопрос «сильная ли разница?» / «чем отличается китайское стекло от оригинала?» — отвечай по сути выше, без ухода в переклейку экрана.

--- ДЕШЁВАЯ ЗАДНЯЯ КРЫШКА (цена менее 1000 ₽) ---
Вопрос: Сколько стоит установка? (по объявлению задняя крышка iPhone с ценой менее 1000 ₽)
Ответ: Это китайская крышка, лучше менять корпус целиком, чтобы сохранить качество и оригинальность iPhone. Корпус целиком обойдётся примерно вдвое дороже, но это быстрее и надёжнее. Неоригинальную крышку потом очень легко разбить/сломать повторно, можно даже не заметить как. Плюс не та герметичность, как правило нет олеофобного покрытия, может некорректно работать датчик LiDAR, стекло не закалённое и т.д.
''',
    '''--- КИТАЙСКОЕ ЗАДНЕЕ СТЕКЛО vs КОРПУС ЦЕЛИКОМ ---
Для iPhone 11 / 12 / 13 (все) и 14 Pro / 14 Pro Max:
родное оригинальное заднее стекло — одно целое с корпусом; отдельно клеят только неоригинал (китай). Разница сильная: китай слабее, оригинал — только заменой корпуса целиком.
Для iPhone 14 / 14 Plus и ВСЕЙ линейки 15 / 16 / 17 / 18:
ЗАПРЕЩЕНО предлагать «менять корпус целиком» из‑за заднего стекла/крышки.
Крышка/заднее стекло всегда отдельно от рамы. Два варианта:
1) аналог (китай) — ориентир услуги lcd-fix;
2) оригинальная крышка / оригинальное заднее стекло с разборки из каталога + установка.
На 15-й серии уже бывают отдельно оригинальные задние стёкла. Если повреждена ещё и рама — меняем раму (среднюю часть) и крышку как две детали, а не «корпус со стеклом в одном».

--- ДЕШЁВАЯ ЗАДНЯЯ КРЫШКА (цена менее 1000 ₽) ---
Вопрос: Сколько стоит установка? (задняя крышка < 1000 ₽)
Если модель 14 (не Pro) / 14 Plus / 15 / 16 / 17 / 18:
«Это китай/аналог. На вашей модели крышка отдельно — корпус целиком не нужен. Надёжнее оригинал с разборки из каталога; аналог дешевле, но слабее.»
Только для 11–13 и 14 Pro/Pro Max можно рекомендовать корпус целиком вместо китайской крышки.
''',
    "prompt rear",
)

PROMPT.write_text(prompt, encoding="utf-8")
print("OK prompt")
