#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")
old = (
    'r"почему.{0,25}(?:дорож|долго|сложн|5000|пять)|"\n'
    '            r"зачем.{0,20}(?:дорож|так\\s+долго)|"'
)
new = (
    'r"почему.{0,30}(?:дорож|дорог|долго|сложн|5000|пять)|"\n'
    '            r"зачем.{0,25}(?:дорож|дорог|так\\s+долго)|"'
)
if old not in t:
    raise SystemExit("old not found")
p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
