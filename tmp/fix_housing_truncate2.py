#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/conversation_service.py")
t = p.read_text(encoding="utf-8")
idx = t.find("max_items=4")
if idx < 0:
    raise SystemExit("no max_items")
ret = t.find('            return {"text": text}', idx)
if ret < 0:
    raise SystemExit("return not found")
chunk = t[idx:ret]
if chunk.count("len(text) > 980") >= 2:
    print("already")
else:
    insert = (
        "            if len(text) > 980:\n"
        '                text = text[:960].rsplit("\\n", 1)[0] + "\\n…"\n'
    )
    t = t[:ret] + insert + t[ret:]
    p.write_text(t, encoding="utf-8")
    print("OK")
