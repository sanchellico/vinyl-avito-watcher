#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")

old = (
    '            "cover",\n'
    '            r"(?:задн\\w*\\s+)?(?:крышк\\w*|панел\\w*).{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"\n'
    '            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*(?:задн\\w*\\s+)?(?:крышк|панел)",\n'
)
new = (
    '            "cover",\n'
    '            r"(?:задн\\w*\\s+)?(?:крышк\\w*|панел\\w*).{0,90}?[—\\-–]?\\s*(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"\n'
    '            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*(?:задн\\w*\\s+)?(?:крышк|панел)",\n'
)
old_h = (
    '            "housing",\n'
    '            r"(?:корпус\\w*.{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"\n'
    '            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*корпус)",\n'
)
new_h = (
    '            "housing",\n'
    '            r"(?:корпус\\w*.{0,90}?[—\\-–]?\\s*(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"\n'
    '            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*корпус)",\n'
)

if old not in t:
    raise SystemExit("cover pat not found")
if old_h not in t:
    raise SystemExit("housing pat not found")
p.write_text(t.replace(old, new, 1).replace(old_h, new_h, 1), encoding="utf-8")
print("OK")
