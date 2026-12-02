#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/conversation_service.py")
t = p.read_text(encoding="utf-8")
broken = '''                text = f"{greeting_prefix}{block}"
                if len(text) > 980:
                    text = text[:960].rsplit("
", 1)[0] + "
…"
'''
fixed = (
    '                text = f"{greeting_prefix}{block}"\n'
    "                if len(text) > 980:\n"
    '                    text = text[:960].rsplit("\\n", 1)[0] + "\\n…"\n'
)
if broken not in t:
    raise SystemExit("broken block not found")
p.write_text(t.replace(broken, fixed, 1), encoding="utf-8")
print("OK")
