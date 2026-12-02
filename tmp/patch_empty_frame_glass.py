from pathlib import Path
import sys

path = Path("/root/avito-bot/app/services/ad_description_service.py")
src = path.read_text(encoding="utf-8")
orig = src

HELPER = '''
def _is_iphone_14_plain(model: str) -> bool:
    """iPhone 14 / 14 Plus only (not Pro / Pro Max) — back glass is a separate cover."""
    m = (model or "").lower().replace("iphone", "").strip()
    tokens = m.split()
    if not tokens or tokens[0] != "14":
        return False
    # plain 14 or 14 plus
    rest = tokens[1:]
    if not rest:
        return True
    if rest == ["plus"]:
        return True
    return False


def _empty_frame_glass_or_chassis_note(model: str) -> str:
    """Model-specific note for empty housing ads.

    - 11…14 (except plain 14 / 14 Plus): one-piece strong rear glass;
      only full housing swap gives native original back glass.
    - iPhone 14 / 14 Plus: housing = middle frame / рама / шасси;
      rear cover is replaced separately.
    """
    gen = _iphone_generation(model)
    if _is_iphone_14_plain(model):
        return random.choice(
            [
                "На 14 / 14 Plus это средняя часть корпуса — рама / шасси; задняя крышка меняется отдельно.",
                "Важно: у iPhone 14 и 14 Plus корпус — это средняя часть (рама, шасси), заднее стекло/крышка идёт отдельно.",
                "Для 14 и 14 Plus продаётся средняя часть (рама / шасси); задняя крышка на этих моделях меняется отдельно.",
            ]
        )
    if gen is not None and 11 <= gen <= 14:
        return random.choice(
            [
                "Заднее стекло здесь одно целое — прочное и крепкое; родное оригинальное заднее стекло получите, только поменяв корпус целиком.",
                "Стекло сзади цельное, прочное и крепкое: родной оригинал сзади — только при замене корпуса целиком.",
                "Задняя панель — одно целое стекло, прочное и крепкое. Родное оригинальное заднее стекло даёт только полная замена корпуса.",
                "Цельное заднее стекло (прочное, крепкое). Чтобы получить родное оригинальное стекло сзади — меняют корпус целиком.",
            ]
        )
    return ""


'''

# Insert helpers after _iphone_generation function (before _needs_binding_choice)
if "_empty_frame_glass_or_chassis_note" not in src:
    anchor = "def _needs_binding_choice(part: str, model: str) -> bool:"
    if anchor not in src:
        print("FAIL: binding anchor missing", file=sys.stderr)
        sys.exit(1)
    src = src.replace(anchor, HELPER + anchor, 1)

# Patch empty_frame condition block
old_empty = '''        if part == "empty_frame":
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
            return text'''

new_empty = '''        if part == "empty_frame":
            empty_bits = random.choice(
                [
                    "Пустой корпус без шлейфов: ровный, не гнутый, линзы камер родные.",
                    "Это пустой корпус — без шлейфов. Рамка ровная, не гнутая; линзы камер родные.",
                    "Пустой (без шлейфов). Корпус ровный, без изгиба; линзы камер — родные заводские.",
                    "Пустой корпус без шлейфов. Геометрия ровная, не гнутый; линзы камер оригинальные.",
                ]
            )
            text = f"{empty_bits} {text}"
            glass_note = _empty_frame_glass_or_chassis_note(state.get("model") or "")
            if glass_note:
                text = f"{text} {glass_note}"
            if state.get("sim_type") in ("sim", "esim"):
                text = f"{text} {_sim_block(state['sim_type'])}"
            return text'''

if old_empty not in src:
    print("FAIL: empty condition block missing", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_empty, new_empty)

# Patch advantages to accept model and optionally append glass/chassis sense for 11-14
old_adv = '''def _advantages_paragraph(part: str = "") -> str:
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

new_adv = '''def _advantages_paragraph(part: str = "", model: str = "") -> str:
    # one or two advantage lines, unique mix
    pool = EMPTY_FRAME_ADVANTAGE_LINES if part == "empty_frame" else ADVANTAGE_LINES
    primary = random.choice(pool)
    if part == "empty_frame":
        bits = [primary]
        # install convenience is primary; model glass/chassis already in CONDITION —
        # reinforce glass strength once more for 11–14 (non 14/14 Plus) at low rate
        gen = _iphone_generation(model)
        if (
            gen is not None
            and 11 <= gen <= 14
            and not _is_iphone_14_plain(model)
            and random.random() < 0.45
        ):
            bits.append(
                random.choice(
                    [
                        "Заднее стекло цельное — прочное и крепкое решение.",
                        "Цельная задняя панель: прочнее типичных отдельных «стёкол».",
                    ]
                )
            )
        elif random.random() < 0.25:
            bits.append(random.choice(ADVANTAGE_LINES))
        return " ".join(bits)
    if random.random() < 0.35:
        extra = random.choice([a for a in pool if a != primary])
        return f"{primary} {extra}"
    return primary'''

if old_adv not in src:
    print("FAIL: advantages fn missing", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_adv, new_adv)

src = src.replace(
    "(advantages_text or _advantages_paragraph(part)).strip(),",
    "(advantages_text or _advantages_paragraph(part, model)).strip(),",
)

# Facts for LLM
old_facts = '''    if part == "empty_frame":
        lines.append(
            "комплектация: пустой корпус без шлейфов; ровный, не гнутый; линзы камер родные"
        )
        lines.append(
            "плюсы для ADVANTAGES: удобство установки — шлейфы встают как положено, "
            "в отличие от китайских аналогов"
        )'''

new_facts = '''    if part == "empty_frame":
        lines.append(
            "комплектация: пустой корпус без шлейфов; ровный, не гнутый; линзы камер родные"
        )
        lines.append(
            "плюсы для ADVANTAGES: удобство установки — шлейфы встают как положено, "
            "в отличие от китайских аналогов"
        )
        if _is_iphone_14_plain(model):
            lines.append(
                "модель 14 / 14 Plus: корпус = средняя часть (рама / шасси); "
                "задняя крышка меняется отдельно — не пиши про цельное заднее стекло"
            )
        else:
            gen = _iphone_generation(model)
            if gen is not None and 11 <= gen <= 14:
                lines.append(
                    "модели 11–14 (кроме 14/14 Plus): заднее стекло одно целое, "
                    "прочное и крепкое; родное оригинальное заднее стекло — только "
                    "при замене корпуса целиком — отрази это в CONDITION"
                )'''

if old_facts not in src:
    print("FAIL: facts block missing", file=sys.stderr)
    sys.exit(1)
src = src.replace(old_facts, new_facts)

# LLM system prompt nudge
old_llm = (
    "Для empty_frame в CONDITION обязательно отрази: пустой без шлейфов; ровный / не гнутый; "
    "линзы камер родные; плюс выбранный класс состояния.\n"
)
new_llm = (
    "Для empty_frame в CONDITION обязательно отрази: пустой без шлейфов; ровный / не гнутый; "
    "линзы камер родные; плюс выбранный класс состояния. "
    "Если в фактах указано про цельное заднее стекло (11–14, не 14/14 Plus) — добавь: "
    "стекло одно целое, прочное и крепкое; родное оригинальное заднее стекло только при замене корпуса целиком. "
    "Если факт про 14/14 Plus — пиши, что это средняя часть (рама / шасси), задняя крышка отдельно; "
    "не обещай цельное заднее стекло.\n"
)
if old_llm not in src:
    # may already have shorter version from earlier patch
    marker = "Для empty_frame в CONDITION обязательно отрази:"
    if marker not in src:
        print("WARN: llm empty_frame marker missing, appending near Не выдумывай")
        src = src.replace(
            "Не выдумывай цены и циклы. Без адреса/Ефимова.",
            new_llm + "Не выдумывай цены и циклы. Без адреса/Ефимова.",
        )
    else:
        # replace from marker through newline before Не выдумывай if present in that paragraph
        import re
        src2, n = re.subn(
            r"Для empty_frame в CONDITION обязательно отрази:[^\n]*\n",
            new_llm,
            src,
            count=1,
        )
        if n != 1:
            print("FAIL: could not replace llm empty_frame line", file=sys.stderr)
            sys.exit(1)
        src = src2
else:
    src = src.replace(old_llm, new_llm)

if src == orig:
    print("FAIL: no changes", file=sys.stderr)
    sys.exit(1)

path.write_text(src, encoding="utf-8")
print(f"OK +{len(src)-len(orig)} chars")
