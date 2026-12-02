#!/usr/bin/env python3
"""Bypass 8s webhook cooldown for short yes/no/color replies after bot asks."""
from pathlib import Path

wh = Path("/root/avito-bot/app/api/webhook.py")
t = wh.read_text(encoding="utf-8")

old = '''def _cooldown_bypass(content: str) -> bool:
    """Не терять вопросы про цену/стекло/повреждения из-за 8с cooldown."""
    t = (content or "").lower()
    if not t or len(t) < 3:
        return False
    if "?" in t or "？" in t:
        return True
    return bool(
        re.search(
            r"сколько|стоимост|стоит|цена|прайс|сумм|"
            r"стекл|переклей|трещин|разбит|"
            r"экран|дисплей|корпус",
            t,
        )
    )
'''

new = '''def _cooldown_bypass(content: str) -> bool:
    """Не терять вопросы и короткие «да/ага» из-за 8с cooldown.

    Иначе после «Правильно ли я понял, корпус…?» клиент отвечает «ага»
    в первые секунды — webhook дропает сообщение, бот молчит, в БД пусто.
    """
    t = (content or "").lower().strip()
    if not t:
        return False
    if "?" in t or "？" in t:
        return True
    # Короткие ответы на уточнения (да / ага / цвет / нет)
    if re.match(
        r"^(?:да+|нет|неа|не|ага|угу|конечно|верно|правильно|именно|"
        r"ок|окей|хорошо|давайте|куплю|беру|"
        r"не\\s+важно|без\\s+разницы|любой|"
        r"красн\\w*|чёрн\\w*|черн\\w*|бел\\w*|син\\w*|зелён\\w*|зелен\\w*|"
        r"золот\\w*|розов\\w*|серебр\\w*|титан\\w*|серый|графит|midnight|"
        r"оригинал|корпус|модул|акб|аккумулятор|камер|плата|swap|свап|рабоч)"
        r"(?:[\\s,]+\\w+){0,8}[.!]?$",
        t,
        re.I,
    ):
        return True
    if len(t) < 3:
        return False
    return bool(
        re.search(
            r"сколько|стоимост|стоит|цена|прайс|сумм|"
            r"стекл|переклей|трещин|разбит|"
            r"экран|дисплей|корпус",
            t,
        )
    )
'''

if "короткие «да/ага»" in t or "короткие ответы на уточнения" in t:
    print("SKIP already")
else:
    if old not in t:
        raise SystemExit("cooldown_bypass block not found")
    t = t.replace(old, new, 1)
    wh.write_text(t, encoding="utf-8")
    print("OK cooldown bypass short confirms")

print("DONE")
