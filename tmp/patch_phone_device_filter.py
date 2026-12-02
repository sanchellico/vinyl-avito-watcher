#!/usr/bin/env python3
"""Tighten whole-phone detection: only real devices, not parts in «Телефоны»."""
from pathlib import Path
import re
import py_compile

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
AVITO = Path("/root/avito-bot/app/services/avito_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


faq = FAQ.read_text(encoding="utf-8")
m = re.search(
    r"def is_phone_listing\(category: str = \"\", title: str = \"\"\) -> bool:.*?"
    r"(?=\n\n# --- Б/У / целые телефоны)",
    faq,
    re.S,
)
if not m:
    raise SystemExit("is_phone_listing block not found before USED_PHONES")

new_phone_listing = '''def is_phone_listing(category: str = "", title: str = "") -> bool:
    """True for whole devices (iPhone/смартфон), not spare parts.

    Avito sheet «Телефоны» often contains parts — never trust category alone.
    Whole phones look like «iPhone 13 Pro, 128 ГБ, SIM + eSIM».
    """
    t = (title or "").strip()
    if not t:
        return False
    if _PHONE_TITLE_PART_BLOCK_RE.search(t):
        return False
    # Title starts with device brand/model (not «Дисплей iPhone…»)
    if not re.match(
        r"^(?:iphone|айфон|samsung|galaxy|xiaomi|redmi|pixel|honor|realme|"
        r"телефон|смартфон)\\b",
        t,
        re.IGNORECASE,
    ):
        return False
    # Storage / SIM markers typical for device listings
    if re.search(
        r"\\d+\\s*(?:гб|gb)|\\besim\\b|sim\\s*\\+\\s*esim|\\besim\\b",
        t,
        re.IGNORECASE,
    ):
        return True
    # Category phone + device title without obvious part words
    if PHONE_CATEGORY_RE.search(category or ""):
        return True
    return False
'''

FAQ.write_text(faq[: m.start()] + new_phone_listing + faq[m.end() :], encoding="utf-8")
print("OK is_phone_listing")

# Expand part block for typos / small parts
must_replace(
    FAQ,
    '''_PHONE_TITLE_PART_BLOCK_RE = re.compile(
    r"дисплей|экран|аккумулятор|\\bакб\\b|батаре|камер|корпус|шлейф|крышк|"
    r"плат[аы]|разъ[её]м|стекл|тачскрин|динамик|вибро|антенн|кнопк|"
    r"симов|sim[\\s-]?лоток|зарядк|кабел|чехол|плёнк|пленк|адаптер|"
    r"программатор|инструмент|контроллер",
    re.IGNORECASE,
)
''',
    '''_PHONE_TITLE_PART_BLOCK_RE = re.compile(
    r"дисплей|дислпей|экран|аккумулятор|\\bакб\\b|батаре|камер|корпус|шлейф|крышк|"
    r"плат[аы]|разъ[её]м|стекл|тачскрин|динамик|вибро|антенн|кнопк|"
    r"симов|sim[\\s-]?лоток|зарядк|кабел|чехол|плёнк|пленк|адаптер|"
    r"программатор|инструмент|контроллер|"
    r"скотч|винт|желез|микрофон|вспышк|лидар|коннектор|при[её]мник|"
    r"\\bрама\\b|средн\\w*\\s+част|ремонт|выезд|з/?у\\b|зарядн|"
    r"запчаст|модул",
    re.IGNORECASE,
)
''',
    "part_block_expand",
)

# Simplify list_phone_devices filter — rely on is_phone_listing
must_replace(
    AVITO,
    '''            out = []
            for item in rows:
                title = item.title or ""
                category = item.category or ""
                if not is_phone_listing(category, title):
                    continue
                # Prefer phone categories; still allow title-detected devices
                cat_l = category.lower()
                if "телефон" not in cat_l and "iphone" not in title.lower() and "айфон" not in title.lower():
                    continue
                url = item.url or (
''',
    '''            out = []
            for item in rows:
                title = item.title or ""
                category = item.category or ""
                if not is_phone_listing(category, title):
                    continue
                url = item.url or (
''',
    "avito_filter_simplify",
)

for p in (FAQ, AVITO):
    py_compile.compile(str(p), doraise=True)
    print(f"COMPILE_OK {p.name}")
