#!/usr/bin/env python3
"""Merge iFixit + Repair Wiki + bee-service + AIFlasher into panic_decoder."""
from pathlib import Path

P = Path("/root/avito-bot/app/services/panic_decoder.py")
t = P.read_text(encoding="utf-8")


def must(old: str, new: str, label: str) -> None:
    global t
    if old not in t:
        raise SystemExit(f"FAIL: {label}\n---\n{old[:300]!r}")
    t = t.replace(old, new, 1)
    print("OK", label)


# --- 1) SMC maps + product families (consensus multi-source) ---
must(
    '''# --- SMC sensor array → part (iFixit / community; codes differ by model!) ---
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
    (re.compile(r"13\\s*mini|iphone14,\\s*4", re.I), "13_mini"),
    (re.compile(r"13\\s*pro\\s*max|iphone14,\\s*3", re.I), "13"),
    (re.compile(r"13\\s*pro(?!\\s*max)|iphone14,\\s*2", re.I), "13"),
    (re.compile(r"(?:^|[^\\d])13(?:\\s|$)|iphone14,\\s*[15]\\b", re.I), "13"),
    (re.compile(r"14\\s*pro\\s*max|iphone15,\\s*3", re.I), "14_pro"),
    (re.compile(r"14\\s*pro(?!\\s*max)|iphone15,\\s*2", re.I), "14_pro"),
    (re.compile(r"14\\s*plus|iphone14,\\s*8", re.I), "14"),
    (re.compile(r"(?:^|[^\\d])14(?:\\s|$)|iphone14,\\s*7", re.I), "14"),
    (re.compile(r"15\\s*pro\\s*max|iphone16,\\s*2", re.I), "15_pro"),
    (re.compile(r"15\\s*pro(?!\\s*max)|iphone16,\\s*1", re.I), "15_pro"),
    (re.compile(r"15\\s*plus|iphone15,\\s*5", re.I), "15"),
    (re.compile(r"(?:^|[^\\d])15(?:\\s|$)|iphone15,\\s*4", re.I), "15"),
    (re.compile(r"16\\s*pro|iphone17,", re.I), "16_pro"),
    (re.compile(r"(?:^|[^\\d])16(?:\\s|$)", re.I), "16_pro"),
]
''',
    '''# --- SMC sensor array → part ---
# Sources merged (prefer multi-source consensus):
#   iFixit Wiki «SMC Panic Assert», Repair Wiki model guides,
#   bee-service.ru panic справочник, AIFlasher / CheckPanicFull,
#   iPad Rehab thermal-sensor guide.
# Same hex ≠ same part across generations. Composites with one assembly
# (оба датчика на одном шлейфе) map to that one part.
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
        0x400: "гироскоп на нижней плате (sandwich)",
    },
    "14": {
        0x100000: "нижний шлейф (разъём зарядки)",
        0x200000: "фронт-датчики / proximity",
        0x400000: "шлейф беспроводной зарядки (крышка)",
        # iFixit: battery; bitmask 0x100000+0x400000 тоже = 0x500000 — exact → АКБ
        0x500000: "АКБ (данные / gas gauge)",
        0x600000: "фронт-датчики + беспроводная зарядка",
    },
    "14_pro": {
        0x41: "АКБ (данные / gas gauge)",
        0x20000: "гироскоп на нижней плате (sandwich)",
        0x40000: "нижний шлейф (разъём зарядки)",
        0x80000: "фронт-датчики / proximity",
        0x100000: "шлейф кнопки питания",
        # known assemblies (одна зона ремонта)
        0xC0000: "нижний шлейф + фронт-датчики",
        0x140000: "шлейф кнопки питания + нижний шлейф",
        0x180000: "фронт-датчики + шлейф кнопки питания",
        0x1C0000: "нижний шлейф + фронт + кнопка питания",
    },
    "15": {
        0xA1: "АКБ (данные / gas gauge)",
        0x80000: "нижний шлейф (разъём зарядки / барометр)",
        0x100000: "фронт-датчики / proximity",
        0x200000: "шлейф беспроводной зарядки (крышка)",
        0x280000: "нижний шлейф + беспроводная зарядка",
    },
    "15_pro": {
        0xA1: "АКБ (данные / gas gauge)",
        0x300000: "нижний шлейф (разъём зарядки)",
        0x400000: "шлейф беспроводной зарядки (крышка)",
        0x600000: "нижний шлейф + беспроводная зарядка",
        0x700000: "нижний шлейф + беспроводная зарядка",
    },
    # iPhone 16 / 16 Plus — decimal in logs (Repair Wiki + bee + AIFlasher)
    "16": {
        0xA9: "АКБ (данные / gas gauge)",
        169: "АКБ (данные / gas gauge)",
        0x80000: "нижний шлейф (барометр / air-pressure)",
        524288: "нижний шлейф (барометр / air-pressure)",
        0x100000: "нижний шлейф (компас)",
        1048576: "нижний шлейф (компас)",
        0x180000: "нижний шлейф (барометр + компас)",
        1572864: "нижний шлейф (барометр + компас)",
        0x200000: "шлейф беспроводной зарядки (крышка)",
        2097152: "шлейф беспроводной зарядки (крышка)",
        0x280000: "беспроводная зарядка + барометр (нижний шлейф)",
        2621440: "беспроводная зарядка + барометр (нижний шлейф)",
        0x300000: "беспроводная зарядка + компас (нижний шлейф)",
        3145728: "беспроводная зарядка + компас (нижний шлейф)",
        0x380000: "межплата / sandwich (или оба шлейфа)",
        3670016: "межплата / sandwich (или оба шлейфа)",
    },
    # iPhone 16 Pro / Pro Max — Repair Wiki: 3145728/2097152 = charge port
    "16_pro": {
        0xA9: "АКБ (данные / gas gauge)",
        169: "АКБ (данные / gas gauge)",
        0x200000: "нижний шлейф (разъём зарядки / air-pressure)",
        2097152: "нижний шлейф (разъём зарядки / air-pressure)",
        0x300000: "нижний шлейф (разъём зарядки / air-pressure)",
        3145728: "нижний шлейф (разъём зарядки / air-pressure)",
        0x400000: "микросхема беспроводной зарядки (под SIM)",
        4194304: "микросхема беспроводной зарядки (под SIM)",
    },
    # iPhone 17 Pro / Pro Max — Repair Wiki + bee
    "17_pro": {
        0x200000: "верхний шлейф (датчики дисплея)",
        2097152: "верхний шлейф (датчики дисплея)",
        0x400000: "вибромотор (Taptic Engine)",
        4194304: "вибромотор (Taptic Engine)",
        0x600000: "нижний шлейф (разъём зарядки / барометр)",
        6291456: "нижний шлейф (разъём зарядки / барометр)",
        0x800000: "шлейф беспроводной зарядки (крышка)",
        8388608: "шлейф беспроводной зарядки (крышка)",
        0xA00000: "верхний шлейф + вибромотор",
        10485760: "верхний шлейф + вибромотор",
        0xE00000: "нижний шлейф + беспроводная зарядка",
        14680064: "нижний шлейф + беспроводная зарядка",
    },
    # iPhone 17 Air — Repair Wiki
    "17_air": {
        0x2000000: "шлейф беспроводной зарядки (крышка)",
        33554432: "шлейф беспроводной зарядки (крышка)",
        0x3800000: "нижний шлейф (разъём зарядки / барометр)",
        58720256: "нижний шлейф (разъём зарядки / барометр)",
    },
}

_PRODUCT_TO_FAMILY = [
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
    "SMC maps + families",
)

# --- 2) Text / named-sensor decoder (iPhone ≤12 + all-model keywords) ---
must(
    "def build_smc_hit(\n",
    '''# Named sensors (iPhone ≤12 Missing sensor / watchdog) — iFixit + iPad Rehab + bee
_TEXT_SENSOR_PARTS = {
    "mic1": "нижний левый микрофон → нижний шлейф (разъём зарядки)",
    "mic2": "задний микрофон у вспышки → шлейф кнопки питания / вспышки",
    "mic3": "фронтальный микрофон → шлейф TrueDepth / фронт",
    "mic4": "нижний правый микрофон → нижний шлейф (разъём зарядки)",
    "prs0": "барометр → нижний шлейф (разъём зарядки)",
    "prs1": "барометр → нижний шлейф (разъём зарядки)",
    "tg0b": "датчик АКБ (TG0B) → АКБ / коннектор / Tigris на плате",
    "tg0v": "датчик АКБ (TG0V) → АКБ / коннектор / цепь зарядки",
    "tg1b": "датчик АКБ (TG1B) → АКБ / коннектор",
    "tb0v": "датчик АКБ (TB0V) → АКБ",
    "eiger": "барометр (Eiger) → нижний шлейф",
    "mic-temp-sens2": "микрофон у вспышки → шлейф вспышки / кнопки питания",
    "mic-temp-sens1": "температурный сенсор микрофона → шлейф микрофона",
    "mic-temp-sens0": "температурный сенсор микрофона → шлейф микрофона",
}

_MISSING_SENSOR_RE = re.compile(
    r"Missing\\s+sensor\\(s\\)\\s*:\\s*([A-Za-z0-9_\\-,\\s]+)",
    re.I,
)


def build_text_sensor_hit(blob: str) -> Optional[PanicHit]:
    """Parse Missing sensor(s): mic2 / Prs0 / TG0B → one part."""
    m = _MISSING_SENSOR_RE.search(blob or "")
    if not m:
        # bare token often appears after watchdog / thermalmonitord
        m2 = re.search(
            r"(?:thermalmonitord|watchdog[^\n]{0,80})"
            r".{0,120}?\\b(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger)\\b",
            blob or "",
            re.I | re.S,
        )
        if not m2:
            # standalone known sensor name near Missing / sensor
            m2 = re.search(
                r"\\b(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v)\\b",
                blob or "",
                re.I,
            )
        name = (m2.group(1) if m2 else "").lower()
    else:
        raw = m.group(1)
        parts = re.findall(
            r"mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger",
            raw,
            re.I,
        )
        name = (parts[0] if parts else "").lower()
    if not name:
        return None
    part = _TEXT_SENSOR_PARTS.get(name)
    if not part:
        return None
    return PanicHit(
        f"Missing sensor → {name}",
        part,
        f"В логе указан сенсор «{name}». Это и есть неисправный узел.",
        "высокая",
        "Менять именно эту деталь (и проверить её коннектор на плате).",
    )


def build_smc_hit(
''',
    "text sensor hit",
)

# --- 3) Wire text sensor into decode_panic_text (priority over generic rules) ---
must(
    '''    fields = extract_panic_fields(text)
    blob = fields.get("blob") or text
    hits = match_rules(blob)
    smc = build_smc_hit(
        blob,
        product=fields.get("product") or "",
        model_hint=model_hint or "",
    )
    if smc:
        # Точный код+модель → только один вердикт, без «три варианта»
        precise = "датчик по коду" in (smc.family or "").lower()
        if precise:
            hits = [smc]
        else:
            hits = [h for h in hits if "SMC" not in (h.family or "").upper()]
            hits.insert(0, smc)
            hits = hits[:1]
        if model_hint and not fields.get("product"):
            fields["product"] = model_hint.strip()
    elif hits:
        # Одна главная семья — не тройной список
        hits = hits[:1]
    return format_diagnosis(fields, hits, source=source)
''',
    '''    fields = extract_panic_fields(text)
    blob = fields.get("blob") or text
    hits = match_rules(blob)
    text_hit = build_text_sensor_hit(blob)
    smc = build_smc_hit(
        blob,
        product=fields.get("product") or "",
        model_hint=model_hint or "",
    )
    if smc and "датчик по коду" in (smc.family or "").lower():
        hits = [smc]
        if model_hint and not fields.get("product"):
            fields["product"] = model_hint.strip()
    elif text_hit:
        hits = [text_hit]
    elif smc:
        hits = [smc]
        if model_hint and not fields.get("product"):
            fields["product"] = model_hint.strip()
    elif hits:
        hits = hits[:1]
    return format_diagnosis(fields, hits, source=source)
''',
    "decode priority",
)

# --- 4) Replace vague multi-option rules with single-part hits ---
must(
    '''        PanicHit(
            "Watchdog (userspace)",
            "Нижний шлейф (dock) / АКБ / вибро / слуховой — по приоритету",
            "Классический WDT: часто отвалился периферийный шлейф или АКБ без данных.",
            "средняя",
            "1) Нижний (зарядный) шлейф — целостность, коннектор, коррозия.\\n"
            "2) АКБ (данные/gas gauge).\\n"
            "3) Вибро, слуховой/верхний шлейф.\\n"
            "4) Затем контроллер зарядки на плате.",
        ),
''',
    '''        PanicHit(
            "Watchdog (userspace)",
            "нижний шлейф (разъём зарядки)",
            "Userspace watchdog без имени сенсора — на практике чаще всего "
            "нижний шлейф. Если в логе есть Missing sensor(s) — смотрите его.",
            "средняя",
            "Менять нижний шлейф и проверить коннектор. "
            "Если в PanicString есть mic/Prs/TG0 — это приоритетнее.",
        ),
''',
    "watchdog single",
)

must(
    '''        PanicHit(
            "AOP PANIC",
            "Датчик освещённости / фронт / power-шлейф / отпечаток (по модели)",
            "Сбой Always-On Processor — периферия датчиков.",
            "средняя",
            "1) Шлейф датчиков / фронтальной камеры / proximity.\\n"
            "2) Power/volume flex (особенно 7/8-е поколения).\\n"
            "3) Микрофон шумоподавления у камеры.",
        ),
''',
    '''        PanicHit(
            "AOP PANIC",
            "фронт-датчики / proximity (TrueDepth-шлейф)",
            "AOP без уточнения устройства — чаще всего proximity / фронт-шлейф. "
            "Если в строке есть prox/pearl/power/main — это точнее.",
            "средняя",
            "Менять шлейф фронт-датчиков; проверить коннектор на плате.",
        ),
''',
    "aop generic single",
)

# Insert high-signal text rules BEFORE AppleBCMWLAN block
must(
    "_RULES: List[Tuple[re.Pattern, PanicHit]] = [\n"
    "    (\n"
    "        re.compile(\n"
    '            r"AppleBCMWLAN|BCMWLAN|apcie.*wlan|\\bwlan\\b.*(?:fail|timeout|trap)",\n'
    "            re.I,\n"
    "        ),\n",
    '''_RULES: List[Tuple[re.Pattern, PanicHit]] = [
    (
        re.compile(
            r"AOP\\s*PANIC[^\\n]{0,60}Pressure\\s*Controller|"
            r"AOP\\s*PANIC[^\\n]{0,40}Eiger|"
            r"Pressure\\s+queue\\s+blocked",
            re.I,
        ),
        PanicHit(
            "AOP PANIC → барометр",
            "нижний шлейф (барометр)",
            "AOP не видит датчик давления.",
            "высокая",
            "Менять нижний шлейф; проверить коннектор барометра.",
        ),
    ),
    (
        re.compile(
            r"AOP\\s*PANIC[^\\n]{0,80}SCMto:\\s*\\d+\\s*-\\s*prox|"
            r"AOP\\s*PANIC[^\\n]{0,40}\\bprox\\b|"
            r"Proximity\\s+Mic\\s+Fault",
            re.I,
        ),
        PanicHit(
            "AOP PANIC → proximity",
            "фронт-датчики / proximity (TrueDepth-шлейф)",
            "Таймаут датчика приближения.",
            "высокая",
            "Менять шлейф фронт-датчиков.",
        ),
    ),
    (
        re.compile(
            r"AOP\\s*PANIC[^\\n]{0,80}No\\s+pulse[^\\n]{0,40}power|"
            r"AOP\\s*NMI\\s*POWER",
            re.I,
        ),
        PanicHit(
            "AOP PANIC → кнопка питания",
            "шлейф кнопки питания",
            "AOP: нет импульса / NMI по power.",
            "высокая",
            "Менять шлейф кнопки питания (и проверить коннектор).",
        ),
    ),
    (
        re.compile(
            r"AOP\\s*PANIC[^\\n]{0,80}No\\s+pulse[^\\n]{0,40}main|"
            r"AOP\\s*PANIC[^\\n]{0,60}SCMto:\\s*\\d+\\s*-\\s*pearl",
            re.I,
        ),
        PanicHit(
            "AOP PANIC → громкость / proximity",
            "шлейф кнопок громкости или фронт-датчики",
            "AOP: pulse main / pearl — цепь громкости или питание proximity.",
            "средняя",
            "Сначала шлейф громкости; если не поможет — фронт-датчики.",
        ),
    ),
    (
        re.compile(
            r"AOP\\s*PANIC[^\\n]{0,80}Bosch|"
            r"K2\\s*-\\s*Bosch\\s+control\\s+channel",
            re.I,
        ),
        PanicHit(
            "AOP PANIC → динамик (Bosch)",
            "шлейф динамика / нижний шлейф",
            "Сбой канала Bosch при аудио — чаще шлейф динамика.",
            "высокая",
            "Менять шлейф динамика (часто проявляется на макс. громкости).",
        ),
    ),
    (
        re.compile(r"AOP\\s*PANIC[^\\n]{0,40}UBSAN", re.I),
        PanicHit(
            "AOP PANIC → UBSAN",
            "Always-On Processor (плата)",
            "UBSAN в AOP (часто iPhone 17) — логика AOP на плате.",
            "средняя",
            "Сначала исключить шлейфы датчиков; при повторе — плата.",
        ),
    ),
    (
        re.compile(
            r"Taptic\\s+Engine\\s+Failure|"
            r"No\\s+pulse\\s+on[^\\n]{0,40}haptic|"
            r"AOP\\s*PANIC[^\\n]{0,60}vibrator",
            re.I,
        ),
        PanicHit(
            "Taptic / вибро",
            "вибромотор (Taptic Engine)",
            "Сбой таптика / нет импульса haptic.",
            "высокая",
            "Менять вибромотор; если не поможет — нижний шлейф.",
        ),
    ),
    (
        re.compile(r"Speaker\\s+Panic|No\\s+Mic\\s+Detected", re.I),
        PanicHit(
            "Speaker / Mic Detected",
            "динамик или микрофонный шлейф",
            "Система не видит динамик/микрофон.",
            "средняя",
            "Менять динамик / нижний шлейф; проверить окисление контактов.",
        ),
    ),
    (
        re.compile(r"Backlight\\s+Fault|Lm3539|SCL\\s+display\\s+PMU", re.I),
        PanicHit(
            "Backlight / display PMU",
            "дисплейный модуль",
            "Сбой подсветки / PMU дисплея.",
            "высокая",
            "Менять дисплей (драйвер подсветки на модуле).",
        ),
    ),
    (
        re.compile(
            r"DCP\\s*PANIC|AppleDCPSynopsys|Dart-disp\\s+SMMU|"
            r"Display\\s+TCON\\s+Panic",
            re.I,
        ),
        PanicHit(
            "DCP / Display TCON",
            "дисплейный модуль / основная камера (Dart-disp)",
            "Сбой контроллера дисплея или SMMU камеры.",
            "средняя",
            "При Dart-disp — основная камера; при DCP/TCON — дисплей.",
        ),
    ),
    (
        re.compile(
            r"USB\\s*PANIC[^\\n]{0,40}overcurrent|"
            r"smc-charger|portmicro",
            re.I,
        ),
        PanicHit(
            "USB / charger path",
            "нижний шлейф (разъём) / Tristar·Hydra",
            "Перегруз USB или ошибка пути зарядки.",
            "высокая",
            "Менять нижний шлейф; при повторе — Tristar/Hydra на плате.",
        ),
    ),
    (
        re.compile(
            r"apcie\\[0:wlan\\]::handleCompletionTimeoutInterrupt|"
            r"AppleOLYHALPort|apcie\\([^\\)]*wlan",
            re.I,
        ),
        PanicHit(
            "Wi‑Fi (apcie wlan timeout)",
            "модуль Wi‑Fi на плате",
            "Таймаут завершения apcie wlan (часто iPhone 16).",
            "высокая",
            "Модуль Wi‑Fi/BT на плате (не «серый» шлейф экрана).",
        ),
    ),
    (
        re.compile(r"AppleSocHot|\\bhot\\s+hot\\s+hot\\b|PMU\\s*Panic|Power\\s+Manager\\s+Timeout", re.I),
        PanicHit(
            "SoC / PMU thermal-power",
            "плата (SoC / контроллер питания)",
            "Перегрев SoC или таймаут PMU.",
            "средняя",
            "Плата: питание / тепловой контур; шлейфы вторичны.",
        ),
    ),
    (
        re.compile(r"Audio\\s+CODEC\\s+Failure|AppleCS42L7[57]Audio|H3K5", re.I),
        PanicHit(
            "Audio codec",
            "аудиокодек на плате",
            "Сбой аудиокодека.",
            "высокая",
            "Кодек на плате; исключить КЗ на шлейфах аудио.",
        ),
    ),
    (
        re.compile(r"Firmware\\s+fatal|File\\s+Radar\\s+to:\\s*\\[launchd\\]|@vfs_cluster", re.I),
        PanicHit(
            "Firmware / FS",
            "программный сбой (прошивка)",
            "Программная/файловая ошибка без железного маркера.",
            "средняя",
            "DFU с потерей данных; железо — только если паника после чистой прошивки.",
        ),
    ),
    (
        re.compile(
            r"AppleBCMWLAN|BCMWLAN|apcie.*wlan|\\bwlan\\b.*(?:fail|timeout|trap)",
            re.I,
        ),
''',
    "priority text rules",
)

P.write_text(t, encoding="utf-8")
print("DONE write", P)
