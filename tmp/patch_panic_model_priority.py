#!/usr/bin/env python3
"""Trust log product code + SMC board target over OCR 'iPhone 11' / client hint."""
from pathlib import Path

P = Path("/root/avito-bot/app/services/panic_decoder.py")
t = P.read_text(encoding="utf-8")


def must(old: str, new: str, label: str) -> None:
    global t
    if old not in t:
        raise SystemExit(f"FAIL {label}\n{old[:220]!r}")
    t = t.replace(old, new, 1)
    print("OK", label)


must(
    '''_PRODUCT_TO_FAMILY = [
    (re.compile(r"17\\s*air|iphone18,\\s*4", re.I), "17_air"),
    (re.compile(r"17\\s*pro\\s*max|iphone18,\\s*[23]", re.I), "17_pro"),
    (re.compile(r"17\\s*pro(?!\\s*max)|iphone18,\\s*1", re.I), "17_pro"),
    (re.compile(r"(?:^|[^\\d])17(?:\\s|$)", re.I), "17_pro"),
    (re.compile(r"16\\s*pro\\s*max|iphone17,\\s*2", re.I), "16_pro"),
    (re.compile(r"16\\s*pro(?!\\s*max)|iphone17,\\s*1", re.I), "16_pro"),
    (re.compile(r"16\\s*plus|iphone17,\\s*4", re.I), "16"),
    (re.compile(r"16\\s*e\\b|iphone17,\\s*5", re.I), "16"),
    (re.compile(r"(?:^|[^\\d])16(?:\\s|$)|iphone17,\\s*3", re.I), "16"),
    (re.compile(r"15\\s*pro\\s*max|iphone16,\\s*2", re.I), "15_pro"),
    (re.compile(r"15\\s*pro(?!\\s*max)|iphone16,\\s*1", re.I), "15_pro"),
    (re.compile(r"15\\s*plus|iphone15,\\s*5", re.I), "15"),
    (re.compile(r"(?:^|[^\\d])15(?:\\s|$)|iphone15,\\s*4", re.I), "15"),
    (re.compile(r"14\\s*pro\\s*max|iphone15,\\s*3", re.I), "14_pro"),
    (re.compile(r"14\\s*pro(?!\\s*max)|iphone15,\\s*2", re.I), "14_pro"),
    (re.compile(r"14\\s*plus|iphone14,\\s*8", re.I), "14"),
    (re.compile(r"(?:^|[^\\d])14(?:\\s|$)|iphone14,\\s*7", re.I), "14"),
    (re.compile(r"13\\s*mini|iphone14,\\s*4", re.I), "13_mini"),
    (re.compile(r"13\\s*pro\\s*max|iphone14,\\s*3", re.I), "13"),
    (re.compile(r"13\\s*pro(?!\\s*max)|iphone14,\\s*2", re.I), "13"),
    (re.compile(r"(?:^|[^\\d])13(?:\\s|$)|iphone14,\\s*[15]\\b", re.I), "13"),
]
''',
    '''# Board id from «target/d94/target.cpp» — надёжнее OCR «iPhone 11» в списке аналитики.
_BOARD_TO_FAMILY = [
    (re.compile(r"target\\s*/\\s*d23\\b|\\bd23ap\\b", re.I), "17_air"),
    (re.compile(r"target\\s*/\\s*v53\\b|\\bv53ap\\b|target\\s*/\\s*v54\\b|\\bv54ap\\b", re.I), "17_pro"),
    (re.compile(r"target\\s*/\\s*d93\\b|\\bd93ap\\b|target\\s*/\\s*d94\\b|\\bd94ap\\b", re.I), "16_pro"),
    (re.compile(r"target\\s*/\\s*d47\\b|\\bd47ap\\b|target\\s*/\\s*d48\\b|\\bd48ap\\b|target\\s*/\\s*v59\\b", re.I), "16"),
    (re.compile(r"target\\s*/\\s*d83\\b|\\bd83ap\\b|target\\s*/\\s*d84\\b|\\bd84ap\\b", re.I), "15_pro"),
    (re.compile(r"target\\s*/\\s*d37\\b|\\bd37ap\\b|target\\s*/\\s*d38\\b|\\bd38ap\\b", re.I), "15"),
    (re.compile(r"target\\s*/\\s*d73\\b|\\bd73ap\\b|target\\s*/\\s*d74\\b|\\bd74ap\\b", re.I), "14_pro"),
    (re.compile(r"target\\s*/\\s*d27\\b|\\bd27ap\\b|target\\s*/\\s*d28\\b|\\bd28ap\\b", re.I), "14"),
    (re.compile(r"target\\s*/\\s*d16\\b|\\bd16ap\\b", re.I), "13_mini"),
    (re.compile(r"target\\s*/\\s*d63\\b|\\bd63ap\\b|target\\s*/\\s*d64\\b|\\bd64ap\\b|"
                 r"target\\s*/\\s*d17\\b|\\bd17ap\\b", re.I), "13"),
]

# product code → marketing (для ответа клиенту)
_PRODUCT_CODE_LABEL = {
    "iphone12,1": "iPhone 11",
    "iphone12,3": "iPhone 11 Pro",
    "iphone12,5": "iPhone 11 Pro Max",
    "iphone13,1": "iPhone 12 mini",
    "iphone13,2": "iPhone 12",
    "iphone13,3": "iPhone 12 Pro",
    "iphone13,4": "iPhone 12 Pro Max",
    "iphone14,2": "iPhone 13 Pro",
    "iphone14,3": "iPhone 13 Pro Max",
    "iphone14,4": "iPhone 13 mini",
    "iphone14,5": "iPhone 13",
    "iphone14,7": "iPhone 14",
    "iphone14,8": "iPhone 14 Plus",
    "iphone15,2": "iPhone 14 Pro",
    "iphone15,3": "iPhone 14 Pro Max",
    "iphone15,4": "iPhone 15",
    "iphone15,5": "iPhone 15 Plus",
    "iphone16,1": "iPhone 15 Pro",
    "iphone16,2": "iPhone 15 Pro Max",
    "iphone17,1": "iPhone 16 Pro",
    "iphone17,2": "iPhone 16 Pro Max",
    "iphone17,3": "iPhone 16",
    "iphone17,4": "iPhone 16 Plus",
    "iphone17,5": "iPhone 16e",
    "iphone18,1": "iPhone 17 Pro",
    "iphone18,2": "iPhone 17 Pro Max",
    "iphone18,3": "iPhone 17",
    "iphone18,4": "iPhone Air",
}

_PRODUCT_TO_FAMILY = [
    # Сначала точные product codes / имена — НЕ голый «17» из iPhone17,2 в чужом контексте
    (re.compile(r"iphone18,\\s*4|17\\s*air", re.I), "17_air"),
    (re.compile(r"iphone18,\\s*[12]|17\\s*pro", re.I), "17_pro"),
    (re.compile(r"iphone17,\\s*[12]|16\\s*pro", re.I), "16_pro"),
    (re.compile(r"iphone17,\\s*[345]|16\\s*(?:plus|e)\\b|(?:^|[^\\d])16(?:\\s|$)", re.I), "16"),
    (re.compile(r"iphone16,\\s*[12]|15\\s*pro", re.I), "15_pro"),
    (re.compile(r"iphone15,\\s*[45]|15\\s*plus|(?:^|[^\\d])15(?:\\s|$)", re.I), "15"),
    (re.compile(r"iphone15,\\s*[23]|14\\s*pro", re.I), "14_pro"),
    (re.compile(r"iphone14,\\s*[78]|14\\s*plus|(?:^|[^\\d])14(?:\\s|$)", re.I), "14"),
    (re.compile(r"iphone14,\\s*4|13\\s*mini", re.I), "13_mini"),
    (re.compile(r"iphone14,\\s*[2351]|13\\s*pro|(?:^|[^\\d])13(?:\\s|$)", re.I), "13"),
]

_LEGACY_NAME_RE = re.compile(
    r"iphone\\s*(?:se\\s*)?(?:11|12|x|xr|xs)(?:\\s*pro)?(?:\\s*max)?(?:\\s*plus)?(?:\\s*mini)?",
    re.I,
)
''',
    "board + family maps",
)

must(
    '''def infer_smc_family(product: str = "", model_hint: str = "", blob: str = "") -> str:
    blob_all = f"{model_hint} {product} {blob}"
    for rx, fam in _PRODUCT_TO_FAMILY:
        if rx.search(blob_all):
            return fam
    return ""
''',
    '''def _family_from_text(source: str) -> str:
    if not source:
        return ""
    for rx, fam in _BOARD_TO_FAMILY:
        if rx.search(source):
            return fam
    for rx, fam in _PRODUCT_TO_FAMILY:
        if rx.search(source):
            return fam
    return ""


def infer_smc_family(product: str = "", model_hint: str = "", blob: str = "") -> str:
    # Приоритет: board target → product code из лога → blob → model_hint клиента.
    # Нельзя давать «iPhone 11» из подсказки/OCR-мусора перебить iPhone17,2 / d94.
    for kind, source in (("product", product), ("blob", blob), ("hint", model_hint)):
        fam = _family_from_text(source or "")
        if not fam:
            continue
        # Клиент сказал 11/12: у SMC hex-таблиц для ≤12 нет — hint игнорируем
        if kind == "hint" and _LEGACY_NAME_RE.search(model_hint or ""):
            if re.search(r"SMC\\s+PANIC|sensor\\s*array", f"{product} {blob}", re.I):
                continue
        return fam
    return ""


def product_display_name(product: str) -> str:
    if not product:
        return ""
    key = re.sub(r"\\s+", "", product).lower()
    return _PRODUCT_CODE_LABEL.get(key) or product
''',
    "infer priority",
)

must(
    '''_PRODUCT_RE = re.compile(
    r'"product"\\s*:\\s*"(iPhone[^"]+)"|'
    r"\\b(iPhone\\d+,\\d+)\\b|"
    r"(iPhone\\s*(?:SE\\s*)?(?:\\d{1,2}|X|XR|XS)(?:\\s*Pro)?(?:\\s*Max)?(?:\\s*Plus)?(?:\\s*mini)?)",
    re.I,
)
''',
    '''_PRODUCT_CODE_RE = re.compile(
    r'"product"\\s*:\\s*"(iPhone\\d+,\\d+)"|'
    r"\\b(iPhone\\d+,\\d+)\\b|"
    r"product\\s*:\\s*(iPhone\\d+,\\d+)",
    re.I,
)
_PRODUCT_NAME_RE = re.compile(
    r"iPhone\\s*(?:SE\\s*)?(?:\\d{1,2}|X|XR|XS)"
    r"(?:\\s*Pro)?(?:\\s*Max)?(?:\\s*Plus)?(?:\\s*mini)?(?:\\s*Air)?",
    re.I,
)
_PRODUCT_RE = _PRODUCT_CODE_RE  # alias for older call sites
''',
    "product regex",
)

must(
    '''def extract_panic_fields(text: str) -> Dict[str, str]:
    raw = text or ""
    product = ""
    m = _PRODUCT_RE.search(raw)
    if m:
        product = next((g for g in m.groups() if g), "") or ""
    panic = ""
''',
    '''def extract_panic_fields(text: str) -> Dict[str, str]:
    raw = text or ""
    product = ""
    # 1) строгий product code (iPhone17,2) — не маркетинговое «iPhone 11» из списка файлов
    m = _PRODUCT_CODE_RE.search(raw)
    if m:
        product = next((g for g in m.groups() if g), "") or ""
    if not product:
        # 2) имя только если нет кода; не брать 11/12, если в тексте уже есть SMC+target/dXX
        m2 = _PRODUCT_NAME_RE.search(raw)
        if m2:
            name = m2.group(0)
            if _LEGACY_NAME_RE.search(name) and re.search(
                r"SMC\\s+PANIC|target\\s*/\\s*[dv]\\d+", raw, re.I
            ):
                name = ""
            product = name
    panic = ""
''',
    "extract fields",
)

# Show friendly name in format_diagnosis
must(
    '''    if fields.get("product"):
        lines.append(f"Модель (product): <code>{_tg_escape(fields['product'])}</code>")
''',
    '''    if fields.get("product"):
        disp = product_display_name(fields["product"])
        if disp and disp.lower() != (fields.get("product") or "").lower():
            lines.append(
                f"Модель: <code>{_tg_escape(disp)}</code> "
                f"(product <code>{_tg_escape(fields['product'])}</code>)"
            )
        else:
            lines.append(
                f"Модель (product): <code>{_tg_escape(fields['product'])}</code>"
            )
''',
    "format model label",
)

# Tighten SEP: not a flex guess for 11-line
must(
    '''        PanicHit(
            "SEP (Secure Enclave)",
            "Плата (SEP) / иногда Face ID шлейф при сопутствующих ошибках",
            "Сбой Secure Enclave.",
            "средняя",
            "Часто логика платы. Face ID/TrueDepth проверяйте отдельно, если в логе Pearl/H11ISP.",
        ),
''',
    '''        PanicHit(
            "SEP (Secure Enclave)",
            "материнская плата (SEP)",
            "Сбой Secure Enclave — это не «шлейф 11-й линейки» и не датчик из Missing sensor. "
            "Обычно логика платы; шлейф Face ID — только если рядом Pearl/H11ISP.",
            "высокая",
            "Смотреть плату (SEP). Не менять нижний/фронт наугад по гайдам для mic/Prs.",
        ),
''',
    "sep tighten",
)

P.write_text(t, encoding="utf-8")
print("DONE")
