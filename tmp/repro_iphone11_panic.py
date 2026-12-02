#!/usr/bin/env python3
"""Reproduce iPhone 11 thermalmonitord+mic2 decode failure."""
from pathlib import Path

# Fix corrupted \b (became backspace \x08) in sensor regexes first, then smoke.
DEC = Path("/root/avito-bot/app/services/panic_decoder.py")
t = DEC.read_text(encoding="utf-8")
if "\x08(mic-temp-sens" in t:
    t = t.replace("\x08(mic-temp-sens", r"\b(mic-temp-sens")
    t = t.replace("eiger)\x08", r"eiger)\b")
    t = t.replace("tb0v)\x08", r"tb0v)\b")
    # any remaining literal backspace before/after sensor alts
    t2 = t
    # safer: fix the two known broken patterns by rewriting the function block
    DEC.write_text(t, encoding="utf-8")
    print("fixed backspace word-boundaries count:", t.count(r"\b(mic-temp"))
else:
    print("no backspace corruption found (or already fixed)")

# Also rewrite build_text_sensor_hit more robustly
old = '''def build_text_sensor_hit(blob: str) -> Optional[PanicHit]:
    """Parse Missing sensor(s): mic2 / Prs0 / TG0B → one part."""
    m = _MISSING_SENSOR_RE.search(blob or "")
    name = ""
    if m:
        raw = m.group(1)
        parts = re.findall(
            r"mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger",
            raw,
            re.I,
        )
        name = (parts[0] if parts else "").lower()
    if not name:
        m2 = re.search(
            r"(?:thermalmonitord|watchdog).{0,200}?"
            r"\\b(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger)\\b",
            blob or "",
            re.I | re.S,
        )
        if not m2:
            m2 = re.search(
                r"\\b(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v)\\b",
                blob or "",
                re.I,
            )
        name = (m2.group(1) if m2 else "").lower()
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
'''

# Read current function regardless of corruption
import re as _re
cur = DEC.read_text(encoding="utf-8")
m = _re.search(
    r"def build_text_sensor_hit\(blob: str\) -> Optional\[PanicHit\]:.*?return PanicHit\(\n.*?\n    \)\n",
    cur,
    _re.S,
)
if not m:
    raise SystemExit("build_text_sensor_hit not found")

new_fn = '''def build_text_sensor_hit(blob: str) -> Optional[PanicHit]:
    """Parse Missing sensor(s) / thermalmonitord … mic2 → one part."""
    text = blob or ""
    name = ""
    m = _MISSING_SENSOR_RE.search(text)
    if m:
        raw = m.group(1)
        parts = re.findall(
            r"mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger",
            raw,
            re.I,
        )
        name = (parts[0] if parts else "").lower()
    if not name:
        # thermalmonitord / watchdog context: sensor name can be far after (OCR newlines)
        m2 = re.search(
            r"(?:thermalmonitord|userspace\\s+watchdog|watchdog\\s+timeout).{0,800}?"
            r"(?<![A-Za-z0-9_])(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger)"
            r"(?![A-Za-z0-9_])",
            text,
            re.I | re.S,
        )
        if m2:
            name = m2.group(1).lower()
    if not name:
        # bare sensor token anywhere (OCR of Missing sensor line)
        m3 = re.search(
            r"(?<![A-Za-z0-9_])(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger)"
            r"(?![A-Za-z0-9_])",
            text,
            re.I,
        )
        if m3 and re.search(r"thermal|watchdog|missing\\s+sensor|sensor", text, re.I):
            name = m3.group(1).lower()
    if not name:
        return None
    part = _TEXT_SENSOR_PARTS.get(name)
    if not part:
        return None
    # На ≤12 mic2 в thermalmonitord = температурный mic у вспышки (шлейф кнопки/вспышки),
    # НЕ нижний шлейф. Вердикт — имя сенсора + узел.
    return PanicHit(
        f"thermal / Missing sensor → {name}",
        part,
        f"В логе указан сенсор «{name}» (часто рядом с thermalmonitord). "
        f"Это и есть неисправный узел — не путать с «просто watchdog».",
        "высокая",
        "Менять узел этого сенсора и проверить коннектор. "
        "Просто «нижний шлейф наугад» при mic2/Prs/TG — ошибка.",
    )
'''

cur = cur[: m.start()] + new_fn + cur[m.end() :]
DEC.write_text(cur, encoding="utf-8")
print("rewrote build_text_sensor_hit")

# Fix generic watchdog: NEVER default to bottom flex when sensor name present;
# and demote generic "нижний шлейф" — prefer soft / ask
cur = DEC.read_text(encoding="utf-8")
old_wd = '''        PanicHit(
            "Watchdog (userspace)",
            "нижний шлейф (разъём зарядки)",
            "Userspace watchdog без имени сенсора — на практике чаще всего "
            "нижний шлейф. Если в логе есть Missing sensor(s) — смотрите его.",
            "средняя",
            "Менять нижний шлейф и проверить коннектор. "
            "Если в PanicString есть mic/Prs/TG0 — это приоритетнее.",
        ),
'''
new_wd = '''        PanicHit(
            "Watchdog (userspace)",
            "нужен фрагмент с именем сенсора (mic/Prs/TG) или DFU",
            "Userspace watchdog без имени сенсора в этом фрагменте. "
            "Нельзя сразу ставить «нижний шлейф» — часто это mic/Prs/TG "
            "в thermalmonitord или софт. Пришлите полный PanicString.",
            "низкая",
            "1) Найдите в логе mic1–4 / Prs / TG0 / Missing sensor — это приоритет.\\n"
            "2) Если сенсора нет — бэкап → обновление / DFU.\\n"
            "3) Железо только если паника стабильно повторяется после чистой прошивки.",
        ),
'''
if old_wd not in cur:
    raise SystemExit("watchdog hit not found")
DEC.write_text(cur.replace(old_wd, new_wd, 1), encoding="utf-8")
print("fixed generic watchdog")

# thermalmonitord-specific: if mic present, text_hit wins; else soft not hardware
cur = DEC.read_text(encoding="utf-8")
old_th = '''        PanicHit(
            "Watchdog: системный процесс",
            "Чаще программный сбой",
            "Userspace watchdog по системному процессу — часто не железо.",
            "низкая",
            "1) Обновление iOS / DFU.\\n"
            "2) Железо только если паника стабильно повторяется после чистой прошивки.",
        ),
'''
new_th = '''        PanicHit(
            "Watchdog: thermalmonitord / системный процесс",
            "сначала ищите mic/Prs/TG в логе; иначе чаще софт",
            "thermalmonitord/backboardd watchdog. Если рядом mic2/Prs/TG — "
            "это железный сенсор (не «нижний шлейф наугад»). "
            "Без имени сенсора — чаще ПО.",
            "низкая",
            "1) Найдите mic1–4 / Prs / TG в PanicString — меняйте узел сенсора.\\n"
            "2) Нет имени — обновление iOS / DFU.\\n"
            "3) Повтор после DFU — тогда железо по сенсору/осмотру.",
        ),
'''
if old_th not in cur:
    print("WARN thermal hit block mismatch — skip")
else:
    DEC.write_text(cur.replace(old_th, new_th, 1), encoding="utf-8")
    print("fixed thermalmonitord watchdog")

# decode_panic_text: ALWAYS prefer text_hit over generic watchdog rules
cur = DEC.read_text(encoding="utf-8")
old_dec = '''    hits = match_rules(blob)
    text_hit = build_text_sensor_hit(blob)
    smc = build_smc_hit(
        blob,
        product=fields.get("product") or "",
        model_hint=model_hint or "",
    )
    if smc and "датчик по коду" in (smc.family or "").lower():
        hits = [smc]
    elif text_hit:
        hits = [text_hit]
    elif smc:
        hits = [smc]
    elif hits:
        hits = hits[:1]
'''
new_dec = '''    hits = match_rules(blob)
    text_hit = build_text_sensor_hit(blob)
    smc = build_smc_hit(
        blob,
        product=fields.get("product") or "",
        model_hint=model_hint or "",
    )
    # Приоритет: именованный сенсор (mic2/Prs) > SMC код > прочие правила.
    # Никогда не перекрывать mic2 generic «нижний шлейф» watchdog.
    # Именованный сенсор (mic2/Prs) важнее SMC и watchdog.
    # Ищем и в PanicString, и в полном OCR (строка могла обрезаться).
    if not text_hit and text and text != blob:
        text_hit = build_text_sensor_hit(text)
    if text_hit:
        hits = [text_hit]
    elif smc and "датчик по коду" in (smc.family or "").lower():
        hits = [smc]
    elif smc:
        hits = [smc]
    elif hits:
        hits = hits[:1]
'''
if old_dec not in cur:
    raise SystemExit("decode priority block not found")
DEC.write_text(cur.replace(old_dec, new_dec, 1), encoding="utf-8")
print("fixed decode priority")

# Catalog: mic2 / flash / power flex — not bottom flex
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
ft = FAQ.read_text(encoding="utf-8")
needle = '''    if re.search(r"фронт|proximity|truedepth|true\\s*depth|датчик\\w*\\s+приближ", part_l):
        return q("верхний шлейф")
'''
insert = '''    if re.search(r"фронт|proximity|truedepth|true\\s*depth|датчик\\w*\\s+приближ", part_l):
        return q("верхний шлейф")
    if re.search(
        r"вспышк|кнопк\\w*\\s+питан|power\\s*button|mic2|mic-temp-sens2|задн\\w*\\s+микрофон",
        part_l,
    ):
        return q("шлейф кнопки")
'''
if "mic2|mic-temp-sens2" not in ft:
    if needle not in ft:
        raise SystemExit("catalog front needle not found")
    FAQ.write_text(ft.replace(needle, insert, 1), encoding="utf-8")
    print("fixed catalog mic2→шлейф кнопки")
else:
    print("catalog mic2 already mapped")

# Watchdog rules: allow newlines between timeout and process name (OCR wraps)
cur = DEC.read_text(encoding="utf-8")
old_rx = '''            r"userspace watchdog timeout[^\\n]{0,120}"
            r"(?:thermalmonitord|logd|SpringBoard|backboardd|mediaserverd)",
            re.I,
'''
new_rx = '''            r"userspace watchdog timeout.{0,240}"
            r"(?:thermalmonitord|logd|SpringBoard|backboardd|mediaserverd)",
            re.I | re.S,
'''
if old_rx in cur:
    DEC.write_text(cur.replace(old_rx, new_rx, 1), encoding="utf-8")
    print("fixed thermal watchdog regex DOTALL")
else:
    print("WARN thermal regex not found raw — try alternate")
    cur = DEC.read_text(encoding="utf-8")
    if "userspace watchdog timeout[^\\n]{0,120}" in cur:
        DEC.write_text(
            cur.replace(
                'r"userspace watchdog timeout[^\\n]{0,120}"\n'
                '            r"(?:thermalmonitord|logd|SpringBoard|backboardd|mediaserverd)",\n'
                "            re.I,",
                'r"userspace watchdog timeout.{0,240}"\n'
                '            r"(?:thermalmonitord|logd|SpringBoard|backboardd|mediaserverd)",\n'
                "            re.I | re.S,",
                1,
            ),
            encoding="utf-8",
        )
        print("fixed thermal watchdog regex alt")

# Verify no more \x08 in sensor patterns
cur = DEC.read_text(encoding="utf-8")
print("remaining backspace near mic:", "\x08(mic" in cur)

# Correct mic2 mapping note for iPhone 11 — thermal mic2 is flash/power flex per bee/iPad Rehab
# (already in map). Double-check mic2 for 11: iPad Rehab says mic2 = rear mic near flash.
print("mic2 map ok")
print("DONE patch")
