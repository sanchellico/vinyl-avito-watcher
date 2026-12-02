#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")

old = '''            for m in re.finditer(pat, blob, re.IGNORECASE):
                span_start = m.start()
                window = blob[max(0, span_start - 40) : m.end() + 20]
                if re.search(
                    r"ориентир|около\\s+\\d|замен\\w*\\s+(?:задн|крышк)|работа\\s+одна",
                    window,
                    re.I,
                ):
                    continue
'''

new = '''            for m in re.finditer(pat, blob, re.IGNORECASE):
                # только внутри самого совпадения — иначе «ориентир 5000» из
                # соседней реплики убивает каталожную «крышка — 7600₽»
                matched = m.group(0) or ""
                if re.search(
                    r"ориентир|около\\s+\\d|замен\\w*\\s+(?:задн|крышк)|работа\\s+одна",
                    matched,
                    re.I,
                ):
                    continue
'''

if old not in t:
    raise SystemExit("FAIL")
p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
