#!/usr/bin/env python3
from pathlib import Path
import py_compile

p = Path("/root/avito-bot/app/services/conversation_service.py")
t = p.read_text(encoding="utf-8")

start = t.find('                    for sr in results:\n                        bind_info = ""')
if start < 0:
    raise SystemExit("start not found")
end = t.find("        # --- Китайское заднее стекло", start)
if end < 0:
    raise SystemExit("end not found")

fixed = (
    '                    for sr in results:\n'
    '                        bind_info = ""\n'
    '                        if sr.get("bind_status"):\n'
    '                            bind_info = f" ({sr[\'bind_status\']})"\n'
    '                        lines.append(\n'
    '                            f"• {sr[\'title\']} — {sr[\'price\']}₽{bind_info}\\n{sr[\'url\']}"\n'
    '                        )\n'
    '                    text = "\\n".join(lines)\n'
    '            return {"text": text}\n\n'
    '        '
)

t = t[:start] + fixed + t[end:]
p.write_text(t, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
py_compile.compile("/root/avito-bot/app/services/faq_rules.py", doraise=True)
print("OK")
# show the fixed region
tt = p.read_text(encoding="utf-8")
i = tt.find("catalog_kind = rear_svc")
print(tt[i : i + 900])
