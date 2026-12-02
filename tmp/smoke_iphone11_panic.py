#!/usr/bin/env python3
from app.services.panic_decoder import (
    decode_panic_text,
    diagnosis_for_avito,
    extract_panic_fields,
    build_text_sensor_hit,
    match_rules,
)
from app.services.faq_rules import panic_part_to_catalog_query, extract_panic_diagnosis_model_part

cases = []

# Exact pattern from live Avito chat 26.11.2026
ocr = (
    "product : iPhone12,1\n"
    "iPhone OS 17.0.3 (21A360)\n"
    "PanicString:\n"
    "userspace watchdog timeout: no successful checkins from thermalmonitord "
    "(2 induced crashes) service returned not alive with context : is alive "
    "func returned unhealthy : current 3bff!!!!!!!!!!!, mask 1!!!!!!!!!!! "
    "mic2 \\ service: backboardd, total successful checkins in 195 second\n"
)
cases.append(("live_one_line", ocr))

# OCR with newline between timeout and thermalmonitord
ocr2 = (
    "product : iPhone12,1\n"
    "PanicString:\n"
    "userspace watchdog timeout: no successful checkins from\n"
    "thermalmonitord (2 induced crashes) ... mask 1!!!!!!!!!!! mic2 "
    "service: backboardd\n"
)
cases.append(("ocr_newline", ocr2))

# Missing sensor classic
ocr3 = "Missing sensor(s): mic2\nproduct: iPhone12,1\n"
cases.append(("missing_mic2", ocr3))

# Should NOT say bottom flex for bare watchdog without sensor
ocr4 = "userspace watchdog timeout: no successful checkins from powerd\n"
cases.append(("bare_watchdog", ocr4))

failed = 0
for name, text in cases:
    f = extract_panic_fields(text)
    th = build_text_sensor_hit(f["blob"]) or build_text_sensor_hit(text)
    rules = [(h.family, h.likely) for h in match_rules(f["blob"] or text)]
    plain = diagnosis_for_avito(decode_panic_text(text, model_hint="iPhone 11"))
    print("=" * 60, name)
    print("text_hit:", th.family if th else None, "|", th.likely if th else None)
    print("rules0:", rules[:1])
    # key lines
    for ln in plain.splitlines():
        if any(k in ln.lower() for k in ("деталь", "ошибка", "менять", "mic", "шлейф", "софт", "dfu", "сенсор")):
            print(" ", ln)
    low = plain.lower()
    if name in ("live_one_line", "ocr_newline", "missing_mic2"):
        if "нижний шлейф" in low and "mic2" not in (th.likely or "").lower():
            # failure if still recommending bottom flex as the part
            if "неисправная деталь: нижний" in low:
                print("FAIL: still bottom flex")
                failed += 1
        if "вспышк" not in low and "кнопк" not in low and "mic2" not in low and "задн" not in low:
            print("FAIL: expected mic2/flash/power flex wording")
            failed += 1
        else:
            print("OK sensor path")
        m, p = extract_panic_diagnosis_model_part(plain)
        q = panic_part_to_catalog_query(m or "iPhone 11", p or "")
        print(" catalog q:", q)
        if q and "нижний" in q.lower():
            print("FAIL: catalog still bottom flex for mic2")
            failed += 1
    if name == "bare_watchdog":
        if "неисправная деталь: нижний" in low:
            print("FAIL: bare watchdog → bottom flex")
            failed += 1
        else:
            print("OK bare watchdog soft")

print("FAILED", failed)
raise SystemExit(1 if failed else 0)
