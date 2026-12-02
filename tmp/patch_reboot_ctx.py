#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")
old2 = """    if not REBOOT_CAUSE_Q_RE.search(msg):
        # bare reboot symptom after we already talked? skip — let flex/LLM handle
        if re.search(r\"перезагруз|ребут|сам\\w*\\s+уход\", msg) and re.search(
            r\"из[- ]?за|почему|причин|быва\", msg
        ):
            return REBOOT_CAUSE_REPLY
        return None
    if remote:
        return REBOOT_REMOTE_REPLY
    return REBOOT_CAUSE_REPLY
"""
new2 = """    has_reboot_ctx = bool(
        re.search(r\"перезагруз|ребут|boot\\s*loop|сам\\w*\\s+уход\", msg)
    ) or any(
        re.search(
            r\"перезагруз|ребут|boot\\s*loop|panic-full\",
            _t(m.get(\"content\") or \"\"),
        )
        for m in (history or [])
    )
    if not REBOOT_CAUSE_Q_RE.search(msg):
        return None
    if not has_reboot_ctx and not remote:
        return None
    if remote:
        return REBOOT_REMOTE_REPLY
    return REBOOT_CAUSE_REPLY
"""
if old2 not in t:
    raise SystemExit("FAIL old2")
p.write_text(t.replace(old2, new2, 1), encoding="utf-8")
print("OK")
