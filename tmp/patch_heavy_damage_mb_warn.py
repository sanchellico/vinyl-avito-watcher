#!/usr/bin/env python3
"""Warn: check motherboard before buying expensive housing+display after heavy damage."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")

faq = FAQ.read_text(encoding="utf-8")
prompt = PROMPT.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}")
    return text.replace(old, new, 1)


INSERT = r'''
# --- Сильно разбит: сначала плата, потом дорогие корпус/экран ---
HEAVY_DAMAGE_MB_WARN = (
    "Важный момент до закупки дорогих запчастей (корпус, дисплей и т.п.): "
    "сначала убедитесь, что материнская плата жива и все её функции работают "
    "(включается, зарядка, сеть, Wi‑Fi, Face ID, камеры, звук — что можно проверить). "
    "Если окажется, что плата тоже вышла из строя и придётся вкладываться ещё и в её "
    "восстановление поверх корпуса и экрана — ремонт часто выходит нерентабельным. "
    "Тогда разумнее подумать о покупке другого телефона — если только на этом аппарате "
    "нет архиважных данных, ради которых все эти манипуляции оправданы."
)

_HEAVY_DAMAGE_RE = re.compile(
    r"сильн\w*\s+разбит|очень\s+сильн\w*\s+разбит|разбит\w*\s+в\s+хлам|"
    r"весь\s+(?:в\s+)?хлам|всмятку|в\s+кашу|разбит\w*\s+вщент|"
    r"телефон\w*\s+убит|аппарат\w*\s+убит|разнес\w*\s+(?:телефон|айфон)|"
    r"не\s+на\s+что\s+смотреть|в\s+дребезги|краш\w*\s+(?:телефон|айфон)|"
    r"тотал\w*|под\s+замену\s+вс[её]|вс[её]\s+разбит",
    re.IGNORECASE,
)

_PARTS_ADVICE_RE = re.compile(
    r"что\s+(?:лучше\s+)?(?:брать|взять|купить|заказать)|"
    r"какие\s+запчаст|какую\s+запчаст|"
    r"корпус\s+и\s+(?:экран|дисплей)|(?:экран|дисплей)\s+и\s+корпус|"
    r"нуж\w*\s+(?:корпус|дисплей|экран).{0,30}(?:корпус|дисплей|экран)|"
    r"закупат|закупк|что\s+менять|что\s+ставить|"
    r"подскаж\w*.{0,40}(?:корпус|дисплей|экран|запчаст)|"
    r"советуете\s+(?:брать|взять|купить)",
    re.IGNORECASE,
)


def is_heavy_device_damage(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    blob = _t(message or "")
    if _HEAVY_DAMAGE_RE.search(blob):
        return True
    for m in reversed(history or []):
        if m.get("role") != "user":
            continue
        if _HEAVY_DAMAGE_RE.search(_t(m.get("content") or "")):
            return True
    return False


def answer_heavy_damage_board_warning(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Сильно разбит + какие запчасти/корпус+экран → предупредить про плату."""
    msg = message or ""
    t = _t(msg)
    if not t:
        return None
    heavy = is_heavy_device_damage(msg, history)
    if not heavy:
        return None
    parts_ask = bool(_PARTS_ADVICE_RE.search(t))
    combo = wants_housing_and_display_install(msg, title, history)
    # «сильно разбит» само по себе + вопрос про ремонт/запчасти/наличие корпуса/экрана
    soft_parts = bool(
        re.search(
            r"запчаст|корпус|дисплей|экран|ремонт|что\s+делать|стоит\s+ли|"
            r"рентабель|имеет\s+ли\s+смысл|восстанов",
            t,
        )
    )
    if not (parts_ask or combo or soft_parts):
        return None
    # не дублировать, если бот уже предупреждал
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        if "материнская плата жива" in _t(m.get("content") or ""):
            return None
        break
    return HEAVY_DAMAGE_MB_WARN


'''

if "HEAVY_DAMAGE_MB_WARN" not in faq:
    # insert before Wi-Fi triage or before answer_glass_damage
    anchor = "# --- Wi‑Fi triage:"
    if anchor not in faq:
        anchor = "def answer_glass_damage_dialog("
        faq = must(
            faq,
            anchor,
            INSERT + "def answer_glass_damage_dialog(",
            "insert before glass",
        )
    else:
        faq = must(faq, anchor, INSERT + anchor, "insert before wifi")
else:
    print("faq already has HEAVY_DAMAGE")

# Append warn to housing+display combo when heavy damage in dialog
if "HEAVY_DAMAGE_MB_WARN" in faq and "is_heavy_device_damage(message, history)" not in faq:
    # find end of answer_housing_display_combo_install return
    old_combo = None
    # softer: wrap via conversation or patch combo function return
    pass

# Patch answer_housing_display_combo_install to append warning
marker = "def answer_housing_display_combo_install("
idx = faq.find(marker)
if idx < 0:
    raise SystemExit("FAIL: combo fn")
# find a unique return near the end of that function - look for labor line pattern
snippet = faq[idx : idx + 2500]
if "HEAVY_DAMAGE_MB_WARN" not in snippet and "is_heavy_device_damage" not in snippet:
    # append before final return of text - search typical ending
    old_end = '''    return (
        f"Корпус и дисплей за один визит: работа одна — {_format_rub(labor)} '''
    # try alternate patterns from live file
    import re as _re
    m = _re.search(
        r'(    return \(\n        f?"[^"]*Корпус и дисплей.*?\n    \)\n)',
        faq[idx : idx + 3500],
        _re.S,
    )
    # simpler approach: in conversation_service after combo answer prepend/append

FAQ.write_text(faq, encoding="utf-8")
print("OK faq base")

# Wire in conversation_service BEFORE glass_damage / near housing display combo
if "answer_heavy_damage_board_warning" not in cs:
    cs = must(
        cs,
        "    answer_glass_damage_dialog,\n",
        "    answer_glass_damage_dialog,\n    answer_heavy_damage_board_warning,\n",
        "import heavy",
    )
    cs = must(
        cs,
        '''        # --- Wi‑Fi: слабый сигнал vs серый переключатель (плата) ---
        wifi_triage = answer_wifi_fault_triage(current_message, history=history)
''',
        '''        # --- Сильно разбит: не закупать корпус/экран до проверки платы ---
        heavy_mb = answer_heavy_damage_board_warning(
            current_message, title=title, history=history
        )
        if heavy_mb:
            return {"text": f"{greeting_prefix}{heavy_mb}"}

        # --- Wi‑Fi: слабый сигнал vs серый переключатель (плата) ---
        wifi_triage = answer_wifi_fault_triage(current_message, history=history)
''',
        "wire heavy before wifi",
    )
    CS.write_text(cs, encoding="utf-8")
    print("OK cs")
else:
    print("cs already wired")

# Also append to combo install answers when heavy — patch faq combo
faq = FAQ.read_text(encoding="utf-8")
if "is_heavy_device_damage(message, history)" not in faq.split("def answer_housing_display_combo_install")[1][:4000]:
    # Find return in combo that mentions «за один визит»
    old = None
    for cand in [
        '''        f"как за установку пустого корпуса — одной суммой за визит, "
''',
    ]:
        if cand in faq:
            old = cand
            break
    if old:
        faq = must(
            faq,
            old,
            old
            + '''        )
        # placeholder
''',
            "noop try",
        )
        # that might break - revert approach

# cleaner: post-process in conversation when combo returns
# Read how combo is called
if "_heavy_mb_note" not in cs:
    # after housing display combo early returns, append warn
    for label, needle in [
        (
            "combo early",
            '''        cover_combo_early = answer_housing_rear_cover_combo_install(
''',
        ),
    ]:
        pass
    # Patch both places that return housing_display combo
    old_ret = '''            return {"text": f"{greeting_prefix}{hd_combo}"}
'''
    # might be multiple - use a helper inline
    if "answer_housing_display_combo_install" in cs and "HEAVY_DAMAGE" not in cs:
        # replace pattern after assigning combo text
        import re as _re

        def _append_combo(match):
            var = match.group(1)
            return (
                f"{match.group(0)}"
            )

        # Manual: find `hd_combo = answer_housing_display` blocks - too fragile
        # Instead enhance answer_housing_display_combo_install in faq directly
        pass

# Patch faq function body to append warning at end
faq = FAQ.read_text(encoding="utf-8")
start = faq.find("def answer_housing_display_combo_install(")
if start < 0:
    raise SystemExit("FAIL combo")
end = faq.find("\ndef ", start + 10)
block = faq[start:end]
if "is_heavy_device_damage" not in block:
    # Find last `return (` in block and inject before each return string join
    # Simpler: after computing final text variable
    if "return None" in block and "labor =" in block:
        # look for pattern ending with return ( ... )
        new_block = block
        # Append helper before every `return (` that isn't return None
        # Actually add at end of function before last return:

        # Find the main success return - usually the last return (
        last_return = block.rfind("    return (")
        if last_return < 0:
            last_return = block.rfind("    return f\"")
        if last_return < 0:
            print("WARN: no return to patch in combo")
        else:
            # wrap: change to assign text then maybe append
            # Insert before `return (` :
            insert_at = last_return
            prefix = block[:insert_at]
            suffix = block[insert_at:]
            # Convert `return ( ... )` to build text then append
            if suffix.startswith("    return ("):
                # find matching close - naive: first `\n    )\n` after
                close = suffix.find("\n    )\n")
                if close > 0:
                    inner = suffix[len("    return (") : close]
                    rest = suffix[close + len("\n    )\n") :]
                    rebuilt = (
                        prefix
                        + "    _combo_txt = ("
                        + inner
                        + "\n    )\n"
                        + "    if is_heavy_device_damage(message, history):\n"
                        + "        _combo_txt = f\"{_combo_txt} {HEAVY_DAMAGE_MB_WARN}\"\n"
                        + "    return _combo_txt\n"
                        + rest
                    )
                    faq = faq[:start] + rebuilt + faq[end:]
                    FAQ.write_text(faq, encoding="utf-8")
                    print("OK combo append")
                else:
                    print("WARN: close not found")
            else:
                print("WARN: unexpected return form")

# Prompt
if "СИЛЬНО РАЗБИТ" not in prompt:
    anchor = "--- РАЗБИТО / ТРЕЩИНА / СТЕКЛО ---"
    if anchor not in prompt:
        raise SystemExit("FAIL prompt anchor")
    section = (
        "--- СИЛЬНО РАЗБИТ / КОРПУС + ЭКРАН ---\n"
        "Если клиент говорит «очень сильно разбит», «в хлам», «всмятку» и спрашивает, "
        "какие запчасти брать / корпус и экран / что лучше взять:\n"
        "ОБЯЗАТЕЛЬНО предупреди: сначала убедиться, что материнская плата жива и все функции "
        "работают — и только потом закупать дорогие корпус/дисплей. Если плата тоже мертва и "
        "нужно ещё её восстановление, ремонт часто нерентабелен; разумнее новый телефон, "
        "если нет архиважных данных на этом аппарате.\n"
        "Не ограничивайся одной сметой корпус+экран без этого предупреждения.\n\n"
    )
    prompt = prompt.replace(anchor, section + anchor, 1)
    PROMPT.write_text(prompt, encoding="utf-8")
    print("OK prompt")
else:
    print("prompt ok")

# Re-read faq was written multiple times - ensure HEAVY constant exists
faq = FAQ.read_text(encoding="utf-8")
assert "HEAVY_DAMAGE_MB_WARN" in faq
assert "def answer_heavy_damage_board_warning" in faq
print("DONE")
