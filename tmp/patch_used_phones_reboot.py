#!/usr/bin/env python3
"""Fix: «айфон ребутит» matched used-phones via substring «бу» inside ребут."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")

faq = FAQ.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}\n{old[:200]!r}")
    return text.replace(old, new, 1)


old_re = '''_USED_PHONES_ASK_RE = re.compile(
    r"(?:"
    r"(?:б/?\\s*у|бу|подержанн\\w*|б\\s*у)\\s*"
    r"(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,30}"
    r"(?:б/?\\s*у|бу|подержанн\\w*)"
    r"|цел\\w*\\s+(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:готов\\w*|собран\\w*)\\s+(?:телефон|смартфон|айфон)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,40}"
    r"(?:в\\s+продаж|прода[её]т|на\\s+продаж|в\\s+наличи|есть\\s+ли)"
    r"|(?:есть|имеете|прода[её]те?|покаж|скин|подбер|интересу)."
    r"{0,50}(?:телефон|смартфон|айфон)\\w*"
    r")",
    re.IGNORECASE,
)
'''

new_re = '''# «бу» только как отдельное слово — иначе «ребутит» → ложное «б/у телефоны»
_USED_PHONE_BU_RE = r"(?:б/?\\s*у|\\bбу\\b|подержанн\\w*|б\\s*у)"

_USED_PHONES_ASK_RE = re.compile(
    r"(?:"
    rf"{_USED_PHONE_BU_RE}\\s*"
    r"(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,30}"
    rf"{_USED_PHONE_BU_RE}"
    r"|цел\\w*\\s+(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:готов\\w*|собран\\w*)\\s+(?:телефон|смартфон|айфон)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,40}"
    r"(?:в\\s+продаж|прода[её]т|на\\s+продаж|в\\s+наличи|есть\\s+ли)"
    r"|(?:есть|имеете|прода[её]те?|покаж|скин|подбер|интересу)."
    r"{0,50}(?:телефон|смартфон|айфон)\\w*"
    r")",
    re.IGNORECASE,
)
'''

# Use string without rf for writing - build carefully
new_re = (
    '# «бу» только как отдельное слово — иначе «ребутит» → ложное «б/у телефоны»\n'
    '_USED_PHONE_BU_RE = r"(?:б/?\\s*у|\\\\bбу\\\\b|подержанн\\\\w*|б\\\\s*у)"\n'
    '\n'
    '_USED_PHONES_ASK_RE = re.compile(\n'
    '    r"(?:"\n'
    '    rf"{_USED_PHONE_BU_RE}\\\\s*"\n'
    '    r"(?:телефон|смартфон|айфон|iphone)\\\\w*"\n'
    '    r"|(?:телефон|смартфон|айфон|iphone)\\\\w*.{0,30}"\n'
    '    rf"{_USED_PHONE_BU_RE}"\n'
    '    r"|цел\\\\w*\\\\s+(?:телефон|смартфон|айфон|iphone)\\\\w*"\n'
    '    r"|(?:готов\\\\w*|собран\\\\w*)\\\\s+(?:телефон|смартфон|айфон)\\\\w*"\n'
    '    r"|(?:телефон|смартфон|айфон|iphone)\\\\w*.{0,40}"\n'
    '    r"(?:в\\\\s+продаж|прода[её]т|на\\\\s+продаж|в\\\\s+наличи|есть\\\\s+ли)"\n'
    '    r"|(?:есть|имеете|прода[её]те?|покаж|скин|подбер|интересу)."\n'
    '    r"{0,50}(?:телефон|смартфон|айфон)\\\\w*"\n'
    '    r")",\n'
    '    re.IGNORECASE,\n'
    ')\n'
)

# Simpler: write the whole block as normal Python source without rf
new_re = '''_USED_PHONES_ASK_RE = re.compile(
    r"(?:"
    # б/у / бу как отдельное слово (не «ребутит»)
    r"(?:б/?\\s*у|\\bбу\\b|подержанн\\w*|б\\s*у)\\s*"
    r"(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,30}"
    r"(?:б/?\\s*у|\\bбу\\b|подержанн\\w*|б\\s*у)"
    r"|цел\\w*\\s+(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:готов\\w*|собран\\w*)\\s+(?:телефон|смартфон|айфон)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,40}"
    r"(?:в\\s+продаж|прода[её]т|на\\s+продаж|в\\s+наличи|есть\\s+ли)"
    r"|(?:есть|имеете|прода[её]те?|покаж|скин|подбер|интересу)."
    r"{0,50}(?:телефон|смартфон|айфон)\\w*"
    r")",
    re.IGNORECASE,
)
'''

faq = must(faq, old_re, new_re, "used phones regex")

# Symptom guard — диагностика/ребут не про продажу телефонов
old_fn = '''def is_used_phones_stock_ask(message: str) -> bool:
    """Клиент спрашивает про б/у / целые телефоны в продаже (не запчасть)."""
    t = _t(message or "").strip()
    if not t or len(t) > 400:
        return False
    if _USED_PHONES_PART_GUARD_RE.search(t):
        # «телефон» в «для телефона» при запросе запчасти — не наш кейс
        return False
    if not _USED_PHONES_ASK_RE.search(t):
        return False
'''

new_fn = '''_USED_PHONES_FAULT_GUARD_RE = re.compile(
    r"ребут|перезагруз|boot\\s*loop|не\\s+включа|не\\s+работ|"
    r"сломал|разбит|упал|утоп|залит|face\\s*id|нет\\s+сети|"
    r"диагност|panic|помоги|починить|отремонт|чин[ия]",
    re.IGNORECASE,
)


def is_used_phones_stock_ask(message: str) -> bool:
    """Клиент спрашивает про б/у / целые телефоны в продаже (не запчасть)."""
    t = _t(message or "").strip()
    if not t or len(t) > 400:
        return False
    if _USED_PHONES_PART_GUARD_RE.search(t):
        # «телефон» в «для телефона» при запросе запчасти — не наш кейс
        return False
    if _USED_PHONES_FAULT_GUARD_RE.search(t):
        # «айфон ребутит» / «помоги с айфоном» — не витрина б/у
        return False
    if not _USED_PHONES_ASK_RE.search(t):
        return False
'''

faq = must(faq, old_fn, new_fn, "fault guard")

# Expand service listing detector for diagnostic lot
old_svc = '''    if re.search(
        r"ремонт\\w*.{0,50}выезд|выезд.{0,40}ремонт|"
        r"выездн\\w*\\s+ремонт|ремонт\\w*\\s+на\\s+дому|"
        r"ремонт\\w*.{0,30}face\\s*id|сложн\\w*\\s+ремонт",
        t,
    ):
        return True
    # «Ремонт iPhone…» без типа запчасти в названии
    if re.search(r"^ремонт\\b", t) and not _detect_part_type(title):
        return True
    return False
'''

new_svc = '''    if re.search(
        r"ремонт\\w*.{0,50}выезд|выезд.{0,40}ремонт|"
        r"выездн\\w*\\s+ремонт|ремонт\\w*\\s+на\\s+дому|"
        r"ремонт\\w*.{0,30}face\\s*id|сложн\\w*\\s+ремонт|"
        r"диагност\\w*|panic[- ]?full|причин\\w*\\s+ребут",
        t,
    ):
        return True
    # «Ремонт iPhone…» без типа запчасти в названии
    if re.search(r"^ремонт\\b", t) and not _detect_part_type(title):
        return True
    return False
'''
faq = must(faq, old_svc, new_svc, "service listing diag")

FAQ.write_text(faq, encoding="utf-8")
print("OK faq")

# Skip used-phones dump on service/diagnostic listings unless explicit buy
if "is_service_repair_listing(title" not in cs[
    cs.find("is_used_phones_stock_ask") - 200 : cs.find("is_used_phones_stock_ask") + 80
]:
    # ensure import
    if "is_service_repair_listing," not in cs.split("from app.services.faq_rules import")[1][:2500]:
        # already imported somewhere?
        if "is_service_repair_listing" not in cs[:4000]:
            cs = must(
                cs,
                "    is_used_phones_stock_ask,\n",
                "    is_used_phones_stock_ask,\n"
                "    is_service_repair_listing,\n",
                "import service listing",
            )
    cs = must(
        cs,
        "        # --- Б/У / целые телефоны в продаже → «сейчас посмотрю» + подборка ---\n"
        "        if is_used_phones_stock_ask(current_message):\n",
        "        # --- Б/У / целые телефоны в продаже → «сейчас посмотрю» + подборка ---\n"
        "        if is_used_phones_stock_ask(current_message) and not is_service_repair_listing(\n"
        "            title, description\n"
        "        ):\n",
        "skip on service listing",
    )
    CS.write_text(cs, encoding="utf-8")
    print("OK cs")
else:
    print("cs already")

print("DONE")
