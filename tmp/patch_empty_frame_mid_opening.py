#!/usr/bin/env python3
"""Mid empty_frame: feminine opening «средняя часть корпуса… снята с устройства»;
CONDITION further refers as рама / шасси."""
from pathlib import Path

PATH = Path("/root/avito-bot/app/services/ad_description_service.py")
src = PATH.read_text()

OLD_NAME = '''    if part == "empty_frame":
        name = f"пустой корпус {nice}"
        if state.get("sim_type") == "esim":
            name += " eSIM"
        elif state.get("sim_type") == "sim":
            name += " SIM"
        return name'''

NEW_NAME = '''    if part == "empty_frame":
        if _is_empty_frame_mid_only(model):
            name = f"средняя часть корпуса {nice}"
        else:
            name = f"пустой корпус {nice}"
        if state.get("sim_type") == "esim":
            name += " eSIM"
        elif state.get("sim_type") == "sim":
            name += " SIM"
        return name'''

if OLD_NAME not in src:
    raise SystemExit("FAIL: empty_frame product name block not found")
src = src.replace(OLD_NAME, NEW_NAME, 1)

OLD_OPEN = '''def _part_is_feminine(part: str) -> bool:
    """Feminine only for naturally feminine part names (cover/camera)."""
    return part in ("back_cover", "main_camera", "front_camera")


def _opening_block(part: str, model: str, state: Dict[str, Any]) -> str:
    name = _product_name_for_intro(part, model, state)
    if _part_is_feminine(part):
        opener = random.choice(
            [
                f"В продаже оригинальная {name}, снятая с устройства.",
                f"В продаже оригинальная {name}, снятая с аппарата.",
                f"В продаже оригинальная {name}, снята с устройства.",
                f"В продаже оригинальная {name}, снята с аппарата.",
            ]
        )
    else:
        # Most parts are masculine: дисплей, шлейф, аккумулятор, корпус…
        opener = random.choice(
            [
                f"В продаже оригинальный {name}, снятый с аппарата.",
                f"В продаже оригинальный {name}, снятый с устройства.",
                f"В продаже оригинальный {name}, снят с аппарата.",
                f"В продаже оригинальный {name}, снят с устройства.",
            ]
        )
    return f"{opener} {FACTORY_LINE}"'''

NEW_OPEN = '''def _part_is_feminine(part: str, model: str = "") -> bool:
    """Feminine for cover/camera; also mid empty_frame («средняя часть корпуса»)."""
    if part in ("back_cover", "main_camera", "front_camera"):
        return True
    if part == "empty_frame" and _is_empty_frame_mid_only(model or ""):
        return True
    return False


def _opening_block(part: str, model: str, state: Dict[str, Any]) -> str:
    name = _product_name_for_intro(part, model, state)
    if _part_is_feminine(part, model):
        opener = random.choice(
            [
                f"В продаже оригинальная {name}, снятая с устройства.",
                f"В продаже оригинальная {name}, снятая с аппарата.",
                f"В продаже оригинальная {name}, снята с устройства.",
                f"В продаже оригинальная {name}, снята с аппарата.",
            ]
        )
    else:
        # Most parts are masculine: дисплей, шлейф, аккумулятор, корпус…
        opener = random.choice(
            [
                f"В продаже оригинальный {name}, снятый с аппарата.",
                f"В продаже оригинальный {name}, снятый с устройства.",
                f"В продаже оригинальный {name}, снят с аппарата.",
                f"В продаже оригинальный {name}, снят с устройства.",
            ]
        )
    return f"{opener} {FACTORY_LINE}"'''

if OLD_OPEN not in src:
    raise SystemExit("FAIL: opening block not found")
src = src.replace(OLD_OPEN, NEW_OPEN, 1)

OLD_COND_MID = '''                empty_bits = random.choice(
                    [
                        "Средняя часть корпуса — только рама, без шлейфов и без задней крышки. Ровная, не гнутая.",
                        "Это средняя часть (рама / шасси): без шлейфов, без задней крышки. Геометрия ровная, не гнутая.",
                        "Пустая рама — средняя часть корпуса без шлейфов и без задней крышки, ровная, не гнутая.",
                        "Только средняя часть корпуса (рама), без шлейфов и без задней крышки. Ровная, без изгиба.",
                    ]
                )'''

NEW_COND_MID = '''                empty_bits = random.choice(
                    [
                        "Рама без шлейфов и без задней крышки. Ровная, не гнутая.",
                        "Шасси: без шлейфов, без задней крышки. Геометрия ровная, не гнутая.",
                        "Только рама — без шлейфов и без задней крышки, ровная, не гнутая.",
                        "Рама / шасси без шлейфов и без задней крышки. Ровная, без изгиба.",
                    ]
                )'''

if OLD_COND_MID not in src:
    raise SystemExit("FAIL: mid condition variants not found")
src = src.replace(OLD_COND_MID, NEW_COND_MID, 1)

OLD_TITLE = '''        elif part == "empty_frame":
            kind = "Пустой корпус"'''

NEW_TITLE = '''        elif part == "empty_frame":
            kind = (
                "Средняя часть корпуса"
                if _is_empty_frame_mid_only(model)
                else "Пустой корпус"
            )'''

if OLD_TITLE not in src:
    raise SystemExit("FAIL: empty_frame title not found")
src = src.replace(OLD_TITLE, NEW_TITLE, 1)

OLD_FACTS_MID = '''            lines.append(
                "комплектация: средняя часть корпуса (только рама / шасси); "
                "без шлейфов; без задней крышки; линз камер НЕТ — не пиши про родные линзы"
            )'''

NEW_FACTS_MID = '''            lines.append(
                "OPENING: женский род — «В продаже оригинальная средняя часть корпуса …, "
                "снята/снятая с устройства»; дальше в тексте называй запчасть рама или шасси"
            )
            lines.append(
                "комплектация: средняя часть корпуса (только рама / шасси); "
                "без шлейфов; без задней крышки; линз камер НЕТ — не пиши про родные линзы"
            )'''

if OLD_FACTS_MID not in src:
    raise SystemExit("FAIL: mid facts not found")
src = src.replace(OLD_FACTS_MID, NEW_FACTS_MID, 1)

PATH.write_text(src)
print("OK patched opening/title/condition/facts")
