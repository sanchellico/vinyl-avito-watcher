#!/usr/bin/env python3
"""Fix black-cover dialog: don't search housings; don't take lcd labor as cover price."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")

faq = FAQ.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")


def must(text, old, new, label):
    if old not in text:
        raise SystemExit(f"FAIL: {label}")
    return text.replace(old, new, 1)


# --- 1) Cover/housing price extract: ignore service «ориентир около 5000» ---
faq = must(
    faq,
    '''    for kind, pat in (
        (
            "housing",
            r"(?:корпус\\w*[^\\n]{0,90}?(?:—|-|–|:)?\\s*(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)\\s*корпус)",
        ),
        (
            "display",
            r"(?:дисплей\\w*|экран\\w*)[^\\n]{0,90}?(?:—|-|–|:)?\\s*(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)\\s*(?:дисплей|экран)|"
            r"который\\s+за\\s+(\\d[\\d\\s]{2,6})",
        ),
        (
            "cover",
            r"(?:задн\\w*\\s+)?(?:крышк\\w*|панел\\w*)[^\\n]{0,90}?(?:—|-|–|:)?\\s*(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)\\s*(?:задн\\w*\\s+)?(?:крышк|панел)",
        ),
    ):
        m = re.search(pat, blob, re.IGNORECASE)
        if not m:
            continue
        raw = next((g for g in m.groups() if g), None)
        if not raw:
            continue
        val = int(re.sub(r"\\D", "", raw))
        if 500 <= val <= 500_000:
            out[kind] = val
    return out
''',
    '''    for kind, pats in (
        (
            "housing",
            (
                r"(?:•\\s*)?корпус\\w*[^\\n]{0,100}?(?:—|-|–)\\s*(\\d[\\d\\s]{2,6})\\s*₽",
                r"(\\d[\\d\\s]{2,6})\\s*₽\\s*корпус",
            ),
        ),
        (
            "display",
            (
                r"(?:дисплей\\w*|экран\\w*)[^\\n]{0,100}?(?:—|-|–)\\s*(\\d[\\d\\s]{2,6})\\s*₽",
                r"(\\d[\\d\\s]{2,6})\\s*₽\\s*(?:дисплей|экран)",
                r"который\\s+за\\s+(\\d[\\d\\s]{2,6})",
            ),
        ),
        (
            "cover",
            (
                # только каталожный вид «Крышка … — 7600₽», не «Замена крышки — ориентир около 5000»
                r"(?:•\\s*)?(?:задн\\w*\\s+)?крышк\\w*[^\\n]{0,100}?(?:—|-|–)\\s*(\\d[\\d\\s]{2,6})\\s*₽",
                r"(\\d[\\d\\s]{2,6})\\s*₽\\s*(?:задн\\w*\\s+)?крышк",
            ),
        ),
    ):
        for pat in pats:
            found = None
            for m in re.finditer(pat, blob, re.IGNORECASE):
                span_start = m.start()
                window = blob[max(0, span_start - 40) : m.end() + 20]
                if re.search(
                    r"ориентир|около\\s+\\d|замен\\w*\\s+(?:задн|крышк)|работа\\s+одна",
                    window,
                    re.I,
                ):
                    continue
                raw = next((g for g in m.groups() if g), None)
                if not raw:
                    continue
                val = int(re.sub(r"\\D", "", raw))
                if 500 <= val <= 500_000:
                    found = val
                    break
            if found is not None:
                out[kind] = found
                break
    return out
''',
    "price extract",
)

# --- 2) Housing color ask must not steal «крышка чёрная» ---
faq = must(
    faq,
    '''def is_housing_color_variant_ask(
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
''',
    '''def is_back_cover_stock_or_color_ask(message: str) -> bool:
    """«А крышка чёрная есть?» / «надо задняя крышка» — не корпус."""
    t = _t(message or "")
    if not t:
        return False
    if not re.search(r"крышк|задн\\w*\\s+панел", t):
        return False
    # явно про корпус/раму — не крышка
    if re.search(r"корпус|рамк|рам[ауеы]\\b|средн\\w*\\s+част", t) and not re.search(
        r"крышк|панел", t
    ):
        return False
    return bool(
        re.search(
            r"есть|найд|ищу|нужн|надо|хотел|можно|цвет|чёрн|черн|бел|зелён|зелен|"
            r"син|красн|титан|розов|золот|серый|наличи",
            t,
        )
        or len(t) <= 60
    )


def is_housing_color_variant_ask(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> bool:
    """«А красный есть?» / «Или синий» после диалога про корпус."""
    # «крышка чёрная» — отдельный поток задних крышек
    if is_back_cover_stock_or_color_ask(message) and not re.search(
        r"корпус|рамк|рам[ауеы]\\b", _t(message or "")
    ):
        return False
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
''',
    "housing color vs cover",
)

# --- 3) «Только стекло сзади» после комбо — не «см. выше» ---
# Add near answer_display_intact_aside
if "def answer_rear_glass_only_clarify" not in faq:
    anchor = "def answer_display_intact_aside("
    if anchor not in faq:
        raise SystemExit("FAIL: intact aside missing")
    # insert BEFORE answer_display_intact_aside
    fn = '''
def answer_rear_glass_only_clarify(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Клиент уточнил: только заднее стекло (не корпус+крышка комбо)."""
    t = _t(message or "")
    if not t:
        return None
    if not re.search(
        r"только\\s+(?:задн\\w*\\s+)?(?:стекл|крышк|панел)|"
        r"(?:стекл|крышк).{0,15}только|"
        r"только\\s+стекл\\w*\\s+сзади",
        t,
    ):
        return None
    if not wants_housing_and_rear_cover_install(message, title, history):
        # комбо ещё не обсуждали — пусть сработает обычный rear quote
        return None
    model = _resolve_model_from_dialog(message, title, history) or ""
    pretty = _pretty_iphone_model(model) if model else "вашей модели"
    if model and not is_one_piece_rear_glass_model(model):
        return (
            f"Если только заднее стекло/крышка на {pretty} — работа по замене крышки "
            f"ориентир около {_format_rear_glass_price_line(model).split('ориентир около ')[-1] if 'ориентир около' in _format_rear_glass_price_line(model) else '5 000 ₽'}. "
            f"{REAR_COVER_SEPARATE_NOTE} "
            "Оригинальную крышку в сборе могу показать из каталога — напишите цвет."
        )
    # fallback без ломки format line
    line = _format_rear_glass_price_line(model) if model else (
        "Заднее стекло/крышку меняем отдельно — сумму уточню по модели."
    )
    return (
        f"Понял, только заднее стекло/крышка, без замены рамы целиком. {line} "
        f"{REAR_COVER_SEPARATE_NOTE if model and not is_one_piece_rear_glass_model(model) else ''}"
    ).strip()


'''
    # Simpler cleaner version without nested format mess
    fn = '''
def answer_rear_glass_only_clarify(
    message: str,
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Клиент уточнил: только заднее стекло (не комбо корпус+крышка)."""
    t = _t(message or "")
    if not t:
        return None
    if not re.search(
        r"только\\s+(?:задн\\w*\\s+)?(?:стекл|крышк|панел)|"
        r"(?:стекл|крышк).{0,15}только|"
        r"только\\s+стекл\\w*\\s+сзади",
        t,
    ):
        return None
    # Нужен контекст, что до этого мешали корпус+крышку / корпус
    blob = _history_blob_user(history, message)
    if not (
        wants_housing_and_rear_cover_install(message, title, history)
        or re.search(r"корпус|рам", blob)
    ):
        return None
    model = _resolve_model_from_dialog(message, title, history) or ""
    line = (
        _format_rear_glass_price_line(model)
        if model
        else "Заднее стекло/крышку меняем отдельно — подскажите модель, назову сумму."
    )
    extra = ""
    if model and not is_one_piece_rear_glass_model(model):
        extra = f" {REAR_COVER_SEPARATE_NOTE} Могу скинуть оригинальные крышки из каталога — напишите цвет."
    return f"Понял, только заднее стекло/крышка, раму целиком не меняем. {line}{extra}".strip()


'''
    faq = faq.replace(anchor, fn + anchor, 1)
    print("OK rear glass only clarify")

FAQ.write_text(faq, encoding="utf-8")
print("OK faq written")

# --- conversation_service: cover stock/color before housing flow ---
if "answer_rear_glass_only_clarify" not in cs:
    cs = must(
        cs,
        "answer_display_intact_aside,",
        "answer_display_intact_aside,\n    answer_rear_glass_only_clarify,\n    is_back_cover_stock_or_color_ask,",
        "cs import",
    )

# Early: rear glass only clarify before cover combo
cs = must(
    cs,
    '''        # --- Дисплей целый на фоне корпуса/крышки — не каталог дисплеев ---
        intact = answer_display_intact_aside(
''',
    '''        only_glass = answer_rear_glass_only_clarify(
            current_message, title=title, history=history
        )
        if only_glass:
            return {"text": f"{greeting_prefix}{only_glass}"}

        # --- Дисплей целый на фоне корпуса/крышки — не каталог дисплеев ---
        intact = answer_display_intact_aside(
''',
    "cs only glass",
)

# Cover color/stock dump inside _try_housing_stock_flow start — better add before hous_flow call
# Find hous_flow = await self._try_housing_stock_flow
old_hous = '''        hous_flow = await self._try_housing_stock_flow(
'''
# Actually inject at start of _try_housing_stock_flow
old_flow_start = '''        """Корпус → оригинал на модель? → цвет? → ссылки из каталога."""
        # Не перехватывать ответ на уточнение дисплея («может есть тоже»)
'''
new_flow_start = '''        """Корпус → оригинал на модель? → цвет? → ссылки из каталога."""
        # «А крышка чёрная есть?» — каталог ЗАДНИХ КРЫШЕК, не корпусов
        if is_back_cover_stock_or_color_ask(current_message) and not re.search(
            r"корпус|рамк|рам[ауеы]", (current_message or "").lower()
        ):
            from app.services.faq_rules import (
                _extract_model_from_texts,
                _pretty_iphone_model,
                extract_requested_housing_color,
            )
            model = (
                _extract_model_from_texts(current_message)
                or _extract_model_from_texts(title or "")
            )
            if not model and history:
                for m in reversed(history):
                    model = _extract_model_from_texts(m.get("content") or "")
                    if model:
                        break
            if not model:
                return {
                    "text": (
                        f"{greeting_prefix}Подскажите модель iPhone — "
                        "покажу задние крышки из каталога."
                    )
                }
            color = extract_requested_housing_color(current_message)
            query = f"крышка {model}"
            try:
                results = await self.avito.search_items(
                    query, limit=CATALOG_SEARCH_LIMIT
                )
            except Exception:
                results = []
            if item_id:
                results = [
                    r
                    for r in (results or [])
                    if str(r.get("avito_item_id")) != str(item_id)
                ]
            if not results:
                return {
                    "text": (
                        f"{greeting_prefix}Сейчас задних крышек на "
                        f"{_pretty_iphone_model(model)} в каталоге не вижу. "
                        "Могу запомнить запрос."
                    )
                }
            # цвет: отфильтруем как корпуса
            block = format_housing_catalog_block(
                results, color=color, max_items=4
            ).replace("по корпусу", "по задним крышкам").replace(
                "Вот варианты по корпусу", "Вот варианты по задним крышкам"
            )
            # format intro constant
            block = block.replace(
                "Вот варианты по корпусу:", "Вот варианты задних крышек:"
            )
            text = f"{greeting_prefix}{block}"
            if len(text) > 980:
                text = text[:960].rsplit("\\n", 1)[0] + "\\n…"
            return {"text": text}

        # Не перехватывать ответ на уточнение дисплея («может есть тоже»)
'''

if old_flow_start not in cs:
    raise SystemExit("FAIL: housing flow start")
cs = cs.replace(old_flow_start, new_flow_start, 1)
print("OK housing flow cover branch")

# Import is_back_cover in the method's faq imports if needed - we use top-level import

CS.write_text(cs, encoding="utf-8")
print("OK cs written")
