#!/usr/bin/env python3
from pathlib import Path

P = Path("/root/avito-bot/app/services/panic_decoder.py")
t = P.read_text(encoding="utf-8")
old = '''    if smc and "датчик по коду" in (smc.family or "").lower():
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
'''
new = '''    if smc and "датчик по коду" in (smc.family or "").lower():
        hits = [smc]
    elif text_hit:
        hits = [text_hit]
    elif smc:
        hits = [smc]
    elif hits:
        hits = hits[:1]

    # Подставлять model_hint в product только если в логе нет своей модели
    # и hint не конфликтует с SMC (11/12 ≠ hex sensor-array).
    if not fields.get("product") and model_hint:
        hint = model_hint.strip()
        smc_like = bool(
            re.search(r"SMC\\s+PANIC|sensor\\s*array|target\\s*/\\s*[dv]\\d+", blob, re.I)
        )
        if not (smc_like and _LEGACY_NAME_RE.search(hint)):
            fields["product"] = hint
    return format_diagnosis(fields, hits, source=source)
'''
if old not in t:
    raise SystemExit("block not found")
P.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK hint stamp")
