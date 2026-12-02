#!/usr/bin/env python3
from pathlib import Path

P = Path("/root/avito-bot/app/services/faq_rules.py")
t = P.read_text(encoding="utf-8")
old = '''    if not last:
        return None
    # Extract «Неисправная деталь: …» or «Менять/смотреть: …» or «→ …»
    m = re.search(
        r"[Нн]еисправная\\s+деталь\\s*:\\s*(.+?)(?:\\n|$)",
        last,
    )
    if not m:
        m = re.search(
            r"Менять/смотреть\\s*:\\s*(.+?)(?:\\n|$)",
            last,
        )
    if not m:
        m = re.search(
            r"0x[0-9A-Fa-f]+\\s*→\\s*(.+?)(?:\\s*\\|\\s*|\\n|$)",
            last,
        )
    part = (m.group(1) if m else "").strip()
    # strip html leftovers
    part = re.sub(r"<[^>]+>", "", part).strip(" .;")
    if not part or len(part) > 180:
        # fallback: first line with →
        m2 = re.search(r"→\\s*(.+?)(?:\\n|$)", last)
        part = (m2.group(1) if m2 else "").strip()
        part = re.sub(r"<[^>]+>", "", part).strip(" .;")
    if not part:
        return None
    err = ""
    me = re.search(r"[Оо]шибка\\s*:\\s*(.+?)(?:\\n|$)", last)
    if me:
        err = re.sub(r"<[^>]+>", "", me.group(1)).strip()
'''
new = '''    if not last:
        return None
    plain = re.sub(r"<[^>]+>", "", last)
    plain = plain.replace("&nbsp;", " ")
    # Extract «Неисправная деталь: …» — только имя детали, без хвоста
    m = re.search(
        r"[Нн]еисправная\\s+деталь\\s*:\\s*(.+?)(?:\\n|$)",
        plain,
    )
    if not m:
        m = re.search(
            r"Менять/смотреть\\s*:\\s*(.+?)(?:\\n|$)",
            plain,
        )
    if not m:
        m = re.search(
            r"0x[0-9A-Fa-f]+\\s*→\\s*([^.\\n|]+)",
            plain,
        )
    part = (m.group(1) if m else "").strip(" .;*")
    if part and len(part) > 120:
        part = part.split(".")[0].strip()
    if not part:
        return None
    err = ""
    me = re.search(r"[Оо]шибка\\s*:\\s*(.+?)(?:\\n|$)", plain)
    if me:
        err = me.group(1).strip(" .;*")
'''
if old not in t:
    raise SystemExit("anchor missing")
P.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
