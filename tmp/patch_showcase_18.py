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
    '''def format_catalog_line(catalog_line: str) -> str:
    m = _PRICE_DOT_TAIL.search(catalog_line)
    if not m:
        return catalog_line
    price = m.group(1)
    name = catalog_line[: m.start()].strip()
    # normalize short "18 Pro" / "18 Pro Max" labels
    if re.match(r"^18\\s+Pro\\b", name, re.I) and not name.lower().startswith("iphone"):
        name = "iPhone " + name
    return f"{name} - {price}₽"
''',
    '''def format_catalog_line(catalog_line: str) -> str:
    m = _PRICE_DOT_TAIL.search(catalog_line)
    if not m:
        return catalog_line
    price = m.group(1)
    name = catalog_line[: m.start()].strip()
    name = re.sub(r"\\s*\\+\\s*$", "", name)
    name = re.sub(r"\\s+$", "", name)
    # normalize short "18 Pro" / "18 Pro Max" labels
    if re.match(r"^18\\s+Pro\\b", name, re.I) and not name.lower().startswith("iphone"):
        name = "iPhone " + name
    return f"{name} - {price}₽"


def _bucket_iphone18(line: str) -> str:
    low = line.lower()
    if "duo" in low:
        return "duo"
    if "pro max" in low or re.search(r"18\\s*pm\\b", low):
        return "pm"
    if re.search(r"(?:^|\\s)18\\s+pro\\b", low) or low.startswith("18 pro"):
        return "pro"
    return "other"


def pick_iphone18_showcase(catalog: list[str], *, total: int = 4) -> list[str]:
    """Prefer mix Duo / 18 Pro / 18 PM, then fill randomly."""
    if len(catalog) < total:
        raise RuntimeError(
            f"need {total} Duo/18 Pro/18 PM lines, found {len(catalog)}"
        )
    buckets = {"duo": [], "pro": [], "pm": [], "other": []}
    for x in catalog:
        buckets[_bucket_iphone18(x)].append(x)
    picked: list[str] = []
    for key in ("duo", "pro", "pm"):
        if buckets[key] and len(picked) < total:
            picked.append(random.choice(buckets[key]))
    used = set(picked)
    rest = [x for x in catalog if x not in used]
    while len(picked) < total and rest:
        choice = random.choice(rest)
        picked.append(choice)
        rest = [x for x in rest if x != choice]
    random.shuffle(picked)
    return picked
''',
    "format+pick",
)

must(
    "    stock_showcase = [format_catalog_line(x) for x in pick_random(catalog, 4)]\n",
    "    stock_showcase = [format_catalog_line(x) for x in pick_iphone18_showcase(catalog, total=4)]\n",
    "call pick18",
)

p.write_text(t, encoding="utf-8")
print("OK")
