#!/usr/bin/env python3
import re
from pathlib import Path

p = Path("/root/avito-bot/app/services/panic_decoder.py")
t = p.read_text(encoding="utf-8")

pat = re.compile(
    r"def build_text_sensor_hit\(blob: str\) -> Optional\[PanicHit\]:.*?"
    r"\ndef build_smc_hit",
    re.S,
)
new_fn = r'''def build_text_sensor_hit(blob: str) -> Optional[PanicHit]:
    """Parse Missing sensor(s): mic2 / Prs0 / TG0B → one part."""
    m = _MISSING_SENSOR_RE.search(blob or "")
    name = ""
    if m:
        raw = m.group(1)
        parts = re.findall(
            r"mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger",
            raw,
            re.I,
        )
        name = (parts[0] if parts else "").lower()
    if not name:
        m2 = re.search(
            r"(?:thermalmonitord|watchdog).{0,200}?"
            r"\b(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v|eiger)\b",
            blob or "",
            re.I | re.S,
        )
        if not m2:
            m2 = re.search(
                r"\b(mic-temp-sens[0-2]|mic[1-4]|prs[01]|tg[01][bv]|tb0v)\b",
                blob or "",
                re.I,
            )
        name = (m2.group(1) if m2 else "").lower()
    if not name:
        return None
    part = _TEXT_SENSOR_PARTS.get(name)
    if not part:
        return None
    return PanicHit(
        f"Missing sensor → {name}",
        part,
        f"В логе указан сенсор «{name}». Это и есть неисправный узел.",
        "высокая",
        "Менять именно эту деталь (и проверить её коннектор на плате).",
    )


def build_smc_hit'''

m = pat.search(t)
if not m:
    raise SystemExit("fn not found")
t = pat.sub(new_fn, t, count=1)
p.write_text(t, encoding="utf-8")
print("OK fixed build_text_sensor_hit")
