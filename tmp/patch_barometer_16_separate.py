#!/usr/bin/env python3
"""iPhone 16+: barometer is a separate air-pressure module, not on bottom flex."""
from pathlib import Path

DEC = Path("/root/avito-bot/app/services/panic_decoder.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")


def must(path: Path, old: str, new: str, label: str) -> None:
    t = path.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"FAIL {label}\n{old[:220]!r}")
    path.write_text(t.replace(old, new, 1), encoding="utf-8")
    print("OK", label)


# 16_pro: 0x300000 = air-pressure module; 0x200000 = charge port (Repair Wiki)
must(
    DEC,
    '''    # iPhone 16 Pro / Pro Max — Repair Wiki: 3145728/2097152 = charge port
    "16_pro": {
        0xA9: "АКБ (данные / gas gauge)",
        169: "АКБ (данные / gas gauge)",
        0x200000: "барометр",
        2097152: "барометр",
        0x300000: "барометр",
        3145728: "барометр",
        0x400000: "микросхема беспроводной зарядки (под SIM)",
        4194304: "микросхема беспроводной зарядки (под SIM)",
    },
''',
    '''    # iPhone 16 Pro / Pro Max — Repair Wiki:
    # 0x300000 = air-pressure module (отдельный, НЕ на нижнем шлейфе);
    # 0x200000 = charging port flex (часто рядом с барометром в логах).
    "16_pro": {
        0xA9: "АКБ (данные / gas gauge)",
        169: "АКБ (данные / gas gauge)",
        0x200000: "нижний шлейф (разъём зарядки)",
        2097152: "нижний шлейф (разъём зарядки)",
        0x300000: "барометр",
        3145728: "барометр",
        0x400000: "микросхема беспроводной зарядки (под SIM)",
        4194304: "микросхема беспроводной зарядки (под SIM)",
    },
''',
    "16_pro codes",
)

# SMC steps: generation-aware tip for barometer
must(
    DEC,
    '''        if "барометр" in low or "компас" in low:
            steps = (
                "В логе указан этот датчик — его и смотреть. "
                "Если напишете «что менять» или «какой шлейф» — "
                "подскажу узел и скину ссылку из каталога."
            )
''',
    '''        if "барометр" in low:
            if family in ("16", "16_pro", "17_pro", "17_air"):
                steps = (
                    "На 16+ барометр — отдельный модуль давления (не на нижнем шлейфе). "
                    "Если напишете «что менять» — подскажу и скину ссылку из каталога."
                )
            else:
                steps = (
                    "В логе — барометр (на этих моделях он на нижнем шлейфе). "
                    "Если напишете «что менять» — подскажу и скину ссылку."
                )
        elif "компас" in low:
            steps = (
                "В логе указан этот датчик — его и смотреть. "
                "Если напишете «что менять» — подскажу узел и скину ссылку из каталога."
            )
''',
    "smc barometer steps",
)

# AOP steps — keep generic, catalog/model will clarify
must(
    DEC,
    '            "В логе — барометр. Если спросите, что менять — подскажу узел и скину ссылку.",',
    '            "В логе — барометр. Если спросите, что менять — подскажу узел под вашу модель и скину ссылку.",',
    "AOP steps",
)

# FAQ: model gen helper + catalog query
must(
    FAQ,
    '''def panic_part_to_catalog_query(model: str, part: str) -> Optional[str]:
    # Map diagnosed part to Avito catalog search query.
    model_s = (model or "").strip()
    model_s = re.sub(r"iphone\\s*", "iphone ", model_s, flags=re.I).strip()
    part_l = _t(part or "")
    if not part_l:
        return None

    def q(piece: str) -> str:
        piece = piece.strip()
        if model_s:
            return f"{piece} {model_s}".strip()
        return piece

    if re.search(r"фронт|proximity|truedepth|true\\s*depth|датчик\\w*\\s+приближ", part_l):
        return q("верхний шлейф")
    if re.search(r"беспровод|wireless|крышк", part_l):
        return q("крышка")
    if re.search(r"нижн|зарядк|барометр|air-pressure|системн|разъ[её]м", part_l):
        return q("нижний шлейф")
''',
    '''def model_has_separate_barometer(model: str) -> bool:
    """iPhone 16 / 17: барометр отдельный модуль, не узел нижнего шлейфа."""
    t = _t(model or "")
    if not t:
        return False
    if re.search(r"iphone1[7-9],|iphone18,", t):
        return True
    if re.search(r"\\b1[6-9]\\b|\\bair\\b", t) and "iphone" in t:
        # «16», «16 Pro», «17», Air — не 15/14
        if re.search(r"\\b1[1-5]\\b", t):
            return False
        return True
    if re.search(r"(?:^|[^\\d])1[6-9](?:\\s|$)|iphone\\s*air", t):
        return True
    return False


def panic_part_to_catalog_query(model: str, part: str) -> Optional[str]:
    # Map diagnosed part to Avito catalog search query.
    model_s = (model or "").strip()
    model_s = re.sub(r"iphone\\s*", "iphone ", model_s, flags=re.I).strip()
    part_l = _t(part or "")
    if not part_l:
        return None

    def q(piece: str) -> str:
        piece = piece.strip()
        if model_s:
            return f"{piece} {model_s}".strip()
        return piece

    if re.search(r"фронт|proximity|truedepth|true\\s*depth|датчик\\w*\\s+приближ", part_l):
        return q("верхний шлейф")
    if re.search(r"беспровод|wireless|крышк", part_l):
        return q("крышка")
    # Барометр: ≤15 на нижнем шлейфе; 16+ — отдельный модуль в каталоге.
    if re.search(r"барометр|air-pressure|eiger", part_l):
        if model_has_separate_barometer(model_s):
            return q("барометр")
        return q("нижний шлейф")
    if re.search(r"нижн|зарядк|системн|разъ[её]м", part_l):
        return q("нижний шлейф")
''',
    "catalog barometer by gen",
)

# conversation_service preface
must(
    CS,
    '''        block = format_panic_catalog_block(results or [], query)
        part_l = (part or "").lower()
        if "барометр" in part_l or "air-pressure" in part_l:
            block = (
                "Барометр стоит на нижнем шлейфе — обычно меняют его.\\n\\n"
                + block
            )
        elif "компас" in part_l:
            block = (
                "Компас на нижнем шлейфе — обычно меняют его.\\n\\n" + block
            )
        return block
''',
    '''        block = format_panic_catalog_block(results or [], query)
        part_l = (part or "").lower()
        if "барометр" in part_l or "air-pressure" in part_l:
            from app.services.faq_rules import model_has_separate_barometer
            if model_has_separate_barometer(model or ""):
                block = (
                    "На 16+ барометр — отдельный модуль давления "
                    "(не на нижнем шлейфе).\\n\\n"
                    + block
                )
            else:
                block = (
                    "На этой модели барометр на нижнем шлейфе — "
                    "обычно меняют его.\\n\\n"
                    + block
                )
        elif "компас" in part_l:
            block = (
                "Компас обычно на нижнем шлейфе — меняют его.\\n\\n" + block
            )
        return block
''',
    "catalog preface by gen",
)

# Import model_has_separate_barometer optionally already imported via faq - add to import list
must(
    CS,
    '''    panic_part_to_catalog_query,
    panic_part_defers_catalog,
    format_panic_catalog_block,
''',
    '''    panic_part_to_catalog_query,
    panic_part_defers_catalog,
    model_has_separate_barometer,
    format_panic_catalog_block,
''',
    "import helper",
)

# Use imported helper instead of late import in preface
t = CS.read_text(encoding="utf-8")
t = t.replace(
    "            from app.services.faq_rules import model_has_separate_barometer\n"
    "            if model_has_separate_barometer(model or \"\"):\n",
    "            if model_has_separate_barometer(model or \"\"):\n",
    1,
)
CS.write_text(t, encoding="utf-8")
print("OK dedupe import")
print("ALL DONE")
