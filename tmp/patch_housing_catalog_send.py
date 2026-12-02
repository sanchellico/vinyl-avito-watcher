#!/usr/bin/env python3
"""Fix housing catalog: Avito 1000-char limit + color re-ask + cooldown."""
from pathlib import Path

ROOT = Path("/root/avito-bot")

# --- faq: shorter catalog block, max items ---
faq = ROOT / "app/services/faq_rules.py"
ft = faq.read_text(encoding="utf-8")

old_intro = '''HOUSING_CATALOG_INTRO = (
    "Вот такие должны быть — именно тот, что в объявлении, гляну, "
    "если остановите выбор на нём:"
)
'''
new_intro = '''HOUSING_CATALOG_INTRO = "Вот варианты по корпусу:"
'''
if "Вот варианты по корпусу:" not in ft:
    if old_intro not in ft:
        raise SystemExit("intro not found")
    ft = ft.replace(old_intro, new_intro, 1)
    print("OK shorter intro")
else:
    print("SKIP intro")

old_fmt = '''def format_housing_catalog_block(
    results: List[Dict[str, Any]],
    *,
    color: Optional[str] = None,
) -> str:
    ranked = rank_housing_results_by_color(results, color)
    lines = [HOUSING_CATALOG_INTRO]
    any_match = False
    for sr in ranked:
        bind_info = ""
        if sr.get("bind_status"):
            bind_info = f" ({sr['bind_status']})"
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        accent = ""
        if sr.get("color_match"):
            any_match = True
            accent = f" {HOUSING_COLOR_MATCH_NOTE}"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}{bind_info}{accent}\\n"
            f"{sr.get('url') or ''}"
        )
    if color and not any_match:
        lines.insert(1, HOUSING_COLOR_NONE_NOTE)
    elif color and any_match:
        lines.insert(1, f"Сначала варианты, где в описании/названии есть «{color}»:")
    return "\\n".join(lines).strip()
'''
# Use actual newlines in file - read exact from disk via marker
if "max_items" not in ft.split("def format_housing_catalog_block")[1][:400]:
    old_fmt_real = '''def format_housing_catalog_block(
    results: List[Dict[str, Any]],
    *,
    color: Optional[str] = None,
) -> str:
    ranked = rank_housing_results_by_color(results, color)
    lines = [HOUSING_CATALOG_INTRO]
    any_match = False
    for sr in ranked:
'''
    new_fmt_real = '''def format_housing_catalog_block(
    results: List[Dict[str, Any]],
    *,
    color: Optional[str] = None,
    max_items: int = 4,
) -> str:
    """Keep under Avito messenger ~1000 char limit (400 if longer)."""
    ranked = rank_housing_results_by_color(results, color)
    lines = [HOUSING_CATALOG_INTRO]
    any_match = False
    for sr in ranked[: max(1, int(max_items or 4))]:
'''
    if old_fmt_real not in ft:
        raise SystemExit("format_housing head not found")
    ft = ft.replace(old_fmt_real, new_fmt_real, 1)
    # Also shorten the color header line
    ft = ft.replace(
        'lines.insert(1, f"Сначала варианты, где в описании/названии есть «{color}»:")',
        'lines.insert(1, f"С цветом «{color}» сначала:")',
        1,
    )
    print("OK format max_items")
else:
    print("SKIP format")

# Soften HOUSING_COLOR_NONE_NOTE if long
ft = ft.replace(
    '''HOUSING_COLOR_NONE_NOTE = (
    "По описаниям точный цвет в лотах не везде указан — "
    "ниже все варианты, подходящие по модели."
)
''',
    '''HOUSING_COLOR_NONE_NOTE = (
    "Точный цвет в карточках указан не везде — ниже варианты по модели:"
)
''',
    1,
)

# Color followup: also allow longer phrases; raise 220 limit a bit
old_cf = '''    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _HOUSING_COLOR_ANSWER_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if _HOUSING_COLOR_REPLY_RE.search(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|\\bнет\\b|цвет|важн|разниц|любой|приоритет", t):
        return "__SEARCH__"
    return None
'''
new_cf = '''    t = _t(message).strip()
    if not t or len(t) > 320:
        return None
    if _HOUSING_COLOR_ANSWER_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if _HOUSING_COLOR_REPLY_RE.search(t):
        return "__SEARCH__"
    if extract_requested_housing_color(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|\\bнет\\b|цвет|важн|разниц|любой|приоритет|ищу", t):
        return "__SEARCH__"
    return None
'''
# answer_housing_color_followup block - extract_requested is defined above this function, OK
if "extract_requested_housing_color(t)" not in ft.split("def answer_housing_color_followup")[1][:600]:
    # find exact in file
    start = ft.find("def answer_housing_color_followup(")
    chunk = ft[start:start+700]
    if "len(t) > 220" in chunk:
        ft = ft.replace(
            '''def answer_housing_color_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После «Имеет ли значение цвет?» → «__SEARCH__» в каталог."""
    if not _last_bot_asked_housing_color(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _HOUSING_COLOR_ANSWER_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if _HOUSING_COLOR_REPLY_RE.search(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|\\bнет\\b|цвет|важн|разниц|любой|приоритет", t):
        return "__SEARCH__"
    return None
''',
            '''def answer_housing_color_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """После «Имеет ли значение цвет?» → «__SEARCH__» в каталог."""
    if not _last_bot_asked_housing_color(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 320:
        return None
    if _HOUSING_COLOR_ANSWER_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__SEARCH__"
    if _HOUSING_COLOR_REPLY_RE.search(t):
        return "__SEARCH__"
    if extract_requested_housing_color(t):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|\\bнет\\b|цвет|важн|разниц|любой|приоритет|ищу", t):
        return "__SEARCH__"
    return None
''',
            1,
        )
        print("OK color followup")
    else:
        print("WARN color followup shape changed")
else:
    print("SKIP color followup")

# Helper: recent housing catalog / color variant ask
helper = '''
def _recent_housing_catalog_or_color(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        if HOUSING_COLOR_ASK_MARKER in c:
            return True
        if HOUSING_CONFIRM_MARKER in c:
            return True
        if "варианты по корпусу" in c or "вот такие должны быть" in c:
            return True
        if "avito.ru" in c and "корпус" in c:
            return True
        break
    return False


def is_housing_color_variant_ask(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> bool:
    """«А красный есть?» / «Или синий» после диалога про корпус."""
    color = extract_requested_housing_color(message or "")
    if not color:
        return False
    t = _t(message)
    if not (
        re.search(r"есть|найд|ищу|хотел|можно|нужн|а\\s+|или\\s+|ещё|еще", t)
        or len(t) <= 40
    ):
        return False
    if is_housing_listing(title, description):
        return True
    return _recent_housing_catalog_or_color(history)

'''

if "def is_housing_color_variant_ask(" not in ft:
    anchor = "def answer_housing_color_followup("
    if anchor not in ft:
        raise SystemExit("color followup for helper insert not found")
    ft = ft.replace(anchor, helper + anchor, 1)
    print("OK variant ask helper")
else:
    print("SKIP variant ask")

faq.write_text(ft, encoding="utf-8")

# --- conversation_service: use variant ask + limit search + truncate send ---
cs = ROOT / "app/services/conversation_service.py"
ct = cs.read_text(encoding="utf-8")

if "is_housing_color_variant_ask" not in ct:
    ct = ct.replace(
        "    answer_housing_color_followup,\n",
        "    answer_housing_color_followup,\n"
        "    is_housing_color_variant_ask,\n",
        1,
    )
    print("OK import variant")
else:
    print("SKIP import variant")

# In housing flow, before color_follow / after display guard — handle variant ask as search
old_color = '''        color_follow = answer_housing_color_followup(current_message, history)
        if color_follow == "__SEARCH__":
'''
new_color = '''        color_follow = answer_housing_color_followup(current_message, history)
        if color_follow != "__SEARCH__" and is_housing_color_variant_ask(
            current_message, history, title=title, description=description
        ):
            color_follow = "__SEARCH__"
        if color_follow == "__SEARCH__":
'''
if "is_housing_color_variant_ask(" in ct.split("color_follow = answer_housing_color_followup")[1][:400]:
    print("SKIP housing variant wire")
else:
    if old_color not in ct:
        raise SystemExit("color_follow block not found")
    ct = ct.replace(old_color, new_color, 1)
    print("OK housing variant wire")

# Cap housing search results and truncate text before return
# After format_housing_catalog_block — ensure max_items and hard cap
old_block = '''                block = format_housing_catalog_block(
                    search_results, color=color
                )
                text = f"{greeting_prefix}{block}"
'''
new_block = '''                block = format_housing_catalog_block(
                    search_results, color=color, max_items=4
                )
                text = f"{greeting_prefix}{block}"
                if len(text) > 980:
                    text = text[:960].rsplit("\\n", 1)[0] + "\\n…"
'''
# careful with escape - in source file it's real \n in string for rsplit
new_block = '''                block = format_housing_catalog_block(
                    search_results, color=color, max_items=4
                )
                text = f"{greeting_prefix}{block}"
                if len(text) > 980:
                    text = text[:960].rsplit("\n", 1)[0] + "\n…"
'''
if "max_items=4" not in ct:
    if old_block not in ct:
        raise SystemExit("format block call not found")
    ct = ct.replace(old_block, new_block, 1)
    print("OK max_items call")
else:
    print("SKIP max_items call")

# Also reduce CATALOG for housing only - already max_items=4 on format

cs.write_text(ct, encoding="utf-8")

# --- cooldown: color words in free text ---
wh = ROOT / "app/api/webhook.py"
wt = wh.read_text(encoding="utf-8")
old_cd = '''    return bool(
        re.search(
            r"сколько|стоимост|стоит|цена|прайс|сумм|"
            r"стекл|переклей|трещин|разбит|"
            r"экран|дисплей|корпус",
            t,
        )
    )
'''
new_cd = '''    return bool(
        re.search(
            r"сколько|стоимост|стоит|цена|прайс|сумм|"
            r"стекл|переклей|трещин|разбит|"
            r"экран|дисплей|корпус|"
            r"красн|чёрн|черн|бел|син(?:ий|его)|зелён|зелен|"
            r"золот|розов|фиолет|титан|серый|графит|цвет",
            t,
        )
    )
'''
if "красн|чёрн|черн" not in wt:
    if old_cd not in wt:
        raise SystemExit("cooldown search not found")
    wt = wt.replace(old_cd, new_cd, 1)
    wh.write_text(wt, encoding="utf-8")
    print("OK cooldown colors")
else:
    print("SKIP cooldown colors")

print("DONE")
