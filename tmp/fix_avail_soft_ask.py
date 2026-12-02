#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")
old = (
    '    r"(?:камер|фронталк\\w*|селфи).{0,30}(?:есть|наличи|имеется|прода)",\n'
    '    r"|не\\s+найд[её]т|найд[её]тся|завалял",\n'
    "    re.IGNORECASE,\n"
    ")\n"
)
new = (
    '    r"(?:камер|фронталк\\w*|селфи).{0,30}(?:есть|наличи|имеется|прода)|"\n'
    '    r"не\\s+найд[её]т|найд[её]тся|завалял",\n'
    "    re.IGNORECASE,\n"
    ")\n"
)
if old not in t:
    raise SystemExit("old not found")
p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK fixed")
import py_compile

py_compile.compile(str(p), doraise=True)
print("COMPILE_OK")
