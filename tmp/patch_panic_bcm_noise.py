#!/usr/bin/env python3
"""Don't treat AppleBCMWLAN in CPU thread list as panic; handle watchdogd stub OCR."""
from pathlib import Path
import re

P = Path("/root/avito-bot/app/services/panic_decoder.py")
t = P.read_text(encoding="utf-8")

insert_after = '''def match_rules(blob: str) -> List[PanicHit]:
    hits: List[PanicHit] = []
    seen = set()
    for rx, hit in _RULES:
        if rx.search(blob or ""):
            if hit.family in seen:
                continue
            seen.add(hit.family)
            hits.append(hit)
            if len(hits) >= 3:
                break
    return hits
'''

helpers = '''

def _ocr_has_panic_string(blob: str) -> bool:
    return bool(
        re.search(
            r'"panicString"|PanicString\s*:|userspace\s+watchdog\s+timeout|'
            r"SMC\s+PANIC|Missing\s+sensor",
            blob or "",
            re.I,
        )
    )


def _bcmwlan_is_thread_list_noise(blob: str) -> bool:
    """BCMWLAN в таблице Thread task pri cpu_usage — не причина паники."""
    text = blob or ""
    if not re.search(r"AppleBCMWLAN|BCMWLAN", text, re.I):
        return False
    if re.search(
        r"panicString|PanicString|userspace\s+watchdog\s+timeout|"
        r"panic\(cpu|AppleBCMWLAN[^\n]{0,120}(?:trap|fault|assert|panic)",
        text,
        re.I,
    ):
        return False
    if re.search(
        r"Thread\s+task\s+pri\s+cpu_usage",
        text,
        re.I,
    ) and re.search(r"(?:DriverKit-)?AppleBCMWLAN\s+\d+", text, re.I):
        return True
    return False


def build_incomplete_panic_hit(blob: str) -> Optional[PanicHit]:
    """Скрин обрезан: виден watchdogd/ядро, но нет PanicString."""
    text = blob or ""
    if _ocr_has_panic_string(text):
        return None
    if not re.search(
        r"Panicked\s+task|Panicked\s+threa|pid\s+62:\s*watchdogd",
        text,
        re.I,
    ):
        return None
    return PanicHit(
        "Скрин обрезан (нет PanicString)",
        "нужна верхняя часть лога с PanicString",
        "На фото видна середина/хвост файла (watchdogd, CPU threads). "
        "Wi‑Fi в списке процессов — не диагноз. Причина в PanicString вверху "
        "или в строке SMC / Missing sensor / userspace watchdog.",
        "высокая",
        "Пришлите скрин **самого верха** panic-full (PanicString) "
        "или второй скрин, где видно имя сенсора (mic2, Prs, SMC sensor array). "
        "Иначе можно ошибиться — как с «Wi‑Fi на плате» из таблицы потоков.",
    )

'''

if insert_after not in t:
    raise SystemExit("match_rules anchor missing")
t = t.replace(insert_after, helpers + insert_after, 1)

# filter bcm hits in match_rules
new_match = '''def match_rules(blob: str) -> List[PanicHit]:
    hits: List[PanicHit] = []
    seen = set()
    for rx, hit in _RULES:
        if rx.search(blob or ""):
            if hit.family in seen:
                continue
            if "AppleBCMWLAN" in (hit.family or "") and _bcmwlan_is_thread_list_noise(
                blob or ""
            ):
                continue
            seen.add(hit.family)
            hits.append(hit)
            if len(hits) >= 3:
                break
    return hits
'''
t = re.sub(
    r"def match_rules\(blob: str\) -> List\[PanicHit\]:.*?return hits\n",
    new_match,
    t,
    count=1,
    flags=re.S,
)

# decode_panic_text: incomplete before rules; use full OCR text for incomplete check
old_dec = '''    fields = extract_panic_fields(text)
    blob = fields.get("blob") or text
    hits = match_rules(blob)
    text_hit = build_text_sensor_hit(blob)
'''
new_dec = '''    fields = extract_panic_fields(text)
    blob = fields.get("blob") or text
    ocr_full = text or ""
    incomplete = build_incomplete_panic_hit(ocr_full) or build_incomplete_panic_hit(
        blob
    )
    text_hit = build_text_sensor_hit(blob)
    if not text_hit and text and text != blob:
        text_hit = build_text_sensor_hit(text)
    smc = build_smc_hit(
        blob,
        product=fields.get("product") or "",
        model_hint=model_hint or "",
    )
    hits = match_rules(blob)
'''
if old_dec not in t:
    raise SystemExit("decode block missing")
t = t.replace(old_dec, new_dec, 1)

# remove duplicate smc + text_hit block that follows
old_dup = '''    text_hit = build_text_sensor_hit(blob)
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
new_prio = '''    # Приоритет: сенсор > SMC > обрезанный скрин > прочие правила (не BCM в cpu list).
    if text_hit:
        hits = [text_hit]
    elif smc and "датчик по коду" in (smc.family or "").lower():
        hits = [smc]
    elif smc:
        hits = [smc]
    elif incomplete:
        hits = [incomplete]
    elif hits:
        hits = hits[:1]
'''
if old_dup not in t:
    raise SystemExit("dup block missing")
t = t.replace(old_dup, new_prio, 1)

P.write_text(t, encoding="utf-8")
print("OK")
import py_compile
py_compile.compile(str(P), doraise=True)