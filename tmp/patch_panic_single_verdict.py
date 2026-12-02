#!/usr/bin/env python3
"""Panic decode: one clear fault + one part, no three-option hedge."""
from pathlib import Path

P = Path("/root/avito-bot/app/services/panic_decoder.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}\n{old[:240]!r}")
    return text.replace(old, new, 1)


t = P.read_text(encoding="utf-8")

# 1) When SMC mapped precisely — ONLY that hit
t = must(
    t,
    """    if smc:
        hits = [h for h in hits if "SMC" not in (h.family or "").upper()]
        hits.insert(0, smc)
        hits = hits[:3]
        if model_hint and not fields.get("product"):
            fields["product"] = model_hint.strip()
    return format_diagnosis(fields, hits, source=source)
""",
    """    if smc:
        # Точный код+модель → только один вердикт, без «три варианта»
        precise = "датчик по коду" in (smc.family or "").lower()
        if precise:
            hits = [smc]
        else:
            hits = [h for h in hits if "SMC" not in (h.family or "").upper()]
            hits.insert(0, smc)
            hits = hits[:1]
        if model_hint and not fields.get("product"):
            fields["product"] = model_hint.strip()
    elif hits:
        # Одна главная семья — не тройной список
        hits = hits[:1]
    return format_diagnosis(fields, hits, source=source)
""",
    "single hit in decode",
)

# 2) format_diagnosis: assertive single verdict
t = must(
    t,
    """    if not hits:
        lines.append(
            "\\n⚠️ По известным шаблонам точного совпадения нет.\\n"
            "Пришлите фрагмент с <code>panicString</code> текстом или более чёткий скрин.\\n"
            "Общие частые причины ребутов без явного кода: нижний шлейф, АКБ, фронт-датчики."
        )
        return "\\n".join(lines)

    lines.append("\\n<b>Что вероятнее всего</b>:")
    for i, h in enumerate(hits, 1):
        lines.append(
            f"\\n{i}) <b>{_tg_escape(h.family)}</b> · уверенность: {h.confidence}\\n"
            f"→ Менять/смотреть: <b>{_tg_escape(h.likely)}</b>\\n"
            f"{_tg_escape(h.detail)}\\n"
            f"<i>Шаги:</i>\\n{_tg_escape(h.steps)}"
        )
    lines.append(
        "\\n⚠️ Это ориентир для сервиса, не 100% приговор. "
        "Один PanicString бывает у нескольких неисправностей."
    )
    return "\\n".join(lines)
""",
    """    if not hits:
        lines.append(
            "\\n⚠️ По известным шаблонам точного совпадения нет.\\n"
            "Пришлите фрагмент с <code>panicString</code> текстом или более чёткий скрин.\\n"
            "Нужны PanicString и модель iPhone — без этого деталь не назвать однозначно."
        )
        return "\\n".join(lines)

    h = hits[0]
    precise = (
        "датчик по коду" in (h.family or "").lower()
        or (h.confidence or "") == "высокая"
    )
    if precise:
        lines.append("\\n<b>Ошибка</b>: " + _tg_escape(h.family))
        lines.append(
            "<b>Неисправная деталь</b>: <b>" + _tg_escape(h.likely) + "</b>"
        )
        lines.append(_tg_escape(h.detail))
        if h.steps:
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(h.steps))
        lines.append(
            "\\n⚠️ Вердикт по коду из лога для указанной модели. "
            "Если замена указанной детали не снимет панику — смотреть "
            "коннектор/плату (часто после залития)."
        )
    else:
        lines.append("\\n<b>Ошибка</b>: " + _tg_escape(h.family))
        lines.append(
            "<b>Неисправная деталь</b>: <b>" + _tg_escape(h.likely) + "</b>"
        )
        lines.append(_tg_escape(h.detail))
        if h.steps:
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(h.steps))
        lines.append(
            "\\n⚠️ Ориентир по шаблону лога; для SMC лучше прислать "
            "sensor array + модель."
        )
    return "\\n".join(lines)
""",
    "format single verdict",
)

# 3) One primary sensor part + assertive steps (no «частое кандидаты»)
t = must(
    t,
    '''    if decoded:
        lines = [f"0x{code:X} → {part}" for code, part in decoded]
        parts_join = "; ".join(p for _, p in decoded)
        notes: List[str] = []
        low = parts_join.lower()
        if "фронт" in low:
            notes.append(
                "Фронт-датчики: при замене может слететь True Tone; Face ID "
                "обычно сохраняется на iOS 15.2+ при корректной сборке."
            )
        if "беспровод" in low or "крышк" in low:
            notes.append(
                "Датчик wireless на крышке сериализован — чужая крышка без "
                "Repair Assistant снова даст панику."
            )
        if "акб" in low:
            notes.append(
                "АКБ: проверить разъём данных; после замены возможен жёлтый статус "
                "без конфигурации."
            )
        detail = f"SMC BSC, группа «{family}». " + " | ".join(lines)
        if notes:
            detail += " " + " ".join(notes)
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            "1) Смотрите указанный шлейф/узел и коннектор на плате.\\n"
            "2) Отключение датчика панику не снимает — нужен исправный сенсор.\\n"
            "3) Если заведомо исправный шлейф не помог — разъём/плата (часто после залития).",
        )
''',
    '''    if decoded:
        # Один код → одна деталь (первый известный сенсор — главный вердикт)
        primary_code, primary_part = decoded[0]
        parts_join = primary_part
        line = f"0x{primary_code:X} → {primary_part}"
        notes: List[str] = []
        low = primary_part.lower()
        if "фронт" in low:
            notes.append(
                "Фронт-датчики: при замене может слететь True Tone; Face ID "
                "обычно сохраняется на iOS 15.2+ при корректной сборке."
            )
        if "беспровод" in low or "крышк" in low:
            notes.append(
                "Датчик wireless на крышке сериализован — чужая крышка без "
                "Repair Assistant снова даст панику."
            )
        if "акб" in low:
            notes.append(
                "АКБ: проверить разъём данных; после замены возможен жёлтый статус "
                "без конфигурации."
            )
        detail = f"SMC BSC, группа «{family}». {line}."
        if notes:
            detail += " " + " ".join(notes)
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            "Менять именно эту деталь (и проверить её коннектор на плате). "
            "Просто отключить датчик нельзя — паника останется. "
            "Если новый исправный шлейф не помог — неисправен разъём/плата.",
        )
''',
    "smc single part",
)

P.write_text(t, encoding="utf-8")
print("OK panic_decoder")

# 4) FAQ follow-up: «что в итоге?» / «нижний или беспроводная?» after diagnosis
faq = FAQ.read_text(encoding="utf-8")
if "def answer_panic_verdict_followup" not in faq:
    block = '''
_PANIC_VERDICT_FOLLOWUP_RE = re.compile(
    r"что\\s+в\\s+итог|так\\s+что\\s+в\\s+итог|итого\\s*\\?|"
    r"какая\\s+детал|что\\s+менят|что\\s+менять|что\\s+чинить|"
    r"нижний\\s+или|беспроводн\\w*\\s+или|фронт\\w*\\s+или|"
    r"это\\s+шлейф|какая\\s+ошибк|вердикт",
    re.IGNORECASE,
)

_PANIC_VERDICT_MARKERS = (
    "неисправная деталь",
    "smc panic",
    "глянул по скрину",
    "расшифровка panic",
    "датчик по коду",
)


def answer_panic_verdict_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После расшифровки клиент спрашивает «что в итоге?» — повторить одну деталь."""
    msg = _t(message or "")
    if not msg or not _PANIC_VERDICT_FOLLOWUP_RE.search(msg):
        return None
    last = ""
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        c = m.get("content") or ""
        cl = _t(c)
        if any(x in cl for x in _PANIC_VERDICT_MARKERS):
            last = c
            break
        break
    if not last:
        return None
    # Extract «Неисправная деталь: …» or «Менять/смотреть: …» or «→ …»
    m = re.search(
        r"[Нн]еисправная\\s+деталь\\s*:\\s*(.+?)(?:\\n|$)",
        last,
    )
    if not m:
        m = re.search(
            r"Менять/смотреть\\s*:\\s*(.+?)(?:\\n|$)",
            last,
        )
    if not m:
        m = re.search(
            r"0x[0-9A-Fa-f]+\\s*→\\s*(.+?)(?:\\s*\\|\\s*|\\n|$)",
            last,
        )
    part = (m.group(1) if m else "").strip()
    # strip html leftovers
    part = re.sub(r"<[^>]+>", "", part).strip(" .;")
    if not part or len(part) > 180:
        # fallback: first line with →
        m2 = re.search(r"→\\s*(.+?)(?:\\n|$)", last)
        part = (m2.group(1) if m2 else "").strip()
        part = re.sub(r"<[^>]+>", "", part).strip(" .;")
    if not part:
        return None
    err = ""
    me = re.search(r"[Оо]шибка\\s*:\\s*(.+?)(?:\\n|$)", last)
    if me:
        err = re.sub(r"<[^>]+>", "", me.group(1)).strip()
    if err:
        return (
            f"По логу однозначно: {err}. "
            f"Неисправная деталь — {part}. "
            "Другие шлейфы по этому коду не рассматриваем."
        )
    return (
        f"По логу неисправная деталь одна — {part}. "
        "Не «на выбор из трёх»: менять нужно её."
    )


'''
    # Insert before CAMERA_DIAGNOSTIC or after answer_reboot_cause
    if "def answer_reboot_cause_question" in faq:
        # after reboot cause block ends at answer_flex - insert before flex
        faq = must(
            faq,
            "def answer_flex_reboot_question(\n",
            block + "def answer_flex_reboot_question(\n",
            "insert verdict followup",
        )
    else:
        raise SystemExit("no flex anchor")
    FAQ.write_text(faq, encoding="utf-8")
    print("OK faq")
else:
    print("faq already")

cs = CS.read_text(encoding="utf-8")
if "answer_panic_verdict_followup" not in cs:
    cs = must(
        cs,
        "    answer_reboot_cause_question,\n",
        "    answer_reboot_cause_question,\n"
        "    answer_panic_verdict_followup,\n",
        "cs import",
    )
    cs = must(
        cs,
        "        # --- Почему перезагружается / удалённая диагностика ---\n"
        "        reboot_cause = answer_reboot_cause_question(\n"
        "            current_message, history=history\n"
        "        )\n"
        "        if reboot_cause:\n"
        '            return {"text": f"{greeting_prefix}{reboot_cause}"}\n',
        "        # --- Уточнение после расшифровки panic: одна деталь ---\n"
        "        panic_verdict = answer_panic_verdict_followup(\n"
        "            current_message, history=history\n"
        "        )\n"
        "        if panic_verdict:\n"
        '            return {"text": f"{greeting_prefix}{panic_verdict}"}\n'
        "\n"
        "        # --- Почему перезагружается / удалённая диагностика ---\n"
        "        reboot_cause = answer_reboot_cause_question(\n"
        "            current_message, history=history\n"
        "        )\n"
        "        if reboot_cause:\n"
        '            return {"text": f"{greeting_prefix}{reboot_cause}"}\n',
        "cs wire",
    )
    CS.write_text(cs, encoding="utf-8")
    print("OK cs")
else:
    print("cs already")

print("DONE")
