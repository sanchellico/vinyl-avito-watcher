#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
text = p.read_text(encoding="utf-8")
old = '''    awaiting = bot_asked_damage_clarify(history, last_bot_msg)
    bare = is_bare_broken_device_notice(msg)
    front = wants_front_glass_service(msg, history)
    rear = wants_rear_glass_service(msg, history)

    if not (awaiting or bare or front or rear):
        return None
'''
new = '''    awaiting = bot_asked_damage_clarify(history, last_bot_msg)
    bare = is_bare_broken_device_notice(msg)
    front = wants_front_glass_service(msg, history)
    rear = wants_rear_glass_service(msg, history)
    # «Сколько?» после «трещина на экране» — контекст из недавних user-сообщений
    if awaiting and not front and not rear:
        for m in reversed(history or []):
            if m.get("role") != "user":
                continue
            prev = m.get("content") or ""
            if wants_front_glass_service(prev, history) or _SCREEN_CRACK_RE.search(
                _t(prev)
            ):
                front = True
            if wants_rear_glass_service(prev, history):
                rear = True
            if front or rear:
                break

    if not (awaiting or bare or front or rear):
        return None
'''
if old not in text:
    raise SystemExit("old not found")
if text.count(old) != 1:
    raise SystemExit(f"count={text.count(old)}")
p.write_text(text.replace(old, new, 1), encoding="utf-8")
print("OK")
