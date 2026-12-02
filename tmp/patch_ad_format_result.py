#!/usr/bin/env python3
from pathlib import Path

PATH = Path("/root/avito-bot/app/services/ad_description_service.py")
src = PATH.read_text()

old = '''def format_result(title: str, description: str, samples_used: int = 0) -> str:
    if samples_used == 1:
        note = "\\n\\n<i>Структура ваших объявлений + каталог</i>"
    elif samples_used == 2:
        note = "\\n\\n<i>Состояние/плюсы дописал DeepSeek</i>"
    else:
        note = "\\n\\n<i>Структура шаблона</i>"
    return (
        "✅ <b>Готово — скопируйте в Avito</b>\\n\\n"
        f"<b>Заголовок:</b>\\n<code>{_escape(title)}</code>\\n\\n"
        f"<b>Описание:</b>\\n<code>{_escape(description)}</code>"
        f"{note}"
    )'''

# File has real newlines, not escaped — rebuild with actual newlines
old = """def format_result(title: str, description: str, samples_used: int = 0) -> str:
    if samples_used == 1:
        note = \"\\n\\n<i>Структура ваших объявлений + каталог</i>\"
    elif samples_used == 2:
        note = \"\\n\\n<i>Состояние/плюсы дописал DeepSeek</i>\"
    else:
        note = \"\\n\\n<i>Структура шаблона</i>\"
    return (
        \"✅ <b>Готово — скопируйте в Avito</b>\\n\\n\"
        f\"<b>Заголовок:</b>\\n<code>{_escape(title)}</code>\\n\\n\"
        f\"<b>Описание:</b>\\n<code>{_escape(description)}</code>\"
        f\"{note}\"
    )"""

new = """def format_result(title: str, description: str, samples_used: int = 0) -> str:
    return (
        f\"<b>Заголовок:</b>\\n<code>{_escape(title)}</code>\\n\\n\"
        f\"<b>Описание:</b>\\n<code>{_escape(description)}</code>\"
    )"""

if old not in src:
    # show nearby for debug
    idx = src.find("def format_result")
    print("NEAR:", repr(src[idx : idx + 450]))
    raise SystemExit("FAIL: format_result not found")

PATH.write_text(src.replace(old, new, 1))
print("OK")
