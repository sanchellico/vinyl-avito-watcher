#!/usr/bin/env python3
"""Barometer verdict = «барометр»; нижний шлейф + ссылка — только по вопросу."""
from pathlib import Path

DEC = Path("/root/avito-bot/app/services/panic_decoder.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")


def must(path: Path, old: str, new: str, label: str) -> None:
    t = path.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"FAIL {label} in {path.name}\n---\n{old[:240]!r}")
    path.write_text(t.replace(old, new, 1), encoding="utf-8")
    print("OK", label)


# --- SMC / text maps ---
must(
    DEC,
    '0x80000: "нижний шлейф (разъём зарядки / барометр)",',
    '0x80000: "барометр",',
    "15 0x80000",
)
must(
    DEC,
    '''        0x80000: "нижний шлейф (барометр / air-pressure)",
        524288: "нижний шлейф (барометр / air-pressure)",
        0x100000: "нижний шлейф (компас)",
        1048576: "нижний шлейф (компас)",
        0x180000: "нижний шлейф (барометр + компас)",
        1572864: "нижний шлейф (барометр + компас)",
''',
    '''        0x80000: "барометр",
        524288: "барометр",
        0x100000: "компас",
        1048576: "компас",
        0x180000: "барометр и компас",
        1572864: "барометр и компас",
''',
    "15_pro barometer",
)
must(
    DEC,
    '''        0x200000: "нижний шлейф (разъём зарядки / air-pressure)",
        2097152: "нижний шлейф (разъём зарядки / air-pressure)",
        0x300000: "нижний шлейф (разъём зарядки / air-pressure)",
        3145728: "нижний шлейф (разъём зарядки / air-pressure)",
''',
    '''        0x200000: "барометр",
        2097152: "барометр",
        0x300000: "барометр",
        3145728: "барометр",
''',
    "16_pro barometer",
)
must(
    DEC,
    '''        0x600000: "нижний шлейф (разъём зарядки / барометр)",
        6291456: "нижний шлейф (разъём зарядки / барометр)",
''',
    '''        0x600000: "барометр",
        6291456: "барометр",
''',
    "17_pro 0x600000",
)
must(
    DEC,
    '''        0x3800000: "нижний шлейф (разъём зарядки / барометр)",
        58720256: "нижний шлейф (разъём зарядки / барометр)",
''',
    '''        0x3800000: "барометр",
        58720256: "барометр",
''',
    "17_air barometer",
)
must(
    DEC,
    '''    "prs0": "барометр → нижний шлейф (разъём зарядки)",
    "prs1": "барометр → нижний шлейф (разъём зарядки)",
''',
    '''    "prs0": "барометр",
    "prs1": "барометр",
''',
    "text prs",
)
must(
    DEC,
    '    "eiger": "барометр (Eiger) → нижний шлейф",',
    '    "eiger": "барометр",',
    "text eiger",
)
must(
    DEC,
    '''            "AOP PANIC → барометр",
            "нижний шлейф (барометр)",
''',
    '''            "AOP PANIC → барометр",
            "барометр",
''',
    "AOP part",
)
must(
    DEC,
    '            "Менять нижний шлейф; проверить коннектор барометра.",',
    '            "В логе — барометр. Если спросите, что менять — подскажу узел и скину ссылку.",',
    "AOP steps",
)
must(
    DEC,
    '''        steps = (
            "Менять указанные детали (и проверить коннекторы на плате). "
            "Просто отключить датчик нельзя — паника останется. "
            "Если новый исправный шлейф не помог — неисправен разъём/плата."
        )
        if n_parts == 1:
            steps = (
                "Менять именно эту деталь (и проверить её коннектор на плате). "
                "Просто отключить датчик нельзя — паника останется. "
                "Если новый исправный шлейф не помог — неисправен разъём/плата."
            )
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            steps,
        )
''',
    '''        steps = (
            "Менять указанные детали (и проверить коннекторы на плате). "
            "Просто отключить датчик нельзя — паника останется. "
            "Если новый исправный шлейф не помог — неисправен разъём/плата."
        )
        if n_parts == 1:
            steps = (
                "Менять именно эту деталь (и проверить её коннектор на плате). "
                "Просто отключить датчик нельзя — паника останется. "
                "Если новый исправный шлейф не помог — неисправен разъём/плата."
            )
        if "барометр" in low or "компас" in low:
            steps = (
                "В логе указан этот датчик — его и смотреть. "
                "Если напишете «что менять» или «какой шлейф» — "
                "подскажу узел и скину ссылку из каталога."
            )
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            steps,
        )
''',
    "smc steps",
)

# --- FAQ ---
must(
    FAQ,
    '''_PANIC_PRICE_FOLLOWUP_RE = re.compile(
    r"сколько\\s+стоит|поч[её]м|цена|стоимост|есть\\s+в\\s+наличи|"
    r"ссылк|скинь\\s+лот|покаж\\w*\\s+(?:лот|объявлен|вариант)|"
    r"найд[её]тся|есть\\s+шлейф|есть\\s+акб|есть\\s+детал|"
    r"можно\\s+купить|где\\s+взять|подбер\\w*",
    re.IGNORECASE,
)
''',
    '''_PANIC_PRICE_FOLLOWUP_RE = re.compile(
    r"сколько\\s+стоит|поч[её]м|цена|стоимост|есть\\s+в\\s+наличи|"
    r"ссылк|скинь\\s+лот|покаж\\w*\\s+(?:лот|объявлен|вариант)|"
    r"найд[её]тся|есть\\s+шлейф|есть\\s+акб|есть\\s+детал|"
    r"можно\\s+купить|где\\s+взять|подбер\\w*|"
    r"что\\s+менять|какой\\s+шлейф|каким\\s+шлейф|на\\s+каком\\s+шлейф|"
    r"где\\s+(?:стоит\\s+)?барометр|барометр\\s+(?:это|где|на)|"
    r"а\\s+шлейф|подскаж\\w*|что\\s+покупать|что\\s+ставить",
    re.IGNORECASE,
)
''',
    "followup regex",
)
must(
    FAQ,
    '''def format_panic_catalog_block(results: List[Dict[str, Any]], query: str) -> str:
''',
    '''def panic_part_defers_catalog(part: str) -> bool:
    """Датчик из лога (барометр/компас): каталог не сразу — только по вопросу."""
    p = _t(part or "")
    if not p:
        return False
    if re.search(r"шлейф|разъ[её]м|крышк|акб|плат|дисплей|камер", p):
        return False
    return bool(re.search(r"барометр|air-pressure|компас|eiger", p))


def format_panic_catalog_block(results: List[Dict[str, Any]], query: str) -> str:
''',
    "defer helper",
)

# --- conversation_service ---
must(
    CS,
    '''    panic_part_to_catalog_query,
    format_panic_catalog_block,
    is_panic_catalog_followup_ask,
''',
    '''    panic_part_to_catalog_query,
    panic_part_defers_catalog,
    format_panic_catalog_block,
    is_panic_catalog_followup_ask,
''',
    "import defer",
)
must(
    CS,
    '''    async def build_panic_catalog_appendix(
        self,
        diagnosis_text: str,
        *,
        model_hint: str = "",
        limit: int = 5,
    ) -> str:
        # Search catalog for diagnosed part; empty if nothing useful.
        model, part = extract_panic_diagnosis_model_part(diagnosis_text or "")
        if model_hint and (
            not model
            or re.match(r"iphone\\d+,\\d+", model or "", re.I)
        ):
            model = model_hint.strip() or model
        query = panic_part_to_catalog_query(model, part)
        if not query or not part:
            return ""
        try:
            results = await self.avito.search_items(query, limit=limit)
        except Exception as e:
            logger.warning("panic_catalog_search_failed", error=str(e), query=query)
            return ""
        if not results and model and "iphone" not in (model or "").lower():
            try:
                q2 = query if "iphone" in query.lower() else f"{query}"
                results = await self.avito.search_items(q2, limit=limit)
            except Exception:
                results = []
        return format_panic_catalog_block(results or [], query)
''',
    '''    async def build_panic_catalog_appendix(
        self,
        diagnosis_text: str,
        *,
        model_hint: str = "",
        limit: int = 5,
        force: bool = False,
    ) -> str:
        # Search catalog for diagnosed part; empty if nothing useful.
        model, part = extract_panic_diagnosis_model_part(diagnosis_text or "")
        if model_hint and (
            not model
            or re.match(r"iphone\\d+,\\d+", model or "", re.I)
        ):
            model = model_hint.strip() or model
        # Барометр/компас: не слать лоты сразу — только если force (вопрос клиента).
        if not force and panic_part_defers_catalog(part):
            return ""
        query = panic_part_to_catalog_query(model, part)
        if not query or not part:
            return ""
        try:
            results = await self.avito.search_items(query, limit=limit)
        except Exception as e:
            logger.warning("panic_catalog_search_failed", error=str(e), query=query)
            return ""
        if not results and model and "iphone" not in (model or "").lower():
            try:
                q2 = query if "iphone" in query.lower() else f"{query}"
                results = await self.avito.search_items(q2, limit=limit)
            except Exception:
                results = []
        block = format_panic_catalog_block(results or [], query)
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
    "appendix force+preface",
)
must(
    CS,
    '''                _cat = await self.build_panic_catalog_appendix(
                    _diag, model_hint=current_message
                )
                if _cat:
                    return {"text": f"{greeting_prefix}{_cat}"}
''',
    '''                _cat = await self.build_panic_catalog_appendix(
                    _diag, model_hint=current_message, force=True
                )
                if _cat:
                    return {"text": f"{greeting_prefix}{_cat}"}
''',
    "followup force=True",
)

print("ALL DONE")
