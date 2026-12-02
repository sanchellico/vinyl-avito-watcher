#!/usr/bin/env python3
"""Don't treat unknown SMC code as a confident part to replace."""
from pathlib import Path

p = Path("/root/avito-bot/app/services/panic_decoder.py")
t = p.read_text(encoding="utf-8")
old = '''        n_parts = len(seen_p)
        detail = f"SMC BSC, группа «{family}». " + " | ".join(lines) + "."
        if notes:
            detail += " " + " ".join(notes)
        steps = (
            "Менять указанные детали (и проверить коннекторы на плате). "
            "Просто отключить датчик нельзя — паника останется. "
            "Если новый исправный шлейф не помог — неисправен разъём/плата."
        )
        if n_parts == 1:
            steps = (
                "Менять именно эту деталь (и проверить её коннектор на плате). "
                "Просто отключить датчик нельзя — паника останется. "
                "Если новый исправный шлейф не помог — неисправен разъём/плата."
            )
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            steps,
        )
'''
new = '''        n_parts = len(seen_p)
        detail = f"SMC BSC, группа «{family}». " + " | ".join(lines) + "."
        if notes:
            detail += " " + " ".join(notes)
        if "неизвестный код" in parts_join.lower():
            return PanicHit(
                "SMC PANIC → код не в таблице",
                "код есть, деталь по таблице не сопоставлена",
                detail + " Пришлите product из лога или уточните модель (Pro/Max).",
                "средняя",
                "Сверьте модель. Если модель верная — смотреть коннекторы "
                "нижнего/фронт/wireless по осмотру, код пока без точного map.",
            )
        steps = (
            "Менять указанные детали (и проверить коннекторы на плате). "
            "Просто отключить датчик нельзя — паника останется. "
            "Если новый исправный шлейф не помог — неисправен разъём/плата."
        )
        if n_parts == 1:
            steps = (
                "Менять именно эту деталь (и проверить её коннектор на плате). "
                "Просто отключить датчик нельзя — паника останется. "
                "Если новый исправный шлейф не помог — неисправен разъём/плата."
            )
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            steps,
        )
'''
if old not in t:
    raise SystemExit("anchor missing")
p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
