#!/usr/bin/env python3
"""Fix rear panel iPhone 14+ (separate cover) + Face ID title hijack."""
from pathlib import Path
import re

faq = Path("/root/avito-bot/app/services/faq_rules.py")
ft = faq.read_text(encoding="utf-8")

# ---- 1) answer_face_id_price_range ----
start = ft.find("def answer_face_id_price_range(")
if start < 0:
    raise SystemExit("face range not found")
end = ft.find("\n    hist_texts = [", start)
if end < 0:
    raise SystemExit("hist_texts not found")
# Replace from def through `if not in_ctx: return None` inclusive, keep hist_texts
end2 = ft.find("\n    if not in_ctx:\n        return None\n", start)
if end2 < 0:
    raise SystemExit("in_ctx end not found")
end2 = end2 + len("\n    if not in_ctx:\n        return None\n")

new_face = '''def answer_face_id_price_range(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> Optional[str]:
    """«Сколько стоит / диапазон цен» по ремонту Face ID — даём ориентир 6–12 тыс."""
    t = _t(message)
    if not FACE_ID_PRICE_RANGE_RE.search(t):
        return None
    # Не перехватывать «сколько стоит шлейф с Face ID» — отдельный flex-flow
    if FACE_ID_FLEX_PRICE_RE.search(t):
        return None
    # Title лота «ремонт Face ID» НЕ перехватывает цену крышки/панели/АКБ и т.п.
    other_part = bool(
        re.search(
            r"задн\\w*\\s+(?:панел|крышк|стекл)|"
            r"(?:панел|крышк)\\w*.{0,20}задн|"
            r"\\bкорпус|\\bакб|аккумулятор|дисплей|экран|\\bкамер|"
            r"материнск|плат\\w*|шлейф",
            t,
        )
    ) or (
        # is_rear_glass may be defined later — call if available
        "is_rear_glass_service_price_question" in globals()
        and is_rear_glass_service_price_question(message)  # type: ignore[name-defined]
    )
    # Avoid NameError if somehow called during import — use regex only at def time
    other_part = bool(
        re.search(
            r"задн\\w*\\s+(?:панел|крышк|стекл)|"
            r"(?:панел|крышк)\\w*.{0,20}задн|"
            r"\\bкорпус|\\bакб|аккумулятор|дисплей|экран|\\bкамер|"
            r"материнск|плат\\w*|шлейф",
            t,
        )
    )
    if not _has_face_id_topic(t) and other_part:
        return None
    in_ctx = (
        _has_face_id_topic(t)
        or face_id_in_conversation(history, message)
    )
    if not in_ctx:
        # Последние реплики бота уже про Face ID repair (не title лота!)
        for m in reversed(history or []):
            if m.get("role") != "assistant":
                continue
            c = _t(m.get("content") or "")
            if "face id" in c and (
                "диагностик" in c
                or "восстановлен" in c
                or "10 000" in c
                or "фронтальная" in c
            ):
                in_ctx = True
            break
    if not in_ctx:
        return None
'''

# Fix the double-escaped backslashes in new_face for the actual file
new_face = new_face.replace("\\\\", "\\")

ft = ft[:start] + new_face + ft[end2:]
print("OK face")

# ---- 2) rear glass regex: панель ----
if 'r"задн\\w*\\s+панел|"' not in ft and 'задн\\w*\\s+панел' not in ft:
    # actual file content
    needle = 'r"задн\\w*\\s+крышк|"'
    # In read text: r"задн\w*\s+крышк|"
    needle = 'r"задн\\w*\\s+крышк|"'
    
# Find literally
m = re.search(r'(r"задн\\w\*\\s\+крышк\|")', ft)
# Better:
pos = ft.find('r"задн\\w*\\s+крышк|"')
if pos < 0:
    pos = ft.find(r'r"задн\w*\s+крышк|"')
print("крышк pos", pos, repr(ft[pos:pos+40] if pos>=0 else None))

if pos >= 0 and "панел" not in ft[pos:pos+120]:
    insert_at = pos + len(ft[pos:pos+40].split("|")[0])  # messy
    # replace line
    old_line = r'r"задн\w*\s+крышк|"'
    if old_line in ft:
        ft = ft.replace(
            old_line,
            'r"задн\\w*\\s+крышк|"\n    r"задн\\w*\\s+панел|"'.replace("\\\\", "\\"),
            1,
        )
        # wait that still wrong
        ft = ft.replace(
            old_line,
            old_line + '\n    r"задн\\w*\\s+панел|"'.replace("\\\\", "\\"),
            1,
        )
        print("OK панел via old_line")
    else:
        print("FAIL панел")
else:
    print("SKIP панел", pos)

# Do панел cleanly:
old_line = 'r"задн\\w*\\s+крышк|"'
# File has single backslashes:
old_line = 'r"задн\\w*\\s+крышк|"'
for candidate in [
    'r"задн\\w*\\s+крышк|"',
    'r"задн\\w*\\s+крышк|"',
]:
    pass

if 'r"задн\\w*\\s+панел|"' not in ft:
    # Use the exact bytes from file
    old = 'r"задн\\w*\\s+крышк|"'
    # From snip earlier: r"задн\w*\s+крышк|"
    old = 'r"задн\\w*\\s+крышк|"'
    
# Explicit:
OLD = 'r"задн\\w*\\s+крышк|"'  # this is what we think
# Correct Python string for file content задн\w*\s+крышк:
OLD = 'r"задн\\w*\\s+крышк|"'
OLD = "r\"задн\\w*\\s+крышк|\""  
# Simplest: 
OLD = 'r"задн' + '\\w*' + '\\s+' + 'крышк|"'
NEW = OLD + '\n    r"задн' + '\\w*' + '\\s+' + 'панел|"'
if OLD in ft and 'панел|"' not in ft[ft.find("_REAR_GLASS_SERVICE_RE"):ft.find("_REAR_GLASS_SERVICE_RE")+500]:
    ft = ft.replace(OLD, NEW, 1)
    print("OK панел", NEW)
elif 'панел' in ft[ft.find("_REAR_GLASS_SERVICE_RE"):ft.find("_REAR_GLASS_SERVICE_RE")+500]:
    print("SKIP панел already")
else:
    print("WARN панел OLD not in file", repr(OLD), OLD in ft)

# ---- 3) is_rear_glass also match панел in helper regex ----
old_is = '''    return bool(
        _REAR_GLASS_SERVICE_RE.search(t)
        or re.search(r"задн\\w*\\s+(?:стекл|крышк)", t)
    )
'''
# file:
old_is = (
    '    return bool(\n'
    '        _REAR_GLASS_SERVICE_RE.search(t)\n'
    '        or re.search(r"задн\\w*\\s+(?:стекл|крышк)", t)\n'
    '    )\n'
)
old_is = '''    return bool(
        _REAR_GLASS_SERVICE_RE.search(t)
        or re.search(r"задн\\w*\\s+(?:стекл|крышк)", t)
    )
'''.replace("\\\\", "\\")

new_is = '''    return bool(
        _REAR_GLASS_SERVICE_RE.search(t)
        or re.search(r"задн\\w*\\s+(?:стекл|крышк|панел)", t)
    )
'''.replace("\\\\", "\\")

if 'стекл|крышк|панел' not in ft:
    if old_is not in ft:
        # try finding
        i = ft.find("or re.search(r\"задн")
        print("is_rear snip", repr(ft[i:i+80]))
        raise SystemExit("is_rear pattern not found")
    ft = ft.replace(old_is, new_is, 1)
    print("OK is_rear панел")
else:
    print("SKIP is_rear")

# ---- 4) Separate-cover pitch for 14 / 14+ / 15+ ----
pitch_sep = '''
REAR_COVER_SEPARATE_NOTE = (
    "На этой модели задняя крышка/панель меняется отдельно — "
    "можно поставить оригинальную крышку в сборе, не обязательно менять корпус целиком."
)

REAR_COVER_CATALOG_PITCH = (
    "Сейчас покажу варианты задних крышек из каталога."
)

'''

if "REAR_COVER_SEPARATE_NOTE" not in ft:
    ft = ft.replace(
        "REAR_GLASS_HOUSING_PITCH = (\n"
        "    \"Надёжнее менять корпус целиком — так будет родное оригинальное заднее стекло, \"\n"
        "    \"лучше прочность и герметичность. Сейчас покажу варианты корпусов из каталога.\"\n"
        ")\n",
        "REAR_GLASS_HOUSING_PITCH = (\n"
        "    \"Надёжнее менять корпус целиком — так будет родное оригинальное заднее стекло, \"\n"
        "    \"лучше прочность и герметичность. Сейчас покажу варианты корпусов из каталога.\"\n"
        ")\n"
        + pitch_sep,
        1,
    )
    print("OK separate notes")
else:
    print("SKIP separate notes")

# ---- 5) answer_rear_glass_service_quote branching ----
old_quote_tail = '''    lines = [_format_rear_glass_price_line(model)]
    if is_one_piece_rear_glass_model(model):
        lines.append(CHINESE_REAR_GLASS_NOTE)
    lines.append(REAR_GLASS_HOUSING_PITCH)
    return {"text": " ".join(lines).strip(), "housing_model": model}
'''

new_quote_tail = '''    lines = [_format_rear_glass_price_line(model)]
    if is_one_piece_rear_glass_model(model):
        lines.append(CHINESE_REAR_GLASS_NOTE)
        lines.append(REAR_GLASS_HOUSING_PITCH)
        return {"text": " ".join(lines).strip(), "housing_model": model, "catalog": "корпус"}
    # 14 / 14 Plus / 15+ — крышка/панель отдельно, оригинал возможен без корпуса целиком
    lines.append(REAR_COVER_SEPARATE_NOTE)
    lines.append(REAR_COVER_CATALOG_PITCH)
    return {"text": " ".join(lines).strip(), "housing_model": model, "catalog": "крышка"}
'''

if 'catalog": "крышка"' not in ft and "catalog\": \"крышка\"" not in ft:
    if old_quote_tail not in ft:
        raise SystemExit("quote tail not found")
    ft = ft.replace(old_quote_tail, new_quote_tail, 1)
    print("OK quote branch")
else:
    print("SKIP quote branch")

# no-model message fix
old_nomodel = '''                "Заднее стекло/крышку меняем отдельно — ориентир по прайсу модели "
                "(на линейке 11–14 Pro/Max отдельно это неоригинал). "
                "Подскажите модель iPhone — назову сумму и сразу покажу корпуса "
                "целиком из каталога: так надёжнее."
'''
new_nomodel = '''                "Заднее стекло/крышку/панель меняем — ориентир по прайсу модели. "
                "На 11–13 и 14 Pro/Pro Max отдельно клеим только неоригинал "
                "(родное стекло — с корпусом целиком); на 14 / 14 Plus и новее "
                "крышка меняется отдельно. Подскажите модель iPhone — назову сумму "
                "и покажу подходящие лоты из каталога."
'''
if old_nomodel in ft:
    ft = ft.replace(old_nomodel, new_nomodel, 1)
    print("OK nomodel")
else:
    print("WARN nomodel")

# format line: for non-one-piece say крышки/панели
old_fmt = '''    return (
        f"Замена заднего стекла на корпусе {pretty} отдельно — "
        f"ориентир около {format_rub(price)} ₽."
    )
'''
new_fmt = '''    if is_one_piece_rear_glass_model(model):
        return (
            f"Замена заднего стекла на корпусе {pretty} отдельно — "
            f"ориентир около {format_rub(price)} ₽."
        )
    return (
        f"Замена задней крышки/панели на {pretty} — "
        f"ориентир около {format_rub(price)} ₽."
    )
'''
if "Замена задней крышки/панели на" not in ft:
    if old_fmt not in ft:
        raise SystemExit("format line not found")
    ft = ft.replace(old_fmt, new_fmt, 1)
    print("OK format line")
else:
    print("SKIP format line")

faq.write_text(ft, encoding="utf-8")

# ---- conversation_service: catalog крышка vs корпус ----
cs = Path("/root/avito-bot/app/services/conversation_service.py")
ct = cs.read_text(encoding="utf-8")

old_cs = '''        if rear_svc and rear_svc.get("text"):
            text = f"{greeting_prefix}{rear_svc['text']}"
            housing_model = rear_svc.get("housing_model")
            if housing_model:
                try:
                    results = await self.avito.search_items(
                        f"корпус {housing_model}", limit=CATALOG_SEARCH_LIMIT
                    )
                except Exception:
                    results = []
                if results:
                    lines = [
                        text,
                        "",
                        f"Вот варианты корпусов на {_format_iphone_model(housing_model)}:",
                    ]
                    for sr in results:
                        bind_info = ""
                        if sr.get("bind_status"):
                            bind_info = f" ({sr['bind_status']})"
                        lines.append(
                            f"• {sr['title']} — {sr['price']}₽{bind_info}\\n{sr['url']}"
                        )
                    text = "\\n".join(lines)
            return {"text": text}
'''
# file uses real newlines in f-strings
old_cs = '''        if rear_svc and rear_svc.get("text"):
            text = f"{greeting_prefix}{rear_svc['text']}"
            housing_model = rear_svc.get("housing_model")
            if housing_model:
                try:
                    results = await self.avito.search_items(
                        f"корпус {housing_model}", limit=CATALOG_SEARCH_LIMIT
                    )
                except Exception:
                    results = []
                if results:
                    lines = [
                        text,
                        "",
                        f"Вот варианты корпусов на {_format_iphone_model(housing_model)}:",
                    ]
                    for sr in results:
                        bind_info = ""
                        if sr.get("bind_status"):
                            bind_info = f" ({sr['bind_status']})"
                        lines.append(
                            f"• {sr['title']} — {sr['price']}₽{bind_info}\\n{sr['url']}"
                        )
                    text = "\\n".join(lines)
            return {"text": text}
'''.replace("\\\\n", "\\n")

# Read exact from file
idx = ct.find("if rear_svc and rear_svc.get(\"text\"):")
if idx < 0:
    raise SystemExit("rear_svc block not found")
# find return {"text": text} after it then chinese_vs
end = ct.find("# --- Китайское заднее стекло", idx)
old_cs_exact = ct[idx:end]
print("OLD_CS_LEN", len(old_cs_exact))

new_cs = '''if rear_svc and rear_svc.get("text"):
            text = f"{greeting_prefix}{rear_svc['text']}"
            housing_model = rear_svc.get("housing_model")
            catalog_kind = rear_svc.get("catalog") or "корпус"
            if housing_model:
                query = (
                    f"крышка {housing_model}"
                    if catalog_kind == "крышка"
                    else f"корпус {housing_model}"
                )
                try:
                    results = await self.avito.search_items(
                        query, limit=CATALOG_SEARCH_LIMIT
                    )
                except Exception:
                    results = []
                if results:
                    label = (
                        "задних крышек"
                        if catalog_kind == "крышка"
                        else "корпусов"
                    )
                    lines = [
                        text,
                        "",
                        f"Вот варианты {label} на {_format_iphone_model(housing_model)}:",
                    ]
                    for sr in results:
                        bind_info = ""
                        if sr.get("bind_status"):
                            bind_info = f" ({sr['bind_status']})"
                        lines.append(
                            f"• {sr['title']} — {sr['price']}₽{bind_info}\\n{sr['url']}"
                        )
                    text = "\\n".join(lines)
            return {"text": text}

        '''.replace("\\n", "\n")
# Wait - I need literal \n in the f-string lines.append for the message content
new_cs = '''if rear_svc and rear_svc.get("text"):
            text = f"{greeting_prefix}{rear_svc['text']}"
            housing_model = rear_svc.get("housing_model")
            catalog_kind = rear_svc.get("catalog") or "корпус"
            if housing_model:
                query = (
                    f"крышка {housing_model}"
                    if catalog_kind == "крышка"
                    else f"корпус {housing_model}"
                )
                try:
                    results = await self.avito.search_items(
                        query, limit=CATALOG_SEARCH_LIMIT
                    )
                except Exception:
                    results = []
                if results:
                    label = (
                        "задних крышек"
                        if catalog_kind == "крышка"
                        else "корпусов"
                    )
                    lines = [
                        text,
                        "",
                        f"Вот варианты {label} на {_format_iphone_model(housing_model)}:",
                    ]
                    for sr in results:
                        bind_info = ""
                        if sr.get("bind_status"):
                            bind_info = f" ({sr['bind_status']})"
                        lines.append(
                            f"• {sr['title']} — {sr['price']}₽{bind_info}\n{sr['url']}"
                        )
                    text = "\n".join(lines)
            return {"text": text}

        '''

ct = ct[:idx] + new_cs + ct[end:]
cs.write_text(ct, encoding="utf-8")
print("OK conversation_service")

# prompt tweak
lp = Path("/root/avito-bot/app/services/llm_prompts.py")
lt = lp.read_text(encoding="utf-8")
old_p = "Для iPhone 11 / 12 / 13 (все) и 14 Pro / 14 Pro Max (НЕ для обычных 14 и 14 Plus):"
if "НЕ для обычных 14 и 14 Plus и НЕ для 15" not in lt and old_p in lt:
    lt = lt.replace(
        old_p,
        "Для iPhone 11 / 12 / 13 (все) и 14 Pro / 14 Pro Max "
        "(НЕ для обычных 14 / 14 Plus и НЕ для 15 / 16 / 17 — там крышка/панель отдельно):",
        1,
    )
    # also add line after
    if "на 14 / 14 Plus / 15+" not in lt:
        lt = lt.replace(
            "Вопрос «сильная ли разница?» / «чем отличается китайское стекло от оригинала?» — отвечай по сути выше, без ухода в переклейку экрана.",
            "На iPhone 14 / 14 Plus и всей линейке 15+ задняя крышка/панель меняется отдельно "
            "(оригинал возможен без замены корпуса целиком) — не говори, что оригинал только с корпусом.\n"
            "Вопрос «сильная ли разница?» / «чем отличается китайское стекло от оригинала?» — отвечай по сути выше, без ухода в переклейку экрана.",
            1,
        )
    lp.write_text(lt, encoding="utf-8")
    print("OK prompt")
else:
    print("SKIP prompt")

print("DONE")
