#!/usr/bin/env python3
from pathlib import Path

P = Path("/root/avito-bot/app/services/panic_decoder.py")
t = P.read_text(encoding="utf-8")

# steps: no catalog spam
t = t.replace(
    "Просто «нижний шлейф наугад» при mic2/Prs/TG — ошибка. Напишите «где взять» — скину ссылки из каталога.",
    "Просто «нижний шлейф наугад» при mic2/Prs/TG — ошибка.",
    1,
)
t = t.replace(
    "Напишите «где взять» или «сколько стоит» — пришлю ссылки из каталога.",
    "Менять узел сенсора, проверить коннектор.",
    2,
)

old_fmt_sig = """def format_diagnosis(
    fields: Dict[str, str],
    hits: List[PanicHit],
    *,
    source: str = "текст",
) -> str:
    lines: List[str] = [
        "🔍 <b>Расшифровка panic-лога</b>",
        f"Источник: {source}",
    ]
"""

new_fmt_sig = """def format_diagnosis(
    fields: Dict[str, str],
    hits: List[PanicHit],
    *,
    source: str = "текст",
    for_avito: bool = False,
) -> str:
    if for_avito:
        lines: List[str] = ["🔍 <b>По panic-логу</b>"]
    else:
        lines = [
            "🔍 <b>Расшифровка panic-лога</b>",
            f"Источник: {source}",
        ]
"""

if old_fmt_sig not in t:
    raise SystemExit("format sig missing")
t = t.replace(old_fmt_sig, new_fmt_sig, 1)

# panic string only for admin/TG
old_ps = """    ps = (fields.get("panic_string") or "").strip()
    if ps:
        short = ps.replace("\\n", " ")
        if len(short) > 280:
            short = short[:280] + "…"
        lines.append(f"\\n<b>PanicString</b>:\\n<code>{_tg_escape(short)}</code>")
"""
new_ps = """    ps = (fields.get("panic_string") or "").strip()
    if ps and not for_avito:
        short = ps.replace("\\n", " ")
        if len(short) > 280:
            short = short[:280] + "…"
        lines.append(f"\\n<b>PanicString</b>:\\n<code>{_tg_escape(short)}</code>")
"""
if old_ps not in t:
    raise SystemExit("ps block missing")
t = t.replace(old_ps, new_ps, 1)

# remove catalog footer + shorten avito disclaimer
old_precise_end = """        if h.steps:
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(h.steps))
        lines.append(
            "\\n💬 Напишите «где взять» или «сколько стоит» — пришлю ссылки на деталь в каталоге."
        )
        lines.append(
            "\\n⚠️ Вердикт по коду из лога для указанной модели. "
            "Если замена указанной детали не снимет панику — смотреть "
            "коннектор/плату (часто после залития)."
        )
"""
new_precise_end = """        if h.steps:
            steps = h.steps
            if for_avito:
                steps = steps.split("\\n")[0].strip()
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(steps))
        if not for_avito:
            lines.append(
                "\\n⚠️ Вердикт по коду из лога для указанной модели. "
                "Если замена указанной детали не снимет панику — смотреть "
                "коннектор/плату (часто после залития)."
            )
"""
if old_precise_end not in t:
    raise SystemExit("precise end missing")
t = t.replace(old_precise_end, new_precise_end, 1)

# non-precise branch: skip long disclaimer for avito
old_soft_end = """        if h.steps:
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(h.steps))
        lines.append(
            "\\n⚠️ Ориентир по шаблону лога; для SMC лучше прислать "
            "sensor array + модель."
        )
"""
new_soft_end = """        if h.steps:
            steps = h.steps
            if for_avito:
                steps = steps.split("\\n")[0].strip()
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(steps))
        if not for_avito:
            lines.append(
                "\\n⚠️ Ориентир по шаблону лога; для SMC лучше прислать "
                "sensor array + модель."
            )
"""

if old_soft_end not in t:
    raise SystemExit("soft end missing")
t = t.replace(old_soft_end, new_soft_end, 1)

# skip redundant detail on avito for named sensors
old_detail_precise = """        lines.append(
            "<b>Неисправная деталь</b>: <b>" + _tg_escape(h.likely) + "</b>"
        )
        lines.append(_tg_escape(h.detail))
        if h.steps:
            steps = h.steps
            if for_avito:
                steps = steps.split("\\n")[0].strip()
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(steps))
        if not for_avito:
            lines.append(
                "\\n⚠️ Вердикт по коду из лога для указанной модели. "
"""

# Need to patch the precise block to skip detail for avito when likely is informative
# Find and replace the precise if block's detail line only
t = t.replace(
    """    if precise:
        lines.append("\\n<b>Ошибка</b>: " + _tg_escape(h.family))
        lines.append(
            "<b>Неисправная деталь</b>: <b>" + _tg_escape(h.likely) + "</b>"
        )
        lines.append(_tg_escape(h.detail))
""",
    """    if precise:
        lines.append("\\n<b>Ошибка</b>: " + _tg_escape(h.family))
        lines.append(
            "<b>Неисправная деталь</b>: <b>" + _tg_escape(h.likely) + "</b>"
        )
        if not for_avito or len(h.detail or "") < 120:
            lines.append(_tg_escape(h.detail))
""",
    1,
)

t = t.replace(
    """        lines.append(
            "<b>Неисправная деталь</b>: <b>" + _tg_escape(h.likely) + "</b>"
        )
        lines.append(_tg_escape(h.detail))
        if h.steps:
            steps = h.steps
            if for_avito:
                steps = steps.split("\\n")[0].strip()
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(steps))
        if not for_avito:
            lines.append(
                "\\n⚠️ Ориентир по шаблону лога; для SMC лучше прислать "
                "sensor array + модель."
            )
""",
    """        lines.append(
            "<b>Неисправная деталь</b>: <b>" + _tg_escape(h.likely) + "</b>"
        )
        if not for_avito:
            lines.append(_tg_escape(h.detail))
        if h.steps:
            steps = h.steps
            if for_avito:
                steps = steps.split("\\n")[0].strip()
            lines.append("<i>Что делать:</i>\\n" + _tg_escape(steps))
        if not for_avito:
            lines.append(
                "\\n⚠️ Ориентир по шаблону лога; для SMC лучше прислать "
                "sensor array + модель."
            )
""",
    1,
)

old_decode = """def decode_panic_text(
    text: str,
    *,
    source: str = "текст",
    model_hint: str = "",
) -> str:
"""
new_decode = """def decode_panic_text(
    text: str,
    *,
    source: str = "текст",
    model_hint: str = "",
    for_avito: bool = False,
) -> str:
"""
t = t.replace(old_decode, new_decode, 1)

t = t.replace(
    "    return format_diagnosis(fields, hits, source=source)\n",
    "    return format_diagnosis(fields, hits, source=source, for_avito=for_avito)\n",
    1,
)

P.write_text(t, encoding="utf-8")
print("OK panic_decoder")

WH = Path("/root/avito-bot/app/api/webhook.py")
wh = WH.read_text(encoding="utf-8")
old_wh = """        plain = diagnosis_for_avito(html_reply)
        if diagnosis_needs_model(html_reply) and ocr_text:
"""
new_wh = """        from app.services.panic_decoder import decode_panic_text as _decode_panic_text

        plain = diagnosis_for_avito(
            _decode_panic_text(
                ocr_text or "",
                source="фото (OCR)",
                model_hint=model_hint or "",
                for_avito=True,
            )
            if ocr_text
            else html_reply
        )
        if diagnosis_needs_model(html_reply) and ocr_text:
"""
if old_wh not in wh:
    raise SystemExit("webhook block missing")
WH.write_text(wh.replace(old_wh, new_wh, 1), encoding="utf-8")
print("OK webhook")

CS = Path("/root/avito-bot/app/services/conversation_service.py")
cs = CS.read_text(encoding="utf-8")
old_cs = """                _html = decode_panic_text(
                    current_message,
                    source="текст Avito",
                    model_hint=_hint,
                )
                _plain = diagnosis_for_avito(_html)
"""
new_cs = """                _html = decode_panic_text(
                    current_message,
                    source="текст Avito",
                    model_hint=_hint,
                )
                _plain = diagnosis_for_avito(
                    decode_panic_text(
                        current_message,
                        source="текст Avito",
                        model_hint=_hint,
                        for_avito=True,
                    )
                )
"""
if old_cs not in cs:
    raise SystemExit("cs panic text block missing")
CS.write_text(cs.replace(old_cs, new_cs, 1), encoding="utf-8")
print("OK conversation_service")

import py_compile
py_compile.compile(str(P), doraise=True)
py_compile.compile(str(WH), doraise=True)
py_compile.compile(str(CS), doraise=True)
print("DONE")