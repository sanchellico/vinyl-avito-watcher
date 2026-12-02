#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/faq_rules.py")
t = p.read_text(encoding="utf-8")
bad = (
    '        return piece\n\n'
    '        if re.search(r"гироскоп|sandwich|межплат|сэндвич", part_l):\n'
    '        return None  # ремонт sandwich/платы, не лот шлейфа\n'
    '    if re.search(r"фронт|proximity'
)
good = (
    '        return piece\n\n'
    '    if re.search(r"гироскоп|sandwich|межплат|сэндвич", part_l):\n'
    '        return None  # ремонт sandwich/платы, не лот шлейфа\n'
    '    if re.search(r"фронт|proximity'
)
if bad in t:
    t = t.replace(bad, good, 1)
    print("OK indent")
else:
    print("SKIP indent", "already ok" if "    if re.search(r\"гироскоп" in t else "missing")

old_def = """def panic_part_defers_catalog(part: str) -> bool:
    \"\"\"Датчик из лога (барометр/компас): каталог не сразу — только по вопросу.\"\"\"
    p = _t(part or "")
    if not p:
        return False
    if re.search(r"шлейф|разъ[её]м|крышк|акб|плат|дисплей|камер", p):
        return False
    return bool(re.search(r"барометр|air-pressure|компас|eiger", p))"""

new_def = """def panic_part_defers_catalog(part: str) -> bool:
    \"\"\"Датчик/плата без готового лота — каталог не сразу.\"\"\"
    p = _t(part or "")
    if not p:
        return False
    if re.search(r"гироскоп|sandwich|межплат|сэндвич", p):
        return True
    if re.search(r"шлейф|разъ[её]м|крышк|акб|дисплей|камер", p):
        return False
    if re.search(r"\\bплат", p):
        return False
    return bool(re.search(r"барометр|air-pressure|компас|eiger", p))"""

if "гироскоп|sandwich" in t[t.find("def panic_part_defers_catalog"): t.find("def panic_part_defers_catalog")+600]:
    print("SKIP defers")
elif old_def in t:
    t = t.replace(old_def, new_def, 1)
    print("OK defers")
else:
    print("WARN defers not patched")

p.write_text(t, encoding="utf-8")