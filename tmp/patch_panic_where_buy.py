#!/usr/bin/env python3
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")
DEC = Path("/root/avito-bot/app/services/panic_decoder.py")

faq = FAQ.read_text(encoding="utf-8")

old_re = '''_PANIC_PRICE_FOLLOWUP_RE = re.compile(
    r"сколько\\s+стоит|поч[её]м|цена|стоимост|есть\\s+в\\s+наличи|"
    r"ссылк|скинь\\s+лот|покаж\\w*\\s+(?:лот|объявлен|вариант)|"
    r"найд[её]тся|есть\\s+шлейф|есть\\s+акб|есть\\s+детал|"
    r"можно\\s+купить|где\\s+взять|подбер\\w*|"
    r"что\\s+менять|какой\\s+шлейф|каким\\s+шлейф|на\\s+каком\\s+шлейф|"
    r"где\\s+(?:стоит\\s+)?барометр|барометр\\s+(?:это|где|на)|"
    r"а\\s+шлейф|подскаж\\w*|что\\s+покупать|что\\s+ставить",
    re.IGNORECASE,
)
'''

new_re = '''_PANIC_PRICE_FOLLOWUP_RE = re.compile(
    r"сколько\\s+стоит|поч[её]м|цена|стоимост|есть\\s+в\\s+наличи|"
    r"ссылк|скинь\\s+лот|покаж\\w*\\s+(?:лот|объявлен|вариант)|"
    r"найд[её]тся|есть\\s+шлейф|есть\\s+акб|есть\\s+детал|"
    r"можно\\s+купить|купить|заказать|оформить|"
    r"где\\s+(?:у\\s+вас\\s+)?(?:его|её|их|эту|это|такой|такую|такое|деталь)?\\s*"
    r"(?:взять|купить|найти|взял|возьму)|"
    r"где\\s+взять|а\\s+где|у\\s+вас\\s+есть|"
    r"подбер\\w*|"
    r"что\\s+менять|какой\\s+шлейф|каким\\s+шлейф|на\\s+каком\\s+шлейф|"
    r"где\\s+(?:стоит\\s+)?барометр|барометр\\s+(?:это|где|на)|"
    r"а\\s+шлейф|подскаж\\w*|что\\s+покупать|что\\s+ставить|"
    r"пришлите\\s+ссылк|дайте\\s+ссылк",
    re.IGNORECASE,
)
'''

if old_re not in faq:
    raise SystemExit("regex block missing")
faq = faq.replace(old_re, new_re, 1)

old_fn = '''def is_panic_catalog_followup_ask(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    # After diagnosis: price/availability → catalog dump, no DIY/service Q.
    if not _PANIC_PRICE_FOLLOWUP_RE.search(message or ""):
        return False
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        if is_panic_diagnosis_reply(m.get("content") or ""):
            return True
        break
    return False
'''

new_fn = '''def is_panic_catalog_followup_ask(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    # After diagnosis: price/availability / где купить → catalog dump.
    if not _PANIC_PRICE_FOLLOWUP_RE.search(message or ""):
        return False
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        if is_panic_diagnosis_reply(m.get("content") or ""):
            return True
    return False


def extract_recent_panic_diagnosis(
    history: Optional[List[Dict[str, Any]]] = None,
) -> str:
    """Last bot message with panic diagnosis (skip «читаю скрин» stubs)."""
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        t = m.get("content") or ""
        if is_panic_diagnosis_reply(t):
            return t
    return ""
'''

if old_fn not in faq:
    raise SystemExit("followup fn missing")
faq = faq.replace(old_fn, new_fn, 1)

# diagnosis markers
if '"thermal / missing sensor"' not in faq.lower():
    faq = faq.replace(
        '''_PANIC_DIAGNOSIS_MARKERS = (
    "глянул по скрину",
    "глянул по логу",
    "расшифровка panic-лога",
    "расшифровка panic",
    "неисправная деталь",
    "smc panic → датчик",
    "missing sensor →",
)
''',
        '''_PANIC_DIAGNOSIS_MARKERS = (
    "глянул по скрину",
    "глянул по логу",
    "расшифровка panic-лога",
    "расшифровка panic",
    "неисправная деталь",
    "smc panic → датчик",
    "missing sensor →",
    "thermal / missing sensor",
    "скрин обрезан (нет panicstring)",
)
''',
        1,
    )

FAQ.write_text(faq, encoding="utf-8")
print("OK faq")

cs = CS.read_text(encoding="utf-8")

# import extract_recent
cs = cs.replace(
    "    is_panic_catalog_followup_ask,\n",
    "    is_panic_catalog_followup_ask,\n    extract_recent_panic_diagnosis,\n",
    1,
)

old_block = '''        if is_panic_catalog_followup_ask(current_message, history):
            _diag = ""
            for _m in reversed(history or []):
                if _m.get("role") == "assistant" and is_panic_diagnosis_reply(
                    _m.get("content") or ""
                ):
                    _diag = _m.get("content") or ""
                    break
            if _diag:
                _cat = await self.build_panic_catalog_appendix(
                    _diag, model_hint=current_message, force=True
                )
                if _cat:
                    return {"text": f"{greeting_prefix}{_cat}"}
                return {
                    "text": (
                        f"{greeting_prefix}По этой детали сейчас в каталоге "
                        "пусто — наличие уточню отдельно."
                    )
                }
'''

new_block = '''        if is_panic_catalog_followup_ask(current_message, history):
            _diag = extract_recent_panic_diagnosis(history)
            if _diag:
                from app.services.panic_decoder import extract_model_hint_from_text

                _diag_model, _diag_part = extract_panic_diagnosis_model_part(_diag)
                _hint = _diag_model or ""
                if not _hint:
                    for _m in reversed(history or []):
                        if _m.get("role") != "user":
                            continue
                        _hint = extract_model_hint_from_text(_m.get("content") or "")
                        if _hint:
                            break
                _cat = await self.build_panic_catalog_appendix(
                    _diag, model_hint=_hint or "", force=True
                )
                if _cat:
                    intro = ""
                    if _diag_part and re.search(
                        r"барометр|компас|prs", _diag_part, re.I
                    ):
                        from app.services.faq_rules import (
                            model_has_separate_barometer,
                        )

                        if model_has_separate_barometer(_hint or _diag_model or ""):
                            intro = (
                                "На этой модели барометр — отдельный модуль.\\n\\n"
                            )
                        else:
                            intro = (
                                "Барометр на этой модели на нижнем шлейфе.\\n\\n"
                            )
                    return {"text": f"{greeting_prefix}{intro}{_cat}"}
                return {
                    "text": (
                        f"{greeting_prefix}По этой детали сейчас в каталоге "
                        "пусто — наличие уточню отдельно."
                    )
                }
'''

if old_block not in cs:
    raise SystemExit("cs block missing")
cs = cs.replace(old_block, new_block, 1)
CS.write_text(cs, encoding="utf-8")
print("OK conversation_service")

# Hint after diagnosis when catalog deferred
dec = DEC.read_text(encoding="utf-8")
needle = '''        if "барометр" in low:
            if family in ("16", "16_pro", "17_pro", "17_air"):
                steps = (
                    "На 16+ барометр — отдельный модуль давления (не на нижнем шлейфе). "
                    "Если напишете «что менять» — подскажу и скину ссылку из каталога."
                )
            else:
                steps = (
                    "В логе — барометр (на этих моделях он на нижнем шлейфе). "
                    "Если напишете «что менять» — подскажу и скину ссылку."
                )
'''

if needle in dec:
    dec = dec.replace(
        "Если напишете «что менять» — подскажу и скину ссылку из каталога.",
        "Напишите «где взять» или «сколько стоит» — пришлю ссылки из каталога.",
        2,
    )
    dec = dec.replace(
        "Если напишете «что менять» — подскажу и скину ссылку.",
        "Напишите «где взять» или «сколько стоит» — пришлю ссылки из каталога.",
        1,
    )

# text sensor hit steps
dec = dec.replace(
    "Просто «нижний шлейф наугад» при mic2/Prs/TG — ошибка.",
    "Просто «нижний шлейф наугад» при mic2/Prs/TG — ошибка. "
    "Напишите «где взять» — скину ссылки из каталога.",
    1,
)

# format_diagnosis precise appendix
old_fmt = '''        lines.append(
            "\\n⚠️ Вердикт по коду из лога для указанной модели. "
            "Если замена указанной детали не снимет панику — смотреть "
            "коннектор/плату (часто после залития)."
        )
'''
new_fmt = '''        lines.append(
            "\\n💬 Напишите «где взять» или «сколько стоит» — пришлю ссылки на деталь в каталоге."
        )
        lines.append(
            "\\n⚠️ Вердикт по коду из лога для указанной модели. "
            "Если замена указанной детали не снимет панику — смотреть "
            "коннектор/плату (часто после залития)."
        )
'''
if old_fmt in dec:
    dec = dec.replace(old_fmt, new_fmt, 1)

DEC.write_text(dec, encoding="utf-8")
print("OK panic_decoder")

import py_compile
py_compile.compile(str(FAQ), doraise=True)
py_compile.compile(str(CS), doraise=True)
py_compile.compile(str(DEC), doraise=True)
print("DONE")