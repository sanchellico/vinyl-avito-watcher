#!/usr/bin/env python3
"""Camera listing «в наличии?» → confirm «оригинальная камера на iPhone …?» → Да, в наличии.

Also: main cameras auto-yes for 11–17; NOT for 18 Pro / 18 Pro Max.
"""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


CAMERA_BLOCK = r'''

# --- КАМЕРА НА ЛОТЕ: УТОЧНЕНИЕ «ОРИГИНАЛ НА МОДЕЛЬ?» → ДА, В НАЛИЧИИ --------
# «подскажите камера в наличии?» на объявлении камеры → подтвердить модель → «Да, в наличии.»
# Основные камеры 11–17 линейки в наличии; 18 Pro / 18 Pro Max — не обещать автоматом.

_CAMERA_PART_LISTING_RE = re.compile(r"\bкамер", re.IGNORECASE)

CAMERA_LISTING_CONFIRM_MARKER = "оригинальная камера на"

CAMERA_LISTING_CONFIRM_TMPL = (
    "Правильно ли я понимаю, что вас интересует оригинальная камера на {model}?"
)

CAMERA_IN_STOCK_REPLY = "Да, в наличии."

CAMERA_LISTING_CONFIRM_NO_REPLY = (
    "Хорошо, уточните, пожалуйста, что именно нужно."
)

CAMERA_18_PRO_CHECK_REPLY = (
    "По этой модели наличие уточню — чуть позже отпишу."
)

_CAMERA_CONFIRM_YES_RE = re.compile(
    r"^(?:да+|ага|угу|конечно|верно|правильно|именно|то\s+что\s+нужно|"
    r"оригинал|камер|давайте|ок|хорошо|куплю|беру)[.!]?$"
    r"|да[,.]?\s*(?:оригинал|камер|верно|правильно|именно)|"
    r"интересует\s+оригинал|нужна\s+оригинал",
    re.IGNORECASE,
)

_CAMERA_CONFIRM_NO_RE = re.compile(
    r"^(?:нет|неа|не)[.!]?$|"
    r"не\s+оригинал|не\s+то|фронтал|селфи|"
    r"не\s+правильно|неверно",
    re.IGNORECASE,
)


def is_camera_part_listing(title: str = "") -> bool:
    """Объявление о продаже камеры (не корпус со словом «камера» в комплектации)."""
    t = _t(title)
    if not t or not _CAMERA_PART_LISTING_RE.search(t):
        return False
    # корпус / рамка — не лот камеры
    if re.search(r"корпус|рамк", t) and not re.search(
        r"^(?:основн\w*\s+)?камер|камер\w*\s+(?:iphone|айфон|\d)", t
    ):
        return False
    return True


def is_iphone_18_pro_line(
    message: str = "",
    title: str = "",
    description: str = "",
) -> bool:
    """iPhone 18 Pro / 18 Pro Max — основные камеры не обещаем автоматом."""
    blob = f"{_t(message)} {_t(title)} {_t(description)}"
    if re.search(r"iphone\s+18\s+pro(?:\s*max)?\b", blob):
        return True
    if re.search(
        r"(?:на|для|под)\s+18\s+pro(?:\s*max)?\b|"
        r"\b18\s+pro(?:\s*max)?\b",
        blob,
    ):
        # не путать с «18» без Pro, если когда-нибудь появится
        if re.search(r"\b18\s+pro", blob):
            return True
    return False


def is_camera_listing_stock_ask(
    message: str,
    title: str = "",
    description: str = "",
) -> bool:
    """«Камера в наличии?» на лоте-камере конкретной модели — нужно уточнение."""
    if not is_camera_part_listing(title):
        return False
    if is_housing_listing(title, description):
        return False
    # фронтальная на лоте — оставляем старый auto-yes (кроме 17)
    if is_front_camera_context(message, title, description) and not is_rear_main_camera_context(
        message, title, description
    ):
        return False
    if not AVAILABILITY_Q_RE.search(_t(message)):
        return False
    if not is_rear_main_camera_context(message, title, description):
        # голое «в наличии?» на лоте камеры — тоже про эту камеру
        if not (
            BARE_CAMERA_RE.search(_t(title))
            and AVAILABILITY_Q_RE.search(_t(message))
        ):
            return False
    model = _extract_model_from_texts(message) or _extract_model_from_texts(title)
    return bool(model)


def camera_listing_confirm_question(
    message: str = "",
    title: str = "",
) -> Optional[str]:
    model = _extract_model_from_texts(message or "") or _extract_model_from_texts(
        title or ""
    )
    if not model:
        return None
    pretty = _pretty_iphone_model(model)
    return CAMERA_LISTING_CONFIRM_TMPL.format(model=pretty)


def _camera_confirm_model_from_history(
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    for m in reversed(history or []):
        if m.get("role") != "assistant":
            continue
        c = m.get("content") or ""
        if CAMERA_LISTING_CONFIRM_MARKER in _t(c):
            return _extract_model_from_texts(c)
    return None


def _last_bot_asked_camera_listing_confirm(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return CAMERA_LISTING_CONFIRM_MARKER in _t(msg.get("content") or "")
    return False


def answer_camera_listing_confirm_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """После уточнения про оригинальную камеру на модели. Текст ответа или None."""
    if not _last_bot_asked_camera_listing_confirm(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _CAMERA_CONFIRM_NO_RE.search(t):
        return CAMERA_LISTING_CONFIRM_NO_REPLY
    yes = bool(
        _CAMERA_CONFIRM_YES_RE.search(t)
        or _SERIOUS_STOCK_SHORT_YES_RE.match(t)
        or (
            re.search(r"\bда\b|верно|правильно|оригинал|камер", t)
            and not re.search(r"\bнет\b|не\s+оригинал|фронтал|селфи", t)
        )
    )
    if not yes:
        return None
    model = _camera_confirm_model_from_history(history) or _extract_model_from_texts(
        title
    )
    if is_iphone_18_pro_line(message, title, description) or (
        model and is_iphone_18_pro_line(model, title, description)
    ):
        return CAMERA_18_PRO_CHECK_REPLY
    return CAMERA_IN_STOCK_REPLY

'''


# --- faq_rules: append camera block before answer_main_camera_availability ---
faq = FAQ.read_text(encoding="utf-8")
if "is_camera_listing_stock_ask" in faq:
    print("camera block already present — skip append")
else:
    anchor = "\ndef answer_main_camera_availability("
    if anchor not in faq:
        raise SystemExit("answer_main_camera_availability anchor missing")
    FAQ.write_text(faq.replace(anchor, CAMERA_BLOCK + anchor, 1), encoding="utf-8")
    print("OK appended camera confirm block")

# Update answer_main_camera_availability: skip 18 Pro; skip camera-listing (confirm flow)
must_replace(
    FAQ,
    '''def answer_main_camera_availability(
    message: str,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """Наличие камер: основная — всегда да; фронт — да, кроме линейки iPhone 17."""
    if not AVAILABILITY_Q_RE.search(_t(message)):
        return None
    if is_rear_main_camera_context(message, title, description):
        return "Да, в наличии."
    if is_front_camera_context(message, title, description):
        if is_iphone_17_line(message, title, description):
            return None
        return "Да, в наличии."
    return None
''',
    '''def answer_main_camera_availability(
    message: str,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """Наличие камер: основная 11–17 — да; 18 Pro/Pro Max — нет авто; фронт — да, кроме 17."""
    if not AVAILABILITY_Q_RE.search(_t(message)):
        return None
    # На лоте-камере сначала уточняем модель (is_camera_listing_stock_ask)
    if is_camera_listing_stock_ask(message, title, description):
        return None
    if is_rear_main_camera_context(message, title, description):
        if is_iphone_18_pro_line(message, title, description):
            return None
        return "Да, в наличии."
    if is_front_camera_context(message, title, description):
        if is_iphone_17_line(message, title, description):
            return None
        return "Да, в наличии."
    return None
''',
    "answer_main_camera_availability",
)

# --- conversation_service imports ---
must_replace(
    CONV,
    '''    answer_main_camera_availability,
    answer_flex_availability,
''',
    '''    answer_main_camera_availability,
    is_camera_listing_stock_ask,
    camera_listing_confirm_question,
    answer_camera_listing_confirm_followup,
    answer_flex_availability,
''',
    "conv_imports",
)

# Wire flow before battery (or right before cam_stock). Prefer early with battery/display.
must_replace(
    CONV,
    '''        # --- АКБ/аккумулятор: уточнение «оригинал?» → каталог ---
        batt_flow = await self._try_battery_stock_flow(
''',
    '''        # --- Камера на лоте: уточнение «оригинал на модель?» → да в наличии ---
        cam_confirm = self._try_camera_listing_confirm_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            title=title,
            description=description,
        )
        if cam_confirm:
            return cam_confirm

        # --- АКБ/аккумулятор: уточнение «оригинал?» → каталог ---
        batt_flow = await self._try_battery_stock_flow(
''',
    "conv_wire_camera",
)

# Skip 90% glance for camera listing stock ask
must_replace(
    CONV,
    '''            if not (
                is_motherboard_stock_request(current_message)
                or is_display_stock_request(current_message)
                or is_battery_stock_request(current_message)
            ):
''',
    '''            if not (
                is_motherboard_stock_request(current_message)
                or is_display_stock_request(current_message)
                or is_battery_stock_request(current_message)
                or is_camera_listing_stock_ask(
                    current_message, title, description
                )
            ):
''',
    "conv_skip_glance_camera",
)

# Insert method before _try_battery_stock_flow
method = '''
    def _try_camera_listing_confirm_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        title: str = "",
        description: str = "",
    ):
        """Лот-камера + «в наличии?» → уточнение модели → «Да, в наличии.»"""
        follow = answer_camera_listing_confirm_followup(
            current_message,
            history,
            title=title,
            description=description,
        )
        if follow:
            return {"text": f"{greeting_prefix}{follow}"}

        if not is_camera_listing_stock_ask(
            current_message, title, description
        ):
            return None

        q = camera_listing_confirm_question(current_message, title)
        if not q:
            return None
        return {"text": f"{greeting_prefix}{q}"}

'''

conv = CONV.read_text(encoding="utf-8")
if "def _try_camera_listing_confirm_flow(" in conv:
    print("camera method already present")
else:
    anchor = "    async def _try_battery_stock_flow("
    if anchor not in conv:
        raise SystemExit("battery method anchor missing")
    CONV.write_text(conv.replace(anchor, method + "\n" + anchor, 1), encoding="utf-8")
    print("OK camera method inserted")

# --- llm_prompts ---
prompt = PROMPT.read_text(encoding="utf-8")
old_cam = """--- НАЛИЧИЕ КАМЕР ---
Вопрос: основная / задняя камера в наличии? / есть основная камера на iPhone …?
Ответ: Да, в наличии.
Вопрос: фронтальная / селфи / TrueDepth камера в наличии (НЕ линейка iPhone 17)?
Ответ: Да, в наличии.
ВАЖНО: Основная (задняя) камера любой модели — всегда «Да, в наличии». Фронтальная/селфи — тоже «Да, в наличии», КРОМЕ всей линейки iPhone 17 (17 / Plus / Pro / Pro Max / e и аналоги) — для 17-й фронтальной НЕ обещай наличие сам, используй обычный сценарий «гляну / уточню». Не уводи эти вопросы в каталог без нужды.
"""
new_cam = """--- НАЛИЧИЕ КАМЕР ---
Вопрос: основная / задняя камера в наличии? / есть основная камера на iPhone …?
Ответ: Да, в наличии. (основные камеры на все модели iPhone с 11 по 17-ю линейку есть; БЕЗ офферов «на 90%»).
ИСКЛЮЧЕНИЕ: iPhone 18 Pro и 18 Pro Max — НЕ обещай «Да, в наличии» сам, используй обычный сценарий «гляну / уточню».
Вопрос: фронтальная / селфи / TrueDepth камера в наличии (НЕ линейка iPhone 17)?
Ответ: Да, в наличии.
ВАЖНО — лот камеры: если клиент пишет в объявлении о продаже камеры («подскажите камера в наличии?») — СНАЧАЛА уточни: «Правильно ли я понимаю, что вас интересует оригинальная камера на iPhone …?» (модель из названия лота). После «да» — «Да, в наличии.» (кроме 18 Pro / 18 Pro Max).
Фронтальная/селфи — тоже «Да, в наличии», КРОМЕ всей линейки iPhone 17 — для 17-й фронтальной НЕ обещай наличие сам. Не уводи вопросы про камеры в каталог без нужды.
"""
if "оригинальная камера на iPhone" in prompt and "18 Pro" in prompt:
    print("prompt camera section already updated")
elif old_cam in prompt:
    PROMPT.write_text(prompt.replace(old_cam, new_cam, 1), encoding="utf-8")
    print("OK prompt")
else:
    raise SystemExit("FAIL prompt: НАЛИЧИЕ КАМЕР block not found exactly")

print("DONE")
