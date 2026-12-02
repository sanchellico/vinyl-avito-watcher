#!/usr/bin/env python3
"""Precise SMC sensor-array decode by iPhone model (iFixit maps)."""
from pathlib import Path

P = Path("/root/avito-bot/app/services/panic_decoder.py")
WH = Path("/root/avito-bot/app/api/webhook.py")


def must(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise SystemExit(f"FAIL: {label}\n---\n{old[:220]!r}")
    return text.replace(old, new, 1)


t = P.read_text(encoding="utf-8")

if "from typing import Dict, List, Optional, Tuple" not in t:
    t = must(
        t,
        "from typing import Dict, List, Tuple\n",
        "from typing import Dict, List, Optional, Tuple\n",
        "Optional import",
    )

SMC_HELPERS = Path("/tmp/_smc_helpers_snip.py")
SMC_HELPERS.write_text(
    r'''
# --- SMC sensor array → part (iFixit / community; codes differ by model!) ---
SMC_SENSOR_MAPS = {
    "13": {
        0x1000: "фронт-датчики / proximity (TrueDepth-шлейф)",
        0x800: "нижний шлейф (разъём зарядки)",
        0x4000: "АКБ (данные / gas gauge)",
    },
    "13_mini": {
        0x1000: "фронт-датчики / proximity (TrueDepth-шлейф)",
        0x800: "нижний шлейф (разъём зарядки)",
        0x4000: "АКБ (данные / gas gauge)",
        0x400: "гироскоп на нижней плате",
    },
    "14": {
        0x100000: "нижний шлейф (разъём зарядки)",
        0x200000: "фронт-датчики / proximity",
        0x400000: "шлейф беспроводной зарядки (крышка)",
        0x500000: "АКБ (данные) — уточнять осмотром",
        0x20000: "межплатный разъём / sandwich (плата)",
    },
    "14_pro": {
        0x41: "АКБ (данные / gas gauge)",
        0x20000: "гироскоп на нижней плате",
        0x40000: "нижний шлейф (разъём зарядки)",
        0x80000: "фронт-датчики / proximity",
        0x100000: "шлейф кнопки питания",
    },
    "15": {
        0xA1: "АКБ (данные / gas gauge)",
        0x80000: "нижний шлейф (разъём зарядки / air-pressure)",
        0x100000: "фронт-датчики / proximity",
        0x200000: "шлейф беспроводной зарядки (крышка)",
    },
    "15_pro": {
        0xA1: "АКБ (данные / gas gauge)",
        0x300000: "нижний шлейф (разъём зарядки)",
        0x400000: "шлейф беспроводной зарядки (крышка)",
    },
    "16_pro": {
        3145728: "нижний шлейф (разъём зарядки)",
        0x300000: "нижний шлейф (разъём зарядки)",
    },
}

_PRODUCT_TO_FAMILY = [
    (re.compile(r"13\s*mini|iphone14,\s*4", re.I), "13_mini"),
    (re.compile(r"13\s*pro\s*max|iphone14,\s*3", re.I), "13"),
    (re.compile(r"13\s*pro(?!\s*max)|iphone14,\s*2", re.I), "13"),
    (re.compile(r"(?:^|[^\d])13(?:\s|$)|iphone14,\s*[15]\b", re.I), "13"),
    (re.compile(r"14\s*pro\s*max|iphone15,\s*3", re.I), "14_pro"),
    (re.compile(r"14\s*pro(?!\s*max)|iphone15,\s*2", re.I), "14_pro"),
    (re.compile(r"14\s*plus|iphone14,\s*8", re.I), "14"),
    (re.compile(r"(?:^|[^\d])14(?:\s|$)|iphone14,\s*7", re.I), "14"),
    (re.compile(r"15\s*pro\s*max|iphone16,\s*2", re.I), "15_pro"),
    (re.compile(r"15\s*pro(?!\s*max)|iphone16,\s*1", re.I), "15_pro"),
    (re.compile(r"15\s*plus|iphone15,\s*5", re.I), "15"),
    (re.compile(r"(?:^|[^\d])15(?:\s|$)|iphone15,\s*4", re.I), "15"),
    (re.compile(r"16\s*pro|iphone17,", re.I), "16_pro"),
    (re.compile(r"(?:^|[^\d])16(?:\s|$)", re.I), "16_pro"),
]

_SENSOR_ARRAY_RE = re.compile(
    r"sensor\s*array[^\n]{0,120}?((?:0x[0-9a-fA-F]+|\d+)(?:\s*,\s*(?:0x[0-9a-fA-F]+|\d+))*)",
    re.I,
)
_HEX_OR_DEC_RE = re.compile(r"0x[0-9a-fA-F]+|\d+")


def _parse_int_token(tok: str) -> int:
    tok = (tok or "").strip().lower()
    if tok.startswith("0x"):
        return int(tok, 16)
    return int(tok)


def extract_sensor_array_codes(blob: str) -> List[int]:
    codes: List[int] = []
    for m in _SENSOR_ARRAY_RE.finditer(blob or ""):
        for tok in _HEX_OR_DEC_RE.findall(m.group(1)):
            try:
                v = _parse_int_token(tok)
            except ValueError:
                continue
            if v and v not in codes:
                codes.append(v)
    return codes


def infer_smc_family(product: str = "", model_hint: str = "", blob: str = "") -> str:
    blob_all = f"{model_hint} {product} {blob}"
    for rx, fam in _PRODUCT_TO_FAMILY:
        if rx.search(blob_all):
            return fam
    return ""


def decode_smc_codes(codes: List[int], family: str) -> List[Tuple[int, str]]:
    table = SMC_SENSOR_MAPS.get(family) or {}
    if not table or not codes:
        return []
    known = sorted(table.keys(), reverse=True)
    results: List[Tuple[int, str]] = []
    for code in codes:
        if code in table:
            results.append((code, table[code]))
            continue
        rem = code
        parts: List[str] = []
        for k in known:
            if k and (rem & k) == k:
                parts.append(table[k])
                rem &= ~k
        if parts and rem == 0:
            results.append((code, " + ".join(parts)))
        elif parts:
            results.append(
                (code, " + ".join(parts) + f" (+ неизвестный остаток 0x{rem:X})")
            )
        else:
            results.append((code, f"неизвестный код для этой модели (0x{code:X})"))
    return results


def build_smc_hit(
    blob: str,
    *,
    product: str = "",
    model_hint: str = "",
) -> Optional[PanicHit]:
    if not re.search(r"SMC\s+PANIC|SMC\s+BSC|sensor\s*array", blob or "", re.I):
        return None
    codes = extract_sensor_array_codes(blob)
    family = infer_smc_family(product, model_hint, blob)
    decoded = decode_smc_codes(codes, family) if family else []

    if decoded:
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
            "1) Смотрите указанный шлейф/узел и коннектор на плате.\n"
            "2) Отключение датчика панику не снимает — нужен исправный сенсор.\n"
            "3) Если заведомо исправный шлейф не помог — разъём/плата (часто после залития).",
        )

    code_s = ", ".join(f"0x{c:X}" for c in codes) if codes else "не разобран"
    return PanicHit(
        "SMC PANIC (датчик / sensor array)",
        "Шлейф с обязательным датчиком — уточните модель для точного кода",
        f"Коды sensor array: {code_s}. Без точной модели (13/14/15 Pro…) "
        "один hex означает разные шлейфы. Напишите модель — сопоставлю точнее.",
        "средняя",
        "1) Сообщите модель iPhone.\n"
        "2) Частые узлы: нижний шлейф, фронт/proximity, wireless coil, АКБ.\n"
        "3) Не меняйте всё подряд — сначала шлейф по коду.",
    )


''',
    encoding="utf-8",
)

if "SMC_SENSOR_MAPS" not in t:
    snip = SMC_HELPERS.read_text(encoding="utf-8")
    t = must(
        t,
        "# Order matters: first match wins for overlapping patterns.\n_RULES:",
        snip + "# Order matters: first match wins for overlapping patterns.\n_RULES:",
        "insert smc helpers",
    )
    print("OK helpers")
else:
    print("helpers exist")

t = must(
    t,
    '''def decode_panic_text(text: str, *, source: str = "текст") -> str:
    fields = extract_panic_fields(text)
    hits = match_rules(fields.get("blob") or text)
    return format_diagnosis(fields, hits, source=source)
''',
    '''def decode_panic_text(
    text: str,
    *,
    source: str = "текст",
    model_hint: str = "",
) -> str:
    fields = extract_panic_fields(text)
    blob = fields.get("blob") or text
    hits = match_rules(blob)
    smc = build_smc_hit(
        blob,
        product=fields.get("product") or "",
        model_hint=model_hint or "",
    )
    if smc:
        hits = [h for h in hits if "SMC" not in (h.family or "").upper()]
        hits.insert(0, smc)
        hits = hits[:3]
        if model_hint and not fields.get("product"):
            fields["product"] = model_hint.strip()
    return format_diagnosis(fields, hits, source=source)
''',
    "decode_panic_text",
)

t = must(
    t,
    '''async def decode_panic_image(image_bytes: bytes) -> str:
    text = await ocr_image_yandex(image_bytes)
    if not text or len(text) < 15:
        return (
            "Не смог прочитать текст со скрина. "
            "Пришлите файл <code>panic-full-…ips</code> или скопируйте PanicString текстом "
            "с подписью /panic."
        )
    body = decode_panic_text(text, source="фото (OCR)")
''',
    '''async def decode_panic_image(
    image_bytes: bytes,
    *,
    model_hint: str = "",
) -> str:
    text = await ocr_image_yandex(image_bytes)
    if not text or len(text) < 15:
        return (
            "Не смог прочитать текст со скрина. "
            "Пришлите файл <code>panic-full-…ips</code> или скопируйте PanicString текстом "
            "с подписью /panic."
        )
    body = decode_panic_text(text, source="фото (OCR)", model_hint=model_hint)
''',
    "decode_panic_image",
)

P.write_text(t, encoding="utf-8")
print("OK panic_decoder")

# webhook: pass model hint
wh = WH.read_text(encoding="utf-8")
needle = "        try:\n            html_reply = await decode_panic_image(raw)\n"
if "decode_panic_image(raw, model_hint=" in wh:
    print("webhook already")
elif needle not in wh:
    raise SystemExit(f"FAIL webhook needle\n{wh[wh.find('decode_panic_image'):wh.find('decode_panic_image')+120]!r}")
else:
    wh = wh.replace(
        needle,
        '''        model_hint = ""
        try:
            from sqlalchemy import select as _sel
            from app.models import Conversation as _Conv, Message as _Msg
            import re as _re_model

            _crow = await session.execute(
                _sel(_Conv).where(_Conv.avito_chat_id == chat_id)
            )
            _cobj = _crow.scalar_one_or_none()
            if _cobj:
                _mrows = await session.execute(
                    _sel(_Msg.content, _Msg.direction)
                    .where(_Msg.conversation_id == _cobj.id)
                    .order_by(_Msg.created_at.desc())
                    .limit(25)
                )
                _model_re = _re_model.compile(
                    r"iphone\\s*(?:se\\s*)?(?:\\d{1,2}|x|xr|xs)"
                    r"(?:\\s*pro)?(?:\\s*max)?(?:\\s*plus)?(?:\\s*mini)?|"
                    r"\\b(?:13|14|15|16)\\s*pro\\s*max\\b|"
                    r"\\b(?:13|14|15|16)\\s*pro\\b|"
                    r"\\b(?:13|14|15|16)\\s*mini\\b|"
                    r"\\b(?:13|14|15|16)\\s*plus\\b",
                    _re_model.I,
                )
                for _content, _dir in _mrows.fetchall():
                    if (_dir or "").upper() != "IN":
                        continue
                    _mm = _model_re.search(_content or "")
                    if _mm:
                        model_hint = _mm.group(0)
                        break
        except Exception as _e:
            logger.warning("panic_model_hint_failed", error=str(_e))

        try:
            html_reply = await decode_panic_image(raw, model_hint=model_hint)
''',
        1,
    )
    WH.write_text(wh, encoding="utf-8")
    print("OK webhook")

print("DONE")
