#!/usr/bin/env python3
"""Bare «камера на iPhone …?» → уточнить: основная или фронтальная."""
from pathlib import Path

faq = Path("/root/avito-bot/app/services/faq_rules.py")
ft = faq.read_text(encoding="utf-8")

BLOCK = r'''
# --- КАМЕРА: УТОЧНЕНИЕ ОСНОВНАЯ / ФРОНТАЛЬНАЯ --------------------------------
# «Есть камера на 14 Pro?» без типа — не угадывать основную, спросить тип.

CAMERA_TYPE_CLARIFY_REPLY = (
    "Уточните, пожалуйста: нужна основная камера или фронтальная?"
)

CAMERA_TYPE_CLARIFY_MARKER = "основная камера или фронтальная"

_CAMERA_NEED_ASK_RE = re.compile(
    r"(?:есть|наличи|ищу|нужн|подскаж|интересу|купл|найд|нет\s+ли|имеется)"
    r".{0,50}камер|"
    r"камер\w*.{0,40}(?:есть|наличи|ищу|нужн|найд|на\s+(?:айфон|iphone|\d)|"
    r"для\s+(?:айфон|iphone|\d))",
    re.IGNORECASE,
)


def message_names_camera_type(message: str) -> Optional[str]:
    """Из текста сообщения: 'main' | 'front' | None (без угадывания по title)."""
    msg = _t(message)
    if not msg:
        return None
    front = bool(FRONT_CAMERA_CTX_RE.search(msg))
    rear = bool(REAR_MAIN_CAMERA_CTX_RE.search(msg))
    if front and not rear:
        return "front"
    if rear and not front:
        return "main"
    if re.search(
        r"^(?:основн\w*|задн\w*|тыльн\w*)(?:\s+камер\w*)?[.!?]*$", msg
    ):
        return "main"
    if re.search(
        r"^(?:фронт\w*|селфи|передн\w*)(?:\s+камер\w*)?[.!?]*$", msg
    ):
        return "front"
    return None


def needs_camera_type_clarify(
    message: str,
    title: str = "",
    description: str = "",
) -> bool:
    """Голое «камера на модель?» без «основная/фронт» — спросить тип."""
    msg = _t(message)
    if not msg or not BARE_CAMERA_RE.search(msg):
        return False
    if message_names_camera_type(message):
        return False
    if not _CAMERA_NEED_ASK_RE.search(msg):
        return False
    if is_camera_diagnostic_question(message):
        return False
    # Комплектация корпуса на этом лоте — другой ответ
    if is_housing_listing(title, description) and _models_match(message, title):
        return False
    # На лоте-камере про ЭТОТ лот («в наличии?») — тип уже в title
    if is_camera_part_listing(title):
        msg_model = _extract_model_from_texts(message)
        if not msg_model or _models_match(message, title):
            if AVAILABILITY_Q_RE.search(msg) or _SOLD_CHECK_RE.search(msg):
                return False
    return True


def answer_camera_type_clarify(
    message: str,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    if needs_camera_type_clarify(message, title, description):
        return CAMERA_TYPE_CLARIFY_REPLY
    return None


def _last_bot_asked_camera_type(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return CAMERA_TYPE_CLARIFY_MARKER in _t(msg.get("content") or "")
    return False


def _camera_model_from_prior_user(
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    for m in reversed(history or []):
        if m.get("role") != "user":
            continue
        c = m.get("content") or ""
        if not BARE_CAMERA_RE.search(_t(c)):
            continue
        model = _extract_model_from_texts(c)
        if model:
            return model
    return None


def answer_camera_type_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """После «основная или фронтальная?» — наличие по выбранному типу."""
    if not _last_bot_asked_camera_type(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 180:
        return None
    kind = message_names_camera_type(message)
    if not kind:
        if re.search(r"обе|любая|вс[её\s]*равно|без\s+разницы", t):
            return CAMERA_TYPE_CLARIFY_REPLY
        return None
    model = (
        _extract_model_from_texts(message)
        or _camera_model_from_prior_user(history)
        or _extract_model_from_texts(title)
    )
    pretty = _pretty_iphone_model(model) if model else ""
    if kind == "main":
        synth = (
            f"есть основная камера на {pretty}?"
            if pretty
            else "есть основная камера в наличии?"
        )
    else:
        synth = (
            f"есть фронтальная камера на {pretty}?"
            if pretty
            else "есть фронтальная камера в наличии?"
        )
    stock = answer_main_camera_availability(
        synth, title=title, description=description
    )
    if stock:
        return stock
    if kind == "front" and model and is_iphone_17_line(model):
        return "По фронтальной камере на эту модель наличие уточню — чуть позже отпишу."
    if kind == "main" and model and is_iphone_18_pro_line(model):
        return CAMERA_18_PRO_CHECK_REPLY
    return "По этой модели наличие уточню — чуть позже отпишу."

'''

# Insert before camera listing confirm section
anchor = "# --- КАМЕРА НА ЛОТЕ: УТОЧНЕНИЕ «ОРИГИНАЛ НА МОДЕЛЬ?» → ДА, В НАЛИЧИИ"
if "CAMERA_TYPE_CLARIFY_REPLY" not in ft:
    if anchor not in ft:
        raise SystemExit("camera listing anchor not found")
    ft = ft.replace(anchor, BLOCK + "\n" + anchor, 1)
    print("OK faq block")
else:
    print("SKIP faq block")

# Guard answer_main_camera_availability
old_mca = '''def answer_main_camera_availability(
    message: str,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """Наличие камер: основная 11–17 — да; 18 Pro/Pro Max — нет авто; фронт — да, кроме 17.

    «не продали?» / «в наличии?» на лоте основной камеры — сразу «Да, в наличии»,
    без вызова продавца и без ожидания «+».
    """
    t = _t(message)
    if not (AVAILABILITY_Q_RE.search(t) or _SOLD_CHECK_RE.search(t)):
        return None
    # На лоте-камере «камера в наличии?» → уточнение модели; «не продали?» — нет
    if is_camera_listing_stock_ask(message, title, description):
        return None
'''

new_mca = '''def answer_main_camera_availability(
    message: str,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """Наличие камер: основная 11–17 — да; 18 Pro/Pro Max — нет авто; фронт — да, кроме 17.

    «не продали?» / «в наличии?» на лоте основной камеры — сразу «Да, в наличии»,
    без вызова продавца и без ожидания «+».
    """
    t = _t(message)
    if not (AVAILABILITY_Q_RE.search(t) or _SOLD_CHECK_RE.search(t)):
        return None
    # Голое «камера на модель?» без типа — сначала clarify (не угадывать основную)
    if needs_camera_type_clarify(message, title, description):
        return None
    # На лоте-камере «камера в наличии?» → уточнение модели; «не продали?» — нет
    if is_camera_listing_stock_ask(message, title, description):
        return None
'''

# Problem: answer_camera_type_followup calls answer_main_camera_availability which is
# defined AFTER our new block if we insert before camera listing section.
# Our BLOCK is inserted BEFORE camera listing, but answer_main_camera_availability
# is AFTER that section. followup calls answer_main_camera_availability at runtime — OK.
# But needs_camera_type_clarify is used inside answer_main_camera_availability —
# needs is defined before listing section, answer_main is after — OK at runtime.

# Circular: BLOCK's answer_camera_type_followup calls answer_main_camera_availability
# which is defined later — OK at runtime.
# answer_main_camera_availability calls needs_camera_type_clarify — defined earlier — OK.

# BUT: we insert BLOCK before listing section which includes answer_main_camera_availability.
# followup is in BLOCK before answer_main is defined — fine for Python.

if "if needs_camera_type_clarify(message, title, description):" not in ft:
    if old_mca not in ft:
        raise SystemExit("answer_main_camera_availability header not found")
    ft = ft.replace(old_mca, new_mca, 1)
    print("OK mca guard")
else:
    print("SKIP mca guard")

# Confirm await marker
old_markers = '''    "оригинальная камера на",
'''
new_markers = '''    "оригинальная камера на",
    "основная камера или фронтальная",
'''
if "основная камера или фронтальная" not in ft.split("_CONFIRM_AWAIT_MARKERS", 1)[-1][:800]:
    if old_markers not in ft:
        raise SystemExit("confirm markers not found")
    ft = ft.replace(old_markers, new_markers, 1)
    print("OK markers")
else:
    print("SKIP markers")

# Short confirm + cooldown: фронт/основн
old_short = '''    r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"
'''
new_short = '''    r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"
    r"основн\\w*|фронт\\w*|селфи|задн\\w*|тыльн\\w*|"
'''
if "основн\\w*|фронт\\w*|селфи" not in ft and "основн\\w*|фронт" not in ft:
    # try unescaped in file
    if 'r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"' in ft:
        ft = ft.replace(
            'r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"',
            'r"аккумулятор|камер|плата|материнск|swap|свап|рабоч|"\n'
            '    r"основн\\w*|фронт\\w*|селфи|задн\\w*|тыльн\\w*|"',
            1,
        )
        print("OK short confirm")
    else:
        print("WARN short confirm")
else:
    print("SKIP short confirm")

faq.write_text(ft, encoding="utf-8")

# --- conversation_service wire ---
cs = Path("/root/avito-bot/app/services/conversation_service.py")
ct = cs.read_text(encoding="utf-8")

imp_old = """    answer_main_camera_availability,
    is_camera_listing_stock_ask,
    camera_listing_confirm_question,
    answer_camera_listing_confirm_followup,
"""
imp_new = """    answer_main_camera_availability,
    is_camera_listing_stock_ask,
    camera_listing_confirm_question,
    answer_camera_listing_confirm_followup,
    answer_camera_type_clarify,
    answer_camera_type_followup,
    needs_camera_type_clarify,
"""
if "answer_camera_type_clarify" not in ct:
    if imp_old not in ct:
        raise SystemExit("imports not found")
    ct = ct.replace(imp_old, imp_new, 1)
    print("OK imports")
else:
    print("SKIP imports")

flow = '''
        # --- Камера без типа: «основная или фронтальная?» ---
        cam_type_follow = answer_camera_type_followup(
            current_message,
            history,
            title=title,
            description=description,
        )
        if cam_type_follow:
            return {"text": f"{greeting_prefix}{cam_type_follow}"}
        cam_type_q = answer_camera_type_clarify(
            current_message, title=title, description=description
        )
        if cam_type_q:
            return {"text": f"{greeting_prefix}{cam_type_q}"}

'''

needle = '''        # --- Камера на лоте: уточнение «оригинал на модель?» → да в наличии ---
        cam_confirm = self._try_camera_listing_confirm_flow(
'''
if "answer_camera_type_clarify(" not in ct:
    if needle not in ct:
        raise SystemExit("cam_confirm needle not found")
    ct = ct.replace(needle, flow + needle, 1)
    print("OK wire before cam_confirm")
else:
    print("SKIP wire")

# Also skip product catalog dump for bare camera needing clarify —
# already handled if clarify runs before product request. Good.

# Early avail block: skip glance when needs clarify
old_early = '''                or is_camera_listing_stock_ask(
                    current_message, title, description
                )
                or is_housing_stock_request(
                    current_message, title, description
                )
'''
new_early = '''                or is_camera_listing_stock_ask(
                    current_message, title, description
                )
                or needs_camera_type_clarify(
                    current_message, title, description
                )
                or is_housing_stock_request(
                    current_message, title, description
                )
'''
if "needs_camera_type_clarify(\n                    current_message, title, description\n                )" not in ct:
    if old_early not in ct:
        print("WARN early skip")
    else:
        ct = ct.replace(old_early, new_early, 1)
        print("OK early skip")
else:
    print("SKIP early skip")

cs.write_text(ct, encoding="utf-8")

# webhook cooldown: фронтал/основн
wh = Path("/root/avito-bot/app/api/webhook.py")
wt = wh.read_text(encoding="utf-8")
old_cd = '''        r"оригинал|корпус|модул|акб|аккумулятор|камер|плата|swap|свап|рабоч)"
'''
new_cd = '''        r"оригинал|корпус|модул|акб|аккумулятор|камер|плата|swap|свап|рабоч|"
        r"основн\\w*|фронт\\w*|селфи|задн\\w*|тыльн\\w*)"
'''
if "основн\\w*|фронт\\w*|селфи" not in wt and "фронт\\w*|селфи" not in wt:
    if old_cd not in wt:
        # try exact from file
        if 'r"оригинал|корпус|модул|акб|аккумулятор|камер|плата|swap|свап|рабоч)"' in wt:
            wt = wt.replace(
                'r"оригинал|корпус|модул|акб|аккумулятор|камер|плата|swap|свап|рабоч)"',
                'r"оригинал|корпус|модул|акб|аккумулятор|камер|плата|swap|свап|рабоч|"\n'
                '        r"основн\\w*|фронт\\w*|селфи|задн\\w*|тыльн\\w*)"',
                1,
            )
            wh.write_text(wt, encoding="utf-8")
            print("OK cooldown")
        else:
            print("WARN cooldown")
    else:
        wt = wt.replace(old_cd, new_cd, 1)
        wh.write_text(wt, encoding="utf-8")
        print("OK cooldown")
else:
    print("SKIP cooldown")

print("DONE")
