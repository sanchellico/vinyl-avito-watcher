#!/usr/bin/env python3
"""Update empty_frame templates: mid-chassis for 14/14+/15+/16+; Camera Control note for 16–17."""
from pathlib import Path
import sys

path = Path("/root/avito-bot/app/services/ad_description_service.py")
src = path.read_text(encoding="utf-8")
orig = src

OLD_HELPERS = '''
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

NEW_HELPERS = '''
def _is_iphone_14_plain(model: str) -> bool:
    """iPhone 14 / 14 Plus only (not Pro / Pro Max) — back cover is separate."""
    m = (model or "").lower().replace("iphone", "").strip()
    tokens = m.split()
    if not tokens or tokens[0] != "14":
        return False
    rest = tokens[1:]
    if not rest:
        return True
    if rest == ["plus"]:
        return True
    return False


def _is_empty_frame_mid_only(model: str) -> bool:
    """Empty housing = middle frame / рама only (no back cover, no camera lenses).

    Applies to: iPhone 14, 14 Plus, and entire 15 / 16 / 17 lines.
    Not for 11–13 or 14 Pro / 14 Pro Max (those still ship with rear glass / lenses).
    """
    if _is_iphone_14_plain(model):
        return True
    gen = _iphone_generation(model)
    return gen is not None and gen >= 15


def _empty_frame_glass_note(model: str) -> str:
    """One-piece rear glass note for 11–14 Pro/Max style housings."""
    if _is_empty_frame_mid_only(model):
        return ""
    gen = _iphone_generation(model)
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


def _empty_frame_camera_control_note(model: str) -> str:
    """Camera Control button is absent on empty mid-frames for 16 / 17 lines."""
    gen = _iphone_generation(model)
    if gen not in (16, 17):
        return ""
    return random.choice(
        [
            "Обратите внимание: кнопка Camera Control отсутствует.",
            "Важно: кнопки Camera Control на этой раме нет.",
            "Обратите внимание — Camera Control на корпусе отсутствует.",
        ]
    )


def _empty_frame_glass_or_chassis_note(model: str) -> str:
    """Backward-compatible alias used by older call sites."""
    return _empty_frame_glass_note(model)
'''

if OLD_HELPERS not in src:
    print("FAIL: old helpers block not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(OLD_HELPERS, NEW_HELPERS)

OLD_COND = '''        if part == "empty_frame":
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

NEW_COND = '''        if part == "empty_frame":
            model = state.get("model") or ""
            if _is_empty_frame_mid_only(model):
                empty_bits = random.choice(
                    [
                        "Средняя часть корпуса — только рама, без шлейфов и без задней крышки. Ровная, не гнутая.",
                        "Это средняя часть (рама / шасси): без шлейфов, без задней крышки. Геометрия ровная, не гнутая.",
                        "Пустая рама — средняя часть корпуса без шлейфов и без задней крышки, ровная, не гнутая.",
                        "Только средняя часть корпуса (рама), без шлейфов и без задней крышки. Ровная, без изгиба.",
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
                )
            text = f"{empty_bits} {text}"
            glass_note = _empty_frame_glass_note(model)
            if glass_note:
                text = f"{text} {glass_note}"
            cc_note = _empty_frame_camera_control_note(model)
            if cc_note:
                text = f"{text} {cc_note}"
            if state.get("sim_type") in ("sim", "esim"):
                text = f"{text} {_sim_block(state['sim_type'])}"
            return text'''

if OLD_COND not in src:
    print("FAIL: empty_frame condition block not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(OLD_COND, NEW_COND)

OLD_FACTS = '''    if part == "empty_frame":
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

NEW_FACTS = '''    if part == "empty_frame":
        lines.append(
            "плюсы для ADVANTAGES: удобство установки — шлейфы встают как положено, "
            "в отличие от китайских аналогов"
        )
        if _is_empty_frame_mid_only(model):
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
    print("FAIL: facts block not found", file=sys.stderr)
    sys.exit(1)
src = src.replace(OLD_FACTS, NEW_FACTS)

# LLM system prompt — replace empty_frame guidance paragraph if present
OLD_LLM = (
    "Для empty_frame в CONDITION обязательно отрази: пустой без шлейфов; ровный / не гнутый; "
    "линзы камер родные; плюс выбранный класс состояния. "
    "Если в фактах указано про цельное заднее стекло (11–14, не 14/14 Plus) — добавь: "
    "стекло одно целое, прочное и крепкое; родное оригинальное заднее стекло только при замене корпуса целиком. "
    "Если факт про 14/14 Plus — пиши, что это средняя часть (рама / шасси), задняя крышка отдельно; "
    "не обещай цельное заднее стекло.\n"
)
NEW_LLM = (
    "Для empty_frame в CONDITION соблюдай факты строго: "
    "если средняя часть/рама — пиши только раму без шлейфов и без задней крышки, "
    "НЕ пиши про линзы камер; если полный пустой корпус со стеклом — без шлейфов, ровный, "
    "линзы родные + цельное заднее стекло (когда указано в фактах). "
    "Для 16/17 линейки обязательно: «обратите внимание — кнопка Camera Control отсутствует». "
    "Плюс выбранный класс состояния.\n"
)
if OLD_LLM in src:
    src = src.replace(OLD_LLM, NEW_LLM)
elif "Для empty_frame в CONDITION" in src:
    import re
    src, n = re.subn(
        r"Для empty_frame в CONDITION[^\n]*\n",
        NEW_LLM,
        src,
        count=1,
    )
    if n != 1:
        print("WARN: could not surgically replace empty_frame LLM line", file=sys.stderr)
else:
    src = src.replace(
        "Не выдумывай цены и циклы. Без адреса/Ефимова.",
        NEW_LLM + "Не выдумывай цены и циклы. Без адреса/Ефимова.",
    )

if src == orig:
    print("FAIL: no changes", file=sys.stderr)
    sys.exit(1)

path.write_text(src, encoding="utf-8")
print(f"OK +{len(src) - len(orig)} chars")
