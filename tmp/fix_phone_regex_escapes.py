#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")
start = t.index("PHONE_CATEGORY_RE = re.compile")
end = t.index("PICKUP_PRICE_PHONE_CAP_RUB")
new = r'''PHONE_CATEGORY_RE = re.compile(r"телефон", re.IGNORECASE)

# Title looks like a whole device (not a spare part / accessory listing).
_PHONE_TITLE_DEVICE_RE = re.compile(
    r"\biphone\b|\bайфон\b|\bsamsung\b|\bgalaxy\b|\bxiaomi\b|\bredmi\b|"
    r"\bpixel\b|\bhonor\b|\brealme\b|\bтелефон\b|\bсмартфон\b",
    re.IGNORECASE,
)
_PHONE_TITLE_PART_BLOCK_RE = re.compile(
    r"дисплей|экран|аккумулятор|\bакб\b|батаре|камер|корпус|шлейф|крышк|"
    r"плат[аы]|разъ[её]м|стекл|тачскрин|динамик|вибро|антенн|кнопк|"
    r"симов|sim[\s-]?лоток|зарядк|кабел|чехол|плёнк|пленк|адаптер|"
    r"программатор|инструмент|контроллер",
    re.IGNORECASE,
)

'''
p.write_text(t[:start] + new + t[end:], encoding="utf-8")
t2 = p.read_text(encoding="utf-8")
chunk = t2[t2.index("PHONE_CATEGORY_RE") : t2.index("PICKUP_PRICE_PHONE_CAP_RUB") + 30]
assert "\x08" not in chunk, repr(chunk[:300])
assert r"\biphone\b" in chunk
print("FIXED OK")
print(chunk[:350])
