#!/usr/bin/env python3
"""empty_frame for iPhone 17 Pro / 17 Pro Max: корпус (not mid-frame),
без задней крышки и без шлейфов, линзы камер оригинальные."""
from pathlib import Path

PATH = Path("/root/avito-bot/app/services/ad_description_service.py")
src = PATH.read_text()

OLD_MID = '''def _is_empty_frame_mid_only(model: str) -> bool:
    """Empty housing = middle frame / рама only (no back cover, no camera lenses).

    Applies to: iPhone 14, 14 Plus, and entire 15 / 16 / 17 lines.
    Not for 11–13 or 14 Pro / 14 Pro Max (those still ship with rear glass / lenses).
    """
    if _is_iphone_14_plain(model):
        return True
    gen = _iphone_generation(model)
    return gen is not None and gen >= 15'''

NEW_MID = '''def _is_empty_frame_17_pro(model: str) -> bool:
    """iPhone 17 Pro / 17 Pro Max empty housing — full chassis w/ lenses, no back cover."""
    if _iphone_generation(model) != 17:
        return False
    return bool(re.search(r"\\bpro\\b", (model or "").lower()))


def _is_empty_frame_mid_only(model: str) -> bool:
    """Empty housing = middle frame / рама only (no back cover, no camera lenses).

    Applies to: iPhone 14, 14 Plus, 15 / 16 lines, and 17 / 17 Plus / 17e.
    Not for 11–13, 14 Pro / 14 Pro Max (glass), or 17 Pro / 17 Pro Max (separate template).
    """
    if _is_empty_frame_17_pro(model):
        return False
    if _is_iphone_14_plain(model):
        return True
    gen = _iphone_generation(model)
    return gen is not None and gen >= 15'''

if OLD_MID not in src:
    raise SystemExit("FAIL: mid_only helper not found")
src = src.replace(OLD_MID, NEW_MID, 1)

OLD_NAME = '''    if part == "empty_frame":
        if _is_empty_frame_mid_only(model):
            name = f"средняя часть корпуса {nice}"
        else:
            name = f"пустой корпус {nice}"'''

NEW_NAME = '''    if part == "empty_frame":
        if _is_empty_frame_17_pro(model):
            name = f"корпус {nice}"
        elif _is_empty_frame_mid_only(model):
            name = f"средняя часть корпуса {nice}"
        else:
            name = f"пустой корпус {nice}"'''

if OLD_NAME not in src:
    raise SystemExit("FAIL: product name block not found")
src = src.replace(OLD_NAME, NEW_NAME, 1)

OLD_COND = '''            if _is_empty_frame_mid_only(model):
                empty_bits = random.choice(
                    [
                        "Рама без шлейфов и без задней крышки. Ровная, не гнутая.",
                        "Шасси: без шлейфов, без задней крышки. Геометрия ровная, не гнутая.",
                        "Только рама — без шлейфов и без задней крышки, ровная, не гнутая.",
                        "Рама / шасси без шлейфов и без задней крышки. Ровная, без изгиба.",
                    ]
                )
            else:
                empty_bits = random.choice(
                    [
                        "Пустой корпус без шлейфов: ровный, не гнутый, линзы камер родные.",
                        "Это пустой корпус — без шлейфов. Рамка ровная, не гнутая; линзы камер родные.",
                        "Пустой (без шлейфов). Корпус ровный, без изгиба; линзы камер — родные заводские.",
                        "Пустой корпус без шлейфов. Геометрия ровная, не гнутый; линзы камер оригинальные.",
                    ]
                )'''

NEW_COND = '''            if _is_empty_frame_17_pro(model):
                empty_bits = random.choice(
                    [
                        "Корпус без задней крышки и без шлейфов. Ровный, не гнутый; линзы камер оригинальные, не менялись.",
                        "Без задней крышки и без шлейфов. Геометрия ровная; линзы камер — оригинальные, не менялись.",
                        "Корпус снят с устройства: без задней крышки, без шлейфов; линзы камер оригинальные, не менялись.",
                        "Без крышки сзади и без шлейфов. Ровный, без изгиба; линзы камер оригинальные, не менялись.",
                    ]
                )
            elif _is_empty_frame_mid_only(model):
                empty_bits = random.choice(
                    [
                        "Рама без шлейфов и без задней крышки. Ровная, не гнутая.",
                        "Шасси: без шлейфов, без задней крышки. Геометрия ровная, не гнутая.",
                        "Только рама — без шлейфов и без задней крышки, ровная, не гнутая.",
                        "Рама / шасси без шлейфов и без задней крышки. Ровная, без изгиба.",
                    ]
                )
            else:
                empty_bits = random.choice(
                    [
                        "Пустой корпус без шлейфов: ровный, не гнутый, линзы камер родные.",
                        "Это пустой корпус — без шлейфов. Рамка ровная, не гнутая; линзы камер родные.",
                        "Пустой (без шлейфов). Корпус ровный, без изгиба; линзы камер — родные заводские.",
                        "Пустой корпус без шлейфов. Геометрия ровная, не гнутый; линзы камер оригинальные.",
                    ]
                )'''

if OLD_COND not in src:
    raise SystemExit("FAIL: condition block not found")
src = src.replace(OLD_COND, NEW_COND, 1)

OLD_TITLE = '''        elif part == "empty_frame":
            kind = (
                "Средняя часть корпуса"
                if _is_empty_frame_mid_only(model)
                else "Пустой корпус"
            )'''

NEW_TITLE = '''        elif part == "empty_frame":
            if _is_empty_frame_17_pro(model):
                kind = "Корпус"
            elif _is_empty_frame_mid_only(model):
                kind = "Средняя часть корпуса"
            else:
                kind = "Пустой корпус"'''

if OLD_TITLE not in src:
    raise SystemExit("FAIL: title block not found")
src = src.replace(OLD_TITLE, NEW_TITLE, 1)

OLD_FACTS = '''        if _is_empty_frame_mid_only(model):
            lines.append(
                "OPENING: женский род — «В продаже оригинальная средняя часть корпуса …, "
                "снята/снятая с устройства»; дальше в тексте называй запчасть рама или шасси"
            )
            lines.append(
                "комплектация: средняя часть корпуса (только рама / шасси); "
                "без шлейфов; без задней крышки; линз камер НЕТ — не пиши про родные линзы"
            )
            gen = _iphone_generation(model)
            if gen in (16, 17):
                lines.append(
                    "обязательно в CONDITION: обратите внимание — кнопка Camera Control отсутствует"
                )
        else:
            lines.append(
                "комплектация: пустой корпус без шлейфов; ровный, не гнутый; линзы камер родные"
            )
            gen = _iphone_generation(model)
            if gen is not None and 11 <= gen <= 14:
                lines.append(
                    "модели 11–14 Pro/Max-style: заднее стекло одно целое, "
                    "прочное и крепкое; родное оригинальное заднее стекло — только "
                    "при замене корпуса целиком — отрази это в CONDITION"
                )'''

NEW_FACTS = '''        if _is_empty_frame_17_pro(model):
            lines.append(
                "OPENING: мужской род — «В продаже оригинальный корпус …, "
                "снят/снятый с устройства» (не «средняя часть», не «пустой корпус»)"
            )
            lines.append(
                "комплектация: корпус без задней крышки и без шлейфов; "
                "линзы камер оригинальные, не менялись; ровный, не гнутый"
            )
            lines.append(
                "обязательно в CONDITION: обратите внимание — кнопка Camera Control отсутствует"
            )
        elif _is_empty_frame_mid_only(model):
            lines.append(
                "OPENING: женский род — «В продаже оригинальная средняя часть корпуса …, "
                "снята/снятая с устройства»; дальше в тексте называй запчасть рама или шасси"
            )
            lines.append(
                "комплектация: средняя часть корпуса (только рама / шасси); "
                "без шлейфов; без задней крышки; линз камер НЕТ — не пиши про родные линзы"
            )
            gen = _iphone_generation(model)
            if gen in (16, 17):
                lines.append(
                    "обязательно в CONDITION: обратите внимание — кнопка Camera Control отсутствует"
                )
        else:
            lines.append(
                "комплектация: пустой корпус без шлейфов; ровный, не гнутый; линзы камер родные"
            )
            gen = _iphone_generation(model)
            if gen is not None and 11 <= gen <= 14:
                lines.append(
                    "модели 11–14 Pro/Max-style: заднее стекло одно целое, "
                    "прочное и крепкое; родное оригинальное заднее стекло — только "
                    "при замене корпуса целиком — отрази это в CONDITION"
                )'''

if OLD_FACTS not in src:
    raise SystemExit("FAIL: facts block not found")
src = src.replace(OLD_FACTS, NEW_FACTS, 1)

# LLM system prompt — extend empty_frame guidance if present
marker = "если средняя часть/рама — пиши только раму без шлейфов и без задней крышки"
if marker in src:
    old_llm = None
    # find the full line containing marker
    for line in src.splitlines():
        if "Для empty_frame в CONDITION" in line or marker in line:
            if "empty_frame" in line or marker in line:
                pass
    # surgical append after mid guidance
    add = (
        "Для 17 Pro / 17 Pro Max empty_frame: это КОРПУС (не средняя часть) — "
        "без задней крышки и без шлейфов; линзы камер оригинальные, не менялись; "
        "opening мужской «оригинальный корпус … снят с устройства». "
    )
    if "Для 17 Pro / 17 Pro Max empty_frame" not in src:
        src = src.replace(
            "если средняя часть/рама — пиши только раму без шлейфов и без задней крышки, ",
            "если средняя часть/рама — пиши только раму без шлейфов и без задней крышки, "
            + add,
            1,
        )

PATH.write_text(src)
print("OK")
