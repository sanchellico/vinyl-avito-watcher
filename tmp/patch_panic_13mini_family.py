#!/usr/bin/env python3
"""iPhone14,4 must map to 13_mini, not «14» from iphone14 substring."""
from pathlib import Path

P = Path("/root/avito-bot/app/services/panic_decoder.py")
t = P.read_text(encoding="utf-8")

old = """_PRODUCT_TO_FAMILY = [
    # Сначала точные product codes / имена — НЕ голый «17» из iPhone17,2 в чужом контексте
    (re.compile(r"iphone18,\\s*4|17\\s*air", re.I), "17_air"),
    (re.compile(r"iphone18,\\s*[12]|17\\s*pro", re.I), "17_pro"),
    (re.compile(r"iphone17,\\s*[12]|16\\s*pro", re.I), "16_pro"),
    (re.compile(r"iphone17,\\s*[345]|16\\s*(?:plus|e)\\b|(?:^|[^\\d])16(?:\\s|$)", re.I), "16"),
    (re.compile(r"iphone16,\\s*[12]|15\\s*pro", re.I), "15_pro"),
    (re.compile(r"iphone15,\\s*[45]|15\\s*plus|(?:^|[^\\d])15(?:\\s|$)", re.I), "15"),
    (re.compile(r"iphone15,\\s*[23]|14\\s*pro", re.I), "14_pro"),
    (re.compile(r"iphone14,\\s*[78]|14\\s*plus|\\biphone\\s*14\\b(?!\\s*pro)", re.I), "14"),
    (re.compile(r"iphone14,\\s*4|13\\s*mini", re.I), "13_mini"),
    (re.compile(r"iphone14,\\s*[2351]|13\\s*pro|(?:^|[^\\d])13(?:\\s|$)", re.I), "13"),
]"""

new = """# Точный product code → family (важнее regex: iPhone14,4 ≠ «14»)
_PRODUCT_CODE_FAMILY = {
    "iphone14,4": "13_mini",
    "iphone14,5": "13",
    "iphone14,2": "13_pro",
    "iphone14,3": "13_pro",
    "iphone14,7": "14",
    "iphone14,8": "14",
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
    (re.compile(r"iphone14,\\s*4|13\\s*mini", re.I), "13_mini"),
    (re.compile(r"iphone14,\\s*[78]|14\\s*plus|\\biphone\\s*14\\b(?!\\s*pro)(?![,\\d])", re.I), "14"),
    (re.compile(r"iphone14,\\s*[2351]|13\\s*pro|(?:^|[^\\d])13(?:\\s|$)", re.I), "13"),
]"""

if "_PRODUCT_CODE_FAMILY" not in t:
    if old not in t:
        raise SystemExit("FAIL product family block")
    t = t.replace(old, new, 1)
    print("OK product table")
else:
    print("SKIP product table")

old_fn = (
    'def _family_from_text(source: str) -> str:\n'
    '    if not source:\n'
    '        return ""\n'
    '    for rx, fam in _BOARD_TO_FAMILY:\n'
    '        if rx.search(source):\n'
    '            return fam\n'
    '    for rx, fam in _PRODUCT_TO_FAMILY:\n'
    '        if rx.search(source):\n'
    '            return fam\n'
    '    return ""\n'
)
new_fn = (
    'def _family_from_text(source: str) -> str:\n'
    '    if not source:\n'
    '        return ""\n'
    '    pc = re.search(r"iphone\\d+,\\s*\\d+", source, re.I)\n'
    '    if pc:\n'
    '        key = re.sub(r"\\s+", "", pc.group(0)).lower()\n'
    '        fam = _PRODUCT_CODE_FAMILY.get(key)\n'
    '        if fam:\n'
    '            return fam\n'
    '    for rx, fam in _BOARD_TO_FAMILY:\n'
    '        if rx.search(source):\n'
    '            return fam\n'
    '    for rx, fam in _PRODUCT_TO_FAMILY:\n'
    '        if rx.search(source):\n'
    '            return fam\n'
    '    return ""\n'
)

if "pc = re.search" in t and "_PRODUCT_CODE_FAMILY.get" in t:
    print("SKIP family fn")
elif old_fn not in t:
    raise SystemExit("FAIL _family_from_text block")
else:
    t = t.replace(old_fn, new_fn, 1)
    print("OK family fn")

P.write_text(t, encoding="utf-8")
print("WROTE")