from pathlib import Path
import re
import sys

path = Path("/root/avito-bot/app/services/ad_description_service.py")
src = path.read_text(encoding="utf-8")
orig = src

# 1) PARTS list — add empty_frame after middle_frame
if '"empty_frame"' not in src:
    src = src.replace(
        '    ("middle_frame", "Корпус"),\n    ("main_camera", "Камера осн."),',
        '    ("middle_frame", "Корпус"),\n'
        '    ("empty_frame", "Пустой корпус"),\n'
        '    ("main_camera", "Камера осн."),',
    )

# 2) PART_TITLE_KEYWORDS
if '"empty_frame"' not in src.split("PART_TITLE_KEYWORDS", 1)[1][:500]:
    src = src.replace(
        '    "middle_frame": ("корпус", "средн"),\n    "main_camera":',
        '    "middle_frame": ("корпус", "средн"),\n'
        '    "empty_frame": ("пустой", "корпус"),\n'
        '    "main_camera":',
    )

# 3) Advantage banks for empty housing (after ADVANTAGE_LINES)
if "EMPTY_FRAME_ADVANTAGE_LINES" not in src:
    src = src.replace(
        "FACTORY_LINE = \"Это именно заводской оригинал с разборки.\"",
        '''EMPTY_FRAME_ADVANTAGE_LINES = [
    "Удобство установки: шлейфы встают как положено — в отличие от китайских аналогов.",
    "Плюс к установке: оригинальные посадочные — шлейфы садятся штатно, не как на китайских копиях.",
    "Удобно ставить: шлейфы встают на свои места как надо, в отличие от китайских аналогов.",
    "Посадка оригинальная: шлейфы ложатся как положено — китайские аналоги так не умеют.",
]

FACTORY_LINE = "Это именно заводской оригинал с разборки."''',
    )

# 4) _needs_sim_choice — include empty_frame
src = src.replace(
    '    if part != "middle_frame":\n        return False',
    '    if part not in ("middle_frame", "empty_frame"):\n        return False',
)

# 5) _product_name_for_intro — empty_frame block before main_camera
if 'if part == "empty_frame":' not in src:
    src = src.replace(
        '    if part == "main_camera":\n        return f"основная камера {nice}"',
        '''    if part == "empty_frame":
        name = f"пустой корпус {nice}"
        if state.get("sim_type") == "esim":
            name += " eSIM"
        elif state.get("sim_type") == "sim":
            name += " SIM"
        return name
    if part == "main_camera":
        return f"основная камера {nice}"''',
    )

# 6) _condition_paragraph — empty_frame handling
old_cond = '''    if part in ("back_cover", "middle_frame"):
        cond = state.get("body_cond", "ideal")
        text = _cond_body_text(
            cond if cond != "service" else "ideal", allow_service=False
        )
        if part == "middle_frame" and state.get("sim_type") in ("sim", "esim"):
            text = f"{text} {_sim_block(state['sim_type'])}"
        return text'''

new_cond = '''    if part in ("back_cover", "middle_frame", "empty_frame"):
        cond = state.get("body_cond", "ideal")
        text = _cond_body_text(
            cond if cond != "service" else "ideal", allow_service=False
        )
        if part == "empty_frame":
            empty_bits = random.choice(
                [
                    "Пустой корпус без шлейфов: ровный, не гнутый, линзы камер родные.",
                    "Это пустой корпус — без шлейфов. Рамка ровная, не гнутая; линзы камер родные.",
                    "Пустой (без шлейфов). Корпус ровный, без изгиба; линзы камер — родные заводские.",
                    "Пустой корпус без шлейфов. Геометрия ровная, не гнутый; линзы камер оригинальные.",
                ]
            )
            text = f"{empty_bits} {text}"
            if state.get("sim_type") in ("sim", "esim"):
                text = f"{text} {_sim_block(state['sim_type'])}"
            return text
        if part == "middle_frame" and state.get("sim_type") in ("sim", "esim"):
            text = f"{text} {_sim_block(state['sim_type'])}"
        return text'''

if old_cond not in src:
    print("FAIL: condition block not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_cond, new_cond)

# 7) _advantages_paragraph — part-aware
old_adv = '''def _advantages_paragraph() -> str:
    # one or two advantage lines, unique mix
    primary = random.choice(ADVANTAGE_LINES)
    if random.random() < 0.35:
        extra = random.choice([a for a in ADVANTAGE_LINES if a != primary])
        return f"{primary} {extra}"
    return primary'''

new_adv = '''def _advantages_paragraph(part: str = "") -> str:
    # one or two advantage lines, unique mix
    pool = EMPTY_FRAME_ADVANTAGE_LINES if part == "empty_frame" else ADVANTAGE_LINES
    primary = random.choice(pool)
    if part == "empty_frame":
        # keep empty-frame advantages focused; optionally add one generic original line
        if random.random() < 0.25:
            extra = random.choice(ADVANTAGE_LINES)
            return f"{primary} {extra}"
        return primary
    if random.random() < 0.35:
        extra = random.choice([a for a in pool if a != primary])
        return f"{primary} {extra}"
    return primary'''

if old_adv not in src:
    print("FAIL: advantages fn not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_adv, new_adv)

# Update call site
src = src.replace(
    "(advantages_text or _advantages_paragraph()).strip(),",
    "(advantages_text or _advantages_paragraph(part)).strip(),",
)

# 8) _title for empty_frame
old_title = '''    if part in ("back_cover", "middle_frame"):
        kind = "Задняя крышка" if part == "back_cover" else "Корпус"
        cond = state.get("body_cond", "ideal")
        suffix = _cond_title_suffix(cond if cond != "service" else "ideal")
        title = f"{kind} {nice} оригинал {suffix}".rstrip()
        if part == "middle_frame" and state.get("sim_type") == "esim":
            title += " eSIM"
        elif part == "middle_frame" and state.get("sim_type") == "sim":
            title += " SIM"
        return title'''

new_title = '''    if part in ("back_cover", "middle_frame", "empty_frame"):
        if part == "back_cover":
            kind = "Задняя крышка"
        elif part == "empty_frame":
            kind = "Пустой корпус"
        else:
            kind = "Корпус"
        cond = state.get("body_cond", "ideal")
        suffix = _cond_title_suffix(cond if cond != "service" else "ideal")
        title = f"{kind} {nice} оригинал {suffix}".rstrip()
        if part in ("middle_frame", "empty_frame") and state.get("sim_type") == "esim":
            title += " eSIM"
        elif part in ("middle_frame", "empty_frame") and state.get("sim_type") == "sim":
            title += " SIM"
        return title'''

if old_title not in src:
    print("FAIL: title block not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_title, new_title)

# 9) _facts_lines
old_facts = '''    if part in ("back_cover", "middle_frame"):
        lines.append(
            "состояние: "
            + _condition_class_fact(state.get("body_cond") or "ideal")
        )
    if part == "middle_frame" and state.get("sim_type"):
        lines.append(f"SIM: {state.get('sim_type')}")'''

new_facts = '''    if part in ("back_cover", "middle_frame", "empty_frame"):
        lines.append(
            "состояние: "
            + _condition_class_fact(state.get("body_cond") or "ideal")
        )
    if part == "empty_frame":
        lines.append(
            "комплектация: пустой корпус без шлейфов; ровный, не гнутый; линзы камер родные"
        )
        lines.append(
            "плюсы для ADVANTAGES: удобство установки — шлейфы встают как положено, "
            "в отличие от китайских аналогов"
        )
    if part in ("middle_frame", "empty_frame") and state.get("sim_type"):
        lines.append(f"SIM: {state.get('sim_type')}")'''

if old_facts not in src:
    print("FAIL: facts block not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_facts, new_facts)

# 10) Wizard: model select — treat empty_frame like body
src = src.replace(
    '        if part in ("back_cover", "middle_frame"):\n'
    '            state["step"] = "body_cond"\n'
    '            await set_state(user_id, state)\n'
    '            return (\n'
    '                f"Модель: <b>{_model_label(model)}</b>\\nСостояние:",\n'
    '                body_cond_keyboard(),\n'
    '                False,\n'
    '            )',
    '        if part in ("back_cover", "middle_frame", "empty_frame"):\n'
    '            state["step"] = "body_cond"\n'
    '            await set_state(user_id, state)\n'
    '            return (\n'
    '                f"Модель: <b>{_model_label(model)}</b>\\nСостояние:",\n'
    '                body_cond_keyboard(),\n'
    '                False,\n'
    '            )',
)

# 11) SIM prompt text — mention empty frame mildly (same question is fine)
# already uses _needs_sim_choice which we updated

# 12) LLM system hint for empty frame advantages
if "пустой корпус без шлейфов" not in src:
    src = src.replace(
        "2) ADVANTAGES — преимущества заводского оригинала: надёжное крепкое решение для ремонта, максимальное качество и т.п.",
        "2) ADVANTAGES — преимущества заводского оригинала: надёжное крепкое решение для ремонта, максимальное качество и т.п. "
        "Для пустого корпуса (empty_frame) обязательно подчеркни удобство установки: шлейфы встают как положено, в отличие от китайских аналогов.",
    )
    src = src.replace(
        "Не выдумывай цены и циклы. Без адреса/Ефимова.",
        "Для empty_frame в CONDITION обязательно отрази: пустой без шлейфов; ровный / не гнутый; линзы камер родные; плюс выбранный класс состояния.\n"
        "Не выдумывай цены и циклы. Без адреса/Ефимова.",
    )

if src == orig:
    print("FAIL: no changes applied", file=sys.stderr)
    sys.exit(1)

path.write_text(src, encoding="utf-8")
print(f"OK patched {path} (+{len(src)-len(orig)} chars)")
# sanity
for needle in (
    "empty_frame",
    "EMPTY_FRAME_ADVANTAGE_LINES",
    "Пустой корпус",
    "без шлейфов",
):
    print(f"  has {needle}: {needle in src}")
