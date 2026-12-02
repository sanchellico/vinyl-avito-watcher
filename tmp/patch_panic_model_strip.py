#!/usr/bin/env python3
from pathlib import Path

P = Path("/root/avito-bot/app/services/faq_rules.py")
t = P.read_text(encoding="utf-8")
old = """    if m:
        model = m.group(1).strip()
    if not model:
        from app.services.panic_decoder import extract_model_hint_from_text

        model = extract_model_hint_from_text(plain) or \"\"
"""
# Fix: the file on disk has `or ""` without backslashes
old = (
    "    if m:\n"
    "        model = m.group(1).strip()\n"
    "    if not model:\n"
    "        from app.services.panic_decoder import extract_model_hint_from_text\n"
    "\n"
    '        model = extract_model_hint_from_text(plain) or ""\n'
)
new = (
    "    if m:\n"
    "        model = m.group(1).strip()\n"
    '        model = re.sub(r"\\s*\\(product\\s+[^)]+\\)\\s*$", "", model, flags=re.I).strip()\n'
    "    if not model:\n"
    "        from app.services.panic_decoder import extract_model_hint_from_text\n"
    "\n"
    '        model = extract_model_hint_from_text(plain) or ""\n'
)
if old not in t:
    raise SystemExit("not found")
P.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
