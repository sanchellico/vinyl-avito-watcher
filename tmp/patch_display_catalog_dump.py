#!/usr/bin/env python3
"""Display stock: soft yes → catalog dump; don't let housing steal; query +оригинал."""
from pathlib import Path
import py_compile

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# 1) Broader stock request: model from title when экран/дисплей + intent
must_replace(
    FAQ,
    '''    if _extract_model_from_texts(msg):
        return True
    # «на него / кстати» — модель из названия лота
    if title and (
        FOLLOWUP_PART_RE.search(t)
        or re.search(r"на него|на неё|кстати|тоже|также", t)
    ):
        return bool(_extract_model_from_texts(title))
    return False
''',
    '''    if _extract_model_from_texts(msg):
        return True
    # Модель из лота: «найдется экран?», «дисплей на него», «может есть тоже»
    if title and _extract_model_from_texts(title):
        if (
            FOLLOWUP_PART_RE.search(t)
            or re.search(
                r"на него|на неё|кстати|тоже|также|"
                r"найд[её]т|есть\\s*\\?|у\\s+вас|у\\s+тебя|разбит",
                t,
            )
            or _DISPLAY_STOCK_INTENT_RE.search(t)
        ):
            return True
    # Недавнее уточнение про модуль + короткий follow-up без слова «экран»
    if _recent_bot_asked_display_module_confirm(history) and re.search(
        r"может|тоже|есть|найд|нужн|да|ага|угу|конечно",
        t,
    ):
        return True
    return False
''',
    "display_stock_req",
)


# 2) Look back for display confirm (not only last assistant = housing)
must_replace(
    FAQ,
    '''def _last_bot_asked_display_module_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return DISPLAY_MODULE_CONFIRM_MARKER in _t(msg.get("content") or "")
    return False


def answer_display_module_confirm_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """
    После уточнения про дисплейный модуль.
    «__SEARCH__» — искать в каталоге; текст — отказ; None — не наш follow-up.
    """
    if not _last_bot_asked_display_module_confirm(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _DISPLAY_CONFIRM_NO_RE.search(t):
        return DISPLAY_CONFIRM_NO_REPLY
    if (
        _DISPLAY_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
    ):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|модул|именно|ищу", t) and not re.search(
        r"\\bнет\\b|не\\s+модул|только\\s+стекл|не\\s+верно|неправильно", t
    ):
        return "__SEARCH__"
    return None
''',
    '''def _last_bot_asked_display_module_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """True if the most recent assistant turn is the display-module confirm."""
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return DISPLAY_MODULE_CONFIRM_MARKER in _t(msg.get("content") or "")
    return False


def _recent_bot_asked_display_module_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
    *,
    lookback: int = 8,
) -> bool:
    """Display confirm in recent assistant messages (housing may have interrupted)."""
    seen = 0
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        c = _t(msg.get("content") or "")
        if DISPLAY_MODULE_CONFIRM_MARKER in c:
            return True
        seen += 1
        if seen >= lookback:
            break
    return False


def answer_display_module_confirm_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """
    После уточнения про дисплейный модуль.
    «__SEARCH__» — искать в каталоге; текст — отказ; None — не наш follow-up.
    """
    if not (
        _last_bot_asked_display_module_confirm(history)
        or _recent_bot_asked_display_module_confirm(history)
    ):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _DISPLAY_CONFIRM_NO_RE.search(t):
        return DISPLAY_CONFIRM_NO_REPLY
    if (
        _DISPLAY_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or is_confirm_agree(t)
    ):
        return "__SEARCH__"
    if re.search(r"\\bда\\b|верно|правильно|модул|именно|ищу", t) and not re.search(
        r"\\bнет\\b|не\\s+модул|только\\s+стекл|не\\s+верно|неправильно", t
    ):
        return "__SEARCH__"
    # «Может есть у вас тоже» / «Найдется экран?» после уточнения — сразу каталог
    if re.search(
        r"может|тоже|также|найд[её]т|есть|нужн|экран|дисплей|модул|"
        r"конечно|давайте|покаж|скин|вариант",
        t,
    ) and not re.search(
        r"\\bнет\\b|не\\s+нуж|не\\s+надо|только\\s+стекл|не\\s+модул",
        t,
    ):
        return "__SEARCH__"
    return None
''',
    "display_followup",
)


# 3) Catalog query: дисплей {model} оригинал
must_replace(
    FAQ,
    '''    if not model:
        return None
    return f"дисплей {model}"
''',
    '''    if not model:
        return None
    return f"дисплей {model} оригинал"
''',
    "display_query_orig",
)


# 4) conversation: always resolve pending display confirm BEFORE housing
must_replace(
    CONV,
    '''        # --- Дисплей раньше корпуса, если в сообщении экран/дисплей (не корпус) ---
        _msg_l = (current_message or "").lower()
        _disp_first = (
            ("дисплей" in _msg_l or "экран" in _msg_l)
            and "корпус" not in _msg_l
        )
        if _disp_first:
            disp_flow_early = await self._try_display_stock_flow(
                current_message=current_message,
                history=history,
                greeting_prefix=greeting_prefix,
                avito_chat_id=avito_chat_id,
                item_id=item_id,
                title=title,
                description=description,
            )
            if disp_flow_early:
                return disp_flow_early

        # --- Корпус: уточнение «оригинал?» → цвет? → каталог ---
        hous_flow = await self._try_housing_stock_flow(
''',
    '''        # --- Дисплей: follow-up/наличие раньше корпуса (даже без слова «экран» в «тоже есть?») ---
        _msg_l = (current_message or "").lower()
        _disp_first = (
            ("дисплей" in _msg_l or "экран" in _msg_l)
            and "корпус" not in _msg_l
        )
        # Всегда пробуем display flow до корпуса: pending confirm + «найдется экран?»
        disp_flow_early = await self._try_display_stock_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
            title=title,
            description=description,
        )
        if disp_flow_early:
            return disp_flow_early

        # --- Корпус: уточнение «оригинал?» → цвет? → каталог ---
        hous_flow = await self._try_housing_stock_flow(
''',
    "conv_display_before_housing",
)


# 5) When display search runs — optional short glance then catalog via after_send?
# Prefer single message with catalog (current). Also skip LLM warehouse promise:
# if is_display_stock_request and we somehow miss, still covered by early flow.

# Avoid housing re-asking when display confirm is recent and message has no housing intent
must_replace(
    CONV,
    '''        """Корпус → оригинал на модель? → цвет? → ссылки из каталога."""
        color_follow = answer_housing_color_followup(current_message, history)
''',
    '''        """Корпус → оригинал на модель? → цвет? → ссылки из каталога."""
        # Не перехватывать ответ на уточнение дисплея («может есть тоже»)
        from app.services.faq_rules import (
            answer_display_module_confirm_followup as _adf,
            _recent_bot_asked_display_module_confirm as _rdb,
        )
        if _adf(current_message, history) or (
            _rdb(history)
            and re.search(
                r"дисплей|экран|может|тоже|найд|есть",
                (current_message or "").lower(),
            )
            and "корпус" not in (current_message or "").lower()
        ):
            return None

        color_follow = answer_housing_color_followup(current_message, history)
''',
    "housing_defer_display",
)

for p in (FAQ, CONV):
    py_compile.compile(str(p), doraise=True)
    print(f"COMPILE_OK {p.name}")
