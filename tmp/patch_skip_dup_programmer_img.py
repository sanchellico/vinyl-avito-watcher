#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/conversation_service.py")
t = p.read_text(encoding="utf-8")
old = '''            # Не замолкать: дальше программатор (как после ответа про самовывоз)
            if _Path(PROGRAMMER_IMAGE_PATH).is_file():
                after.append(
                    {"type": "text", "content": PROGRAMMER_FOLLOWUP_TEXT}
                )
                after.append(
                    {"type": "image", "path": PROGRAMMER_IMAGE_PATH}
                )
'''
new = '''            # Не замолкать: дальше программатор (как после ответа про самовывоз)
            if _Path(PROGRAMMER_IMAGE_PATH).is_file():
                after.append(
                    {"type": "text", "content": PROGRAMMER_FOLLOWUP_TEXT}
                )
                # Не слать ту же картинку второй раз, если адрес = программатор
                same = False
                try:
                    ap = _Path(ADDRESS_IMAGE_PATH)
                    pp = _Path(PROGRAMMER_IMAGE_PATH)
                    if ap.is_file() and pp.is_file():
                        same = (
                            ap.resolve() == pp.resolve()
                            or (
                                ap.stat().st_size == pp.stat().st_size
                                and ap.read_bytes() == pp.read_bytes()
                            )
                        )
                except Exception:
                    same = False
                if not same:
                    after.append(
                        {"type": "image", "path": PROGRAMMER_IMAGE_PATH}
                    )
'''
if old not in t:
    raise SystemExit("old not found")
p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
import py_compile
py_compile.compile(str(p), doraise=True)
print("COMPILE_OK")
