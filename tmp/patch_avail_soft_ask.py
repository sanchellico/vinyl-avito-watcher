#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")
start = t.index("AVAILABILITY_Q_RE = re.compile")
# end at next def
end = t.index("\ndef is_rear_main_camera_context", start)
block = t[start:end]
if "завалял" in block:
    print("availability already patched")
else:
    new = block.replace(
        "    re.IGNORECASE,\n)\n",
        '    r"|не\\s+найд[её]т|найд[её]тся|завалял",\n    re.IGNORECASE,\n)\n',
        1,
    )
    if new == block:
        raise SystemExit("FAIL: no change\n" + repr(block[-300:]))
    p.write_text(t[:start] + new + t[end:], encoding="utf-8")
    print("OK availability")

# smoke compile
import py_compile
py_compile.compile(str(p), doraise=True)
print("COMPILE_OK")
