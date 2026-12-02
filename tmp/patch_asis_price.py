#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/price_bot/sync_parts_iphone_showcase.py")
t = p.read_text(encoding="utf-8")


def must(old, new, label):
    global t
    if old not in t:
        raise SystemExit(f"FAIL: {label}")
    t = t.replace(old, new, 1)


must(
    '''_PRICE_SPACE_TAIL = re.compile(
    r"(\\d{1,3}(?:\\s\\d{3})+|\\d{4,6})\\s*([\\U0001F1E0-\\U0001F1FF]{2})?\\s*$"
)
''',
    '''_PRICE_SPACE_TAIL = re.compile(
    r"(?:([\\U0001F1E0-\\U0001F1FF]{2})\\s+)?"
    r"(\\d{1,3}(?:\\s\\d{3})+|\\d{4,6})\\s*(?:₽|р)?\\s*$",
    re.IGNORECASE,
)
''',
    "price space",
)

must(
    '''def format_asis_line(asis_line: str) -> str:
    """Drop ASIS+ tag; format like parts channel device lines."""
    clean = re.sub(r"\\s*\\(?\\s*asis\\s*\\+\\s*\\)?\\s*", "", asis_line, flags=re.I).strip()
    m = _PRICE_SPACE_TAIL.search(clean)
    if not m:
        return clean
    price = _adjust_price(m.group(1))
    flag = (m.group(2) or "").strip()
    name = clean[: m.start()].strip()
    if flag:
        return f"{name} - {price}₽ {flag}"
    return f"{name} - {price}₽"
''',
    '''def format_asis_line(asis_line: str) -> str:
    """Drop ASIS+ tag; format like parts channel device lines."""
    clean = re.sub(r"\\s*\\(?\\s*asis\\s*\\+\\s*\\)?\\s*", "", asis_line, flags=re.I).strip()
    m = _PRICE_SPACE_TAIL.search(clean)
    if not m:
        return clean
    flag = (m.group(1) or "").strip()
    price = _adjust_price(m.group(2))
    name = clean[: m.start()].strip()
    fm = re.search(r"([\\U0001F1E0-\\U0001F1FF]{2})\\s*$", name)
    if fm:
        flag = flag or fm.group(1)
        name = name[: fm.start()].strip()
    if flag:
        return f"{name} - {price}₽ {flag}"
    return f"{name} - {price}₽"
''',
    "format asis",
)

p.write_text(t, encoding="utf-8")
print("OK")
