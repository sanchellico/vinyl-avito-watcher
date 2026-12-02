#!/usr/bin/env python3
from pathlib import Path
import re

P = Path("/root/avito-bot/app/services/panic_decoder.py")
t = P.read_text(encoding="utf-8")

t2 = re.sub(r"target\\s\*/\\s\*", r"target\\s*\\\\?/\\s*", t)
if t2 != t:
    t = t2
    print("OK board slashes")

old_14 = '(re.compile(r"iphone14,\\s*[78]|14\\s*plus|(?:^|[^\\d])14(?:\\s|$)", re.I), "14"),'
new_14 = '(re.compile(r"iphone14,\\s*[78]|14\\s*plus|\\biphone\\s*14\\b(?!\\s*pro)", re.I), "14"),'
if old_14 in t:
    t = t.replace(old_14, new_14, 1)
    print("OK family 14")

start = t.find("def extract_sensor_array_codes")
end = t.find("\ndef ", start + 5)
if "hex_toks" not in t[start:end]:
    new_fn = '''def extract_sensor_array_codes(blob: str) -> List[int]:
    """Non-zero values from S/F.sensor array lines only (0x… list after «is»)."""
    codes: List[int] = []
    for m in _SENSOR_ARRAY_LINE_RE.finditer(blob or ""):
        chunk = m.group(0)
        if not re.search(r"\\bis\\b", chunk, re.I):
            continue
        parts = re.split(r"\\bis\\b", chunk, maxsplit=1, flags=re.I)
        region = parts[1] if len(parts) > 1 else ""
        hex_toks = re.findall(r"0x[0-9a-fA-F]+", region)
        if hex_toks:
            for tok in hex_toks:
                try:
                    v = int(tok, 16)
                except ValueError:
                    continue
                if v and v not in codes:
                    codes.append(v)
            continue
        for tok in _HEX_OR_DEC_RE.findall(region):
            try:
                v = _parse_int_token(tok)
            except ValueError:
                continue
            if v and v not in codes:
                codes.append(v)
    return codes'''
    t = t[:start] + new_fn + t[end:]
    print("OK extract_sensor_array_codes")

old_hint_start = t.find("def extract_model_hint_from_text")
old_hint_end = t.find("\ndef ", old_hint_start + 5)
if "пм" not in t[old_hint_start:old_hint_end]:
    new_hint = '''def extract_model_hint_from_text(text: str) -> str:
    """Pull iPhone model from free text (client reply / chat)."""
    if not text:
        return ""
    m = re.search(
        r"iphone\\s*(?:se\\s*)?(?:\\d{1,2}|x|xr|xs)"
        r"(?:\\s*pro)?(?:\\s*max)?(?:\\s*plus)?(?:\\s*mini)?(?:\\s*air)?|"
        r"(?:^|[^\\d])(1[3-7])\\s*(?:pm|p\\s*m|pro\\s*max|пм|pro\\s*м)"
        r"(?:\\s|$|[^a-zа-я])|"
        r"\\b(?:1[3-7])\\s*pro\\s*max\\b|"
        r"\\b(?:1[3-7])\\s*pro\\b|"
        r"\\b(?:1[3-7])\\s*mini\\b|"
        r"\\b(?:1[3-7])\\s*plus\\b|"
        r"\\b(?:1[3-7])\\s*air\\b|"
        r"\\b(?:1[3-7])\\s*e\\b|"
        r"\\b(?:1[3-7])\\b",
        text,
        re.I,
    )
    if not m:
        return ""
    g = m.group(0).strip()
    s = re.search(r"(1[3-7])\\s*(?:pm|p\\s*m|pro\\s*max|пм|pro\\s*м)", g, re.I)
    if s:
        return f"iPhone {s.group(1)} Pro Max"
    return g
'''
    t = t[:old_hint_start] + new_hint + t[old_hint_end:]
    print("OK model hint")

needle = (
    '        if "неизвестный код" in parts_join.lower():\n'
    '            return PanicHit(\n'
    '                "SMC PANIC → код не в таблице",'
)
inject = (
    '        known_decoded = [(c, p) for c, p in decoded if "неизвестный код" not in p.lower()]\n'
    "        if known_decoded and len(known_decoded) < len(decoded):\n"
    '            lines = [f"0x{c:X} → {p}" for c, p in decoded]\n'
    "            seen_p = []\n"
    "            for _, p in known_decoded:\n"
    '                for piece in re.split(r"\\s*\\+|\\s+и\\s+", p):\n'
    "                    piece = piece.strip()\n"
    "                    if piece and piece not in seen_p:\n"
    "                        seen_p.append(piece)\n"
    '            parts_join = " и ".join(seen_p) if seen_p else known_decoded[0][1]\n'
    "            low = parts_join.lower()\n"
    "            n_parts = len(seen_p)\n"
    '            detail = f"SMC BSC, группа «{family}». " + " | ".join(lines) + "."\n'
    "            steps = (\n"
    '                "Менять именно эту деталь (и проверить её коннектор на плате). "\n'
    '                "Просто отключить датчик нельзя — паника останется."\n'
    "            )\n"
    "            if n_parts > 1:\n"
    '                steps = "Менять указанные детали (и проверить коннекторы на плате)."\n'
    "            return PanicHit(\n"
    '                "SMC PANIC → датчик по коду",\n'
    "                parts_join,\n"
    "                detail,\n"
    '                "высокая",\n'
    "                steps,\n"
    "            )\n"
    '        if "неизвестный код" in parts_join.lower():\n'
    "            return PanicHit(\n"
    '                "SMC PANIC → код не в таблице",'
)
if "known_decoded" not in t and needle in t:
    t = t.replace(needle, inject, 1)
    print("OK smc known wins")
elif "known_decoded" in t:
    print("SKIP smc")

P.write_text(t, encoding="utf-8")
print("WROTE")