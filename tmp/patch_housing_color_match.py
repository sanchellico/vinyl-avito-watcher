#!/usr/bin/env python3
"""Fix housing color match: цвет-field first; no false 'прекрасное'→красный."""
from pathlib import Path

faq = Path("/root/avito-bot/app/services/faq_rules.py")
ft = faq.read_text(encoding="utf-8")

old_map = '''_HOUSING_COLOR_MAP = {
    "красный": [
        r"красн", r"\\bred\\b", r"(?:product|product)?red", r"красный",
    ],
    "чёрный": [
        r"чёрн", r"черн", r"\\bblack\\b", r"midnight", r"space\\s*black",
        r"графит", r"graphite",
    ],
    "белый": [
        r"бел(?!ый\\s+шум)", r"\\bwhite\\b", r"starlight", r"серебрист",
        r"silver", r"серебр",
    ],
    "синий": [
        r"син(?:ий|его|яя|юю|ие)", r"\\bblue\\b", r"голуб", r"sierra",
    ],
    "зелёный": [
        r"зелён", r"зелен", r"\\bgreen\\b", r"alpine",
    ],
    "золотой": [
        r"золот", r"\\bgold\\b",
    ],
    "розовый": [
        r"розов", r"\\bpink\\b",
    ],
    "фиолетовый": [
        r"фиолет", r"\\bpurple\\b", r"deep\\s*purple",
    ],
    "титан": [
        r"титан", r"titanium", r"natural\\s*titanium",
    ],
    "серый": [
        r"серый|серого|серая|серое", r"space\\s*gray", r"space\\s*grey",
    ],
}
'''

new_map = '''_HOUSING_COLOR_MAP = {
    # (?<![а-яё]) — не цеплять «прекрасное» / «окрас» ложно
    "красный": [
        r"(?<![а-яё])красн",
        r"\\bproduct\\s*red\\b",
        r"\\(product\\)\\s*red",
        r"productred",
        r"\\bred\\b",
    ],
    "чёрный": [
        r"(?<![а-яё])чёрн",
        r"(?<![а-яё])черн",
        r"\\bblack\\b",
        r"midnight",
        r"space\\s*black",
        r"графит",
        r"graphite",
    ],
    "белый": [
        r"(?<![а-яё])бел(?!ый\\s+шум)",
        r"\\bwhite\\b",
        r"starlight",
        r"серебрист",
        r"\\bsilver\\b",
        r"серебр",
    ],
    "синий": [
        r"(?<![а-яё])син(?:ий|его|яя|юю|ие|им)",
        r"\\bblue\\b",
        r"голуб",
        r"sierra\\s*blue",
        r"\\bsierra\\b",
    ],
    "зелёный": [
        r"(?<![а-яё])зелён",
        r"(?<![а-яё])зелен",
        r"\\bgreen\\b",
        r"alpine\\s*green",
        r"\\balpine\\b",
    ],
    "золотой": [
        r"(?<![а-яё])золот",
        r"\\bgold\\b",
    ],
    "розовый": [
        r"(?<![а-яё])розов",
        r"\\bpink\\b",
    ],
    "фиолетовый": [
        r"(?<![а-яё])фиолет",
        r"\\bpurple\\b",
        r"deep\\s*purple",
    ],
    "титан": [
        r"титан",
        r"titanium",
        r"natural\\s*titanium",
    ],
    "серый": [
        r"(?<![а-яё])сер(?:ый|ого|ая|ое|ые)",
        r"space\\s*gray",
        r"space\\s*grey",
    ],
}
'''

if "(?<![а-яё])красн" not in ft:
    if old_map not in ft:
        raise SystemExit("color map not found exactly — check file")
    ft = ft.replace(old_map, new_map, 1)
    print("OK color map")
else:
    print("SKIP color map")

old_match = '''def _listing_matches_color(title: str, description: str, color: str) -> bool:
    if not color or color not in _HOUSING_COLOR_MAP:
        return False
    blob = _t(f"{title or ''} {description or ''}")
    if not blob:
        return False
    for pat in _HOUSING_COLOR_MAP[color]:
        if re.search(pat, blob, re.IGNORECASE):
            return True
    return False
'''

new_match = '''_COLOR_FIELD_RE = re.compile(
    r"цвет\\s*[-–—:=]\\s*([a-zA-Zа-яА-ЯёЁ()\\s\\-]{2,40})",
    re.IGNORECASE,
)


def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text or "")


def _color_from_field(blob: str) -> Optional[str]:
    """Parse «цвет - красный» / «цвет: product red» → canonical name."""
    plain = _t(_strip_html(blob))
    m = _COLOR_FIELD_RE.search(plain)
    if not m:
        return None
    val = (m.group(1) or "").strip()
    # cut trailing price boilerplate
    val = re.split(r"цена|заводск|это\\s+именно|для\\s+продаж", val, maxsplit=1)[0]
    val = val.strip(" .,-–—")
    for name, pats in _HOUSING_COLOR_MAP.items():
        for pat in pats:
            if re.search(pat, val, re.IGNORECASE):
                return name
    return None


def _listing_matches_color(title: str, description: str, color: str) -> bool:
    if not color or color not in _HOUSING_COLOR_MAP:
        return False
    raw = f"{title or ''} {description or ''}"
    blob = _t(_strip_html(raw))
    if not blob:
        return False
    # 1) Явное поле «цвет - …» — главный источник
    field = _color_from_field(raw)
    if field:
        return field == color
    # 2) Иначе паттерны по всей карточке (с lookbehind против «прекрасное»)
    for pat in _HOUSING_COLOR_MAP[color]:
        if re.search(pat, blob, re.IGNORECASE):
            return True
    return False


def list_housing_colors_in_results(
    results: List[Dict[str, Any]],
) -> List[str]:
    """Unique canonical colors found in catalog rows (for «красного нет, есть …»)."""
    found: List[str] = []
    for sr in results or []:
        raw = f"{sr.get('title') or ''} {sr.get('description') or ''}"
        c = _color_from_field(raw)
        if not c:
            blob = _t(_strip_html(raw))
            for name, pats in _HOUSING_COLOR_MAP.items():
                if any(re.search(p, blob, re.I) for p in pats):
                    c = name
                    break
        if c and c not in found:
            found.append(c)
    return found
'''

if "_color_from_field" not in ft:
    if old_match not in ft:
        raise SystemExit("listing_matches_color not found")
    ft = ft.replace(old_match, new_match, 1)
    print("OK match + field parse")
else:
    print("SKIP match")

old_fmt_note = '''    if color and not any_match:
        lines.insert(1, HOUSING_COLOR_NONE_NOTE)
    elif color and any_match:
        lines.insert(1, f"С цветом «{color}» сначала:")
    return "\\n".join(lines).strip()
'''
# real newlines in file
old_fmt_note = """    if color and not any_match:
        lines.insert(1, HOUSING_COLOR_NONE_NOTE)
    elif color and any_match:
        lines.insert(1, f\"С цветом «{color}» сначала:\")
    return \"\\n\".join(lines).strip()
"""

# Read exact from current format function end
if "list_housing_colors_in_results" in ft and "Красного" not in ft:
    pass

# Replace HOUSING_COLOR_NONE usage in format_housing_catalog_block
needle = '''    if color and not any_match:
        lines.insert(1, HOUSING_COLOR_NONE_NOTE)
    elif color and any_match:
        lines.insert(1, f"С цветом «{color}» сначала:")
'''
if needle not in ft:
    # try after our earlier shorter header
    needle2 = '    if color and not any_match:\n        lines.insert(1, HOUSING_COLOR_NONE_NOTE)\n'
    if needle2 not in ft:
        raise SystemExit("none note insert not found")
    # get following elif line
    i = ft.find(needle2)
    print("nearby", repr(ft[i:i+200]))
    raise SystemExit("exact none-note block mismatch")

replacement = '''    if color and not any_match:
        avail = list_housing_colors_in_results(results)
        avail_s = ", ".join(avail) if avail else ""
        miss = (
            f"С цветом «{color}» сейчас в каталоге не вижу."
            + (f" По описаниям есть: {avail_s}." if avail_s else "")
            + " Ниже варианты по модели — гляньте:"
        )
        lines.insert(1, miss)
    elif color and any_match:
        lines.insert(1, f"С цветом «{color}»:")
'''
ft = ft.replace(needle, replacement, 1)
print("OK miss message")

# Prefer color matches only when any_match — if matches exist, show ONLY matches (user wants the one red)
old_loop = '''    ranked = rank_housing_results_by_color(results, color)
    lines = [HOUSING_CATALOG_INTRO]
    any_match = False
    for sr in ranked[: max(1, int(max_items or 4))]:
'''
new_loop = '''    ranked = rank_housing_results_by_color(results, color)
    matched = [sr for sr in ranked if sr.get("color_match")]
    # Если цвет найден — шлём только его (обычно 1–2 лота), не разбавляя другими
    show = matched[: max(1, int(max_items or 4))] if matched else ranked[: max(1, int(max_items or 4))]
    lines = [HOUSING_CATALOG_INTRO]
    any_match = bool(matched)
    for sr in show:
'''
if "matched = [sr for sr in ranked" not in ft:
    if old_loop not in ft:
        raise SystemExit("format loop head not found")
    ft = ft.replace(old_loop, new_loop, 1)
    print("OK show only color matches")
else:
    print("SKIP show only")

faq.write_text(ft, encoding="utf-8")
print("DONE")
