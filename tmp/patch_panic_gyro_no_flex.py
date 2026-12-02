#!/usr/bin/env python3
"""Gyro/sandwich SMC: плата/микросхема, не нижний шлейф из каталога."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
DEC = Path("/root/avito-bot/app/services/panic_decoder.py")

_GYRO_RE = r"гироскоп|sandwich|межплат|сэндвич"


def patch_faq() -> None:
    t = FAQ.read_text(encoding="utf-8")
    marker = "if re.search(r\"фронт|proximity"
    insert = (
        f"    if re.search(r\"{_GYRO_RE}\", part_l):\n"
        "        return None  # ремонт sandwich/платы, не лот шлейфа\n"
    )
    if insert.strip() in t:
        print("SKIP faq catalog insert")
    elif marker not in t:
        raise SystemExit("FAIL faq marker")
    else:
        t = t.replace(marker, insert + "    " + marker, 1)
        print("OK panic_part_to_catalog_query")

    old_def = (
        '    if re.search(r"шлейф|разъ[её]м|крышк|акб|плат|дисплей|камер", p):\n'
        "        return False\n"
        '    return bool(re.search(r"барометр|air-pressure|компас|eiger", p))'
    )
    new_def = (
        '    if re.search(r"шлейф|разъ[её]м|крышк|акб|дисплей|камер", p):\n'
        "        return False\n"
        f'    if re.search(r"{_GYRO_RE}", p):\n'
        "        return True\n"
        '    if re.search(r"\\bплат", p) and not re.search(r"гироскоп|sandwich", p):\n'
        "        return False\n"
        '    return bool(re.search(r"барометр|air-pressure|компас|eiger", p))'
    )
    if new_def[:40] in t:
        print("SKIP faq defers")
    elif old_def not in t:
        raise SystemExit("FAIL panic_part_defers_catalog")
    else:
        t = t.replace(old_def, new_def, 1)
        print("OK panic_part_defers_catalog")

    note_fn = '''def panic_gyro_sandwich_reply(part: str = "") -> str:
    """Нет лота: отвал gyro/sandwich → пайка платы, не шлейф."""
    p = _t(part or "")
    if not re.search(r"гироскоп|sandwich|межплат|сэндвич", p):
        return ""
    return (
        "По этому panic нижний шлейф из каталога не нужен: "
        "в логе отвал гироскопа на нижнем ярусе платы (sandwich). "
        "Обычно пайка или замена микросхемы гироскопа на нижней части платы "
        "(или установка второго яруса), а не замена шлейфа разъёма. "
        "Если нужен ремонт у нас — напишите, оценим по осмотру."
    )


'''
    if "def panic_gyro_sandwich_reply" not in t:
        anchor = "def panic_part_defers_catalog(part: str) -> bool:"
        t = t.replace(anchor, note_fn + anchor, 1)
        print("OK panic_gyro_sandwich_reply")

    FAQ.write_text(t, encoding="utf-8")


def patch_decoder() -> None:
    t = DEC.read_text(encoding="utf-8")
    old = '        0x400: "гироскоп на нижней плате (sandwich)",'
    new = (
        '        0x400: "отвал гироскопа (sandwich — микросхема на плате, не шлейф)",'
    )
    if old in t:
        t = t.replace(old, new, 1)
        print("OK 13_mini map label")

    old2 = '        0x20000: "гироскоп на нижней плате (sandwich)",'
    new2 = '        0x20000: "отвал гироскопа (sandwich — микросхема на плате, не шлейф)",'
    if old2 in t:
        t = t.replace(old2, new2, 1)
        print("OK 14_pro map label")

    anchor = '        elif "компас" in low:\n'
    block = '''        elif "гироскоп" in low or "sandwich" in low or "межплат" in low:
            steps = (
                "В логе — отвал гироскопа на нижнем ярусе платы (sandwich). "
                "Нижний шлейф разъёма зарядки покупать не нужно: чаще пайка/замена "
                "микросхемы гироскопа на нижней части платы или установка второго яруса. "
                "Если нужен ремонт у нас — напишите, оценим по осмотру."
            )
        elif "компас" in low:
'''
    if 'elif "гироскоп" in low' in t:
        print("SKIP decoder steps")
    elif anchor not in t:
        raise SystemExit("FAIL build_smc_hit anchor")
    else:
        t = t.replace(anchor, block, 1)
        print("OK build_smc_hit gyro steps")

        DEC.write_text(t, encoding="utf-8")


def patch_conversation() -> None:
    CS = Path("/root/avito-bot/app/services/conversation_service.py")
    t = CS.read_text(encoding="utf-8")
    old = (
        "        query = panic_part_to_catalog_query(model, part)\n"
        "        if not query or not part:\n"
        "            return \"\"\n"
    )
    new = (
        "        query = panic_part_to_catalog_query(model, part)\n"
        "        if not query:\n"
        "            from app.services.faq_rules import panic_gyro_sandwich_reply\n"
        "            note = panic_gyro_sandwich_reply(part) if force else \"\"\n"
        "            return note\n"
        "        if not part:\n"
        "            return \"\"\n"
    )
    if "panic_gyro_sandwich_reply" in t:
        print("SKIP conversation")
    elif old not in t:
        raise SystemExit("FAIL conversation appendix")
    else:
        t = t.replace(old, new, 1)
        CS.write_text(t, encoding="utf-8")
        print("OK conversation appendix")


if __name__ == "__main__":
    patch_faq()
    patch_decoder()
    patch_conversation()
    print("DONE")