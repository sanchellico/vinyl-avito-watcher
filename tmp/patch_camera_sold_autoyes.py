#!/usr/bin/env python3
"""«не продали?» / наличие на лоте основной камеры → авто «Да, в наличии» без ожидания продавца."""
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


must_replace(
    FAQ,
    '''AVAILABILITY_Q_RE = re.compile(
    r"в\\s+наличии|"
    r"в\\s+продаже|"
    r"есть\\s+(?:ли\\s+)?в\\s+продаже|"
    r"ещ[её]\\s+прода|"
    r"прода[её]те|"
    r"прода[её]тся|"
    r"есть\\s+ли|"
    r"имеется|"
    r"^есть\\?*$|"
    r"остал\\w*\\s*(?:ли)?|"
    r"(?:есть|нужн\\w*|ищу|имеется).{0,40}(?:камер|фронталк|селфи|truedepth)|"
    r"(?:камер|фронталк\\w*|селфи).{0,30}(?:есть|наличи|имеется|прода)|"
    r"не\\s+найд[её]т|найд[её]тся|завалял",
    re.IGNORECASE,
)
''',
    '''# «не продали?» = вопрос о наличии текущего лота
_SOLD_CHECK_RE = re.compile(
    r"не\\s+продал|"
    r"ещ[её]\\s+(?:не\\s+)?прода|"
    r"продали\\s*\\?|"
    r"уже\\s+прода|"
    r"остал(?:ся|ась|ось)\\s*\\?",
    re.IGNORECASE,
)

AVAILABILITY_Q_RE = re.compile(
    r"в\\s+наличии|"
    r"в\\s+продаже|"
    r"есть\\s+(?:ли\\s+)?в\\s+продаже|"
    r"ещ[её]\\s+прода|"
    r"прода[её]те|"
    r"прода[её]тся|"
    r"не\\s+продал|"
    r"уже\\s+прода|"
    r"есть\\s+ли|"
    r"имеется|"
    r"^есть\\?*$|"
    r"остал\\w*\\s*(?:ли)?|"
    r"(?:есть|нужн\\w*|ищу|имеется).{0,40}(?:камер|фронталк|селфи|truedepth)|"
    r"(?:камер|фронталк\\w*|селфи).{0,30}(?:есть|наличи|имеется|прода)|"
    r"не\\s+найд[её]т|найд[её]тся|завалял",
    re.IGNORECASE,
)
''',
    "avail_sold_check",
)

# Camera listing confirm should NOT steal «не продали?» — that's lot availability
must_replace(
    FAQ,
    '''def is_camera_listing_stock_ask(
    message: str,
    title: str = "",
    description: str = "",
) -> bool:
    """«Камера в наличии?» на лоте-камере конкретной модели — нужно уточнение."""
    if not is_camera_part_listing(title):
        return False
    if is_housing_listing(title, description):
        return False
''',
    '''def is_camera_listing_stock_ask(
    message: str,
    title: str = "",
    description: str = "",
) -> bool:
    """«Камера в наличии?» на лоте-камере конкретной модели — нужно уточнение."""
    if not is_camera_part_listing(title):
        return False
    if is_housing_listing(title, description):
        return False
    # «не продали?» про ЭТОТ лот — сразу наличие, без уточнения модели
    if _SOLD_CHECK_RE.search(_t(message)) and not re.search(
        r"\\bкамер", _t(message)
    ):
        return False
''',
    "camera_listing_skip_sold",
)

must_replace(
    FAQ,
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
    '''def answer_main_camera_availability(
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
    if listing_temporarily_unavailable(title, description):
        return None
    if is_rear_main_camera_context(message, title, description):
        if is_iphone_18_pro_line(message, title, description):
            return None
        return "Да, в наличии."
    if is_front_camera_context(message, title, description):
        if is_iphone_17_line(message, title, description):
            return None
        return "Да, в наличии."
    # Голое «не продали?» / «есть?» на лоте основной камеры (слово «камера» только в title)
    if is_camera_part_listing(title) and is_rear_main_camera_context(
        "", title, description
    ):
        if is_iphone_18_pro_line(message, title, description):
            return None
        return "Да, в наличии."
    return None
''',
    "answer_main_camera",
)

# conversation_service availability_patterns — add не продали
must_replace(
    CONV,
    '''        availability_patterns = [
            r"в наличии",
            r"в продаже",
            r"есть в продаже",
            r"ещ[её]\\s+прода",
            r"прода[её]те",
            r"прода[её]тся",
            r"^есть\\?*$",
            r"есть в наличии",
            r"(?:аккумулятор|акб|батаре\\w*|дисплей|экран|корпус|камер|плат|шлейф|крышк|антенн).{0,20}(?:есть|наличи|имеется|прода)",
            r"(?:есть|наличи|имеется|прода).{0,25}(?:аккумулятор|акб|батаре|дисплей|экран|корпус|камер|плат|шлейф|крышк|антенн)",
        ]
''',
    '''        availability_patterns = [
            r"в наличии",
            r"в продаже",
            r"есть в продаже",
            r"ещ[её]\\s+прода",
            r"прода[её]те",
            r"прода[её]тся",
            r"не\\s+продал",
            r"уже\\s+прода",
            r"^есть\\?*$",
            r"есть в наличии",
            r"(?:аккумулятор|акб|батаре\\w*|дисплей|экран|корпус|камер|плат|шлейф|крышк|антенн).{0,20}(?:есть|наличи|имеется|прода)",
            r"(?:есть|наличи|имеется|прода).{0,25}(?:аккумулятор|акб|батаре|дисплей|экран|корпус|камер|плат|шлейф|крышк|антенн)",
        ]
''',
    "avail_patterns",
)

# After cam auto-yes path: if glance would summon stock for camera — skip.
# Also when answer_main_camera fires, use optional after_send theatrical check.
# User asked: affirm after "went to warehouse" without waiting for seller.
# Implement: first short "глянул" then "Да, в наличии" via after_send for sold-check on camera.

must_replace(
    CONV,
    '''        cam_stock = answer_main_camera_availability(
            current_message, title=title, description=description
        )
        if cam_stock:
            return {"text": f"{greeting_prefix}{cam_stock}"}
''',
    '''        cam_stock = answer_main_camera_availability(
            current_message, title=title, description=description
        )
        if cam_stock:
            # Основные камеры: «проверил на складе» сами, без ожидания «+» продавца
            from app.services.faq_rules import _SOLD_CHECK_RE as _sold_re
            if _sold_re.search((current_message or "").lower()) or re.search(
                r"в наличии|есть\\?", (current_message or "").lower()
            ):
                return {
                    "text": f"{greeting_prefix}Секунду — гляну на складе.",
                    "after_send": [
                        {"type": "text", "content": cam_stock},
                    ],
                }
            return {"text": f"{greeting_prefix}{cam_stock}"}
''',
    "cam_stock_after_send",
)

# Same for cam_stock2 in availability block
must_replace(
    CONV,
    '''            cam_stock2 = answer_main_camera_availability(
                current_message, title=title, description=description
            )
            if cam_stock2:
                return {"text": f"{greeting_prefix}{cam_stock2}"}
''',
    '''            cam_stock2 = answer_main_camera_availability(
                current_message, title=title, description=description
            )
            if cam_stock2:
                return {
                    "text": f"{greeting_prefix}Секунду — гляну на складе.",
                    "after_send": [
                        {"type": "text", "content": cam_stock2},
                    ],
                }
''',
    "cam_stock2_after_send",
)

# cam_stock0 near glance skip — same
must_replace(
    CONV,
    '''                cam_stock0 = answer_main_camera_availability(
                    current_message, title=title, description=description
                )
                if cam_stock0:
                    return {"text": f"{greeting_prefix}{cam_stock0}"}
''',
    '''                cam_stock0 = answer_main_camera_availability(
                    current_message, title=title, description=description
                )
                if cam_stock0:
                    return {
                        "text": f"{greeting_prefix}Секунду — гляну на складе.",
                        "after_send": [
                            {"type": "text", "content": cam_stock0},
                        ],
                    }
''',
    "cam_stock0_after_send",
)

prompt = PROMPT.read_text(encoding="utf-8")
old = """ВАЖНО — лот камеры: если клиент пишет в объявлении о продаже камеры («подскажите камера в наличии?») — СНАЧАЛА уточни: «Правильно ли я понимаю, что вас интересует оригинальная камера на iPhone …?» (модель из названия лота). После «да» — «Да, в наличии.» (кроме 18 Pro / 18 Pro Max).
"""
new = """ВАЖНО — лот камеры: если клиент пишет в объявлении о продаже камеры («подскажите камера в наличии?») — СНАЧАЛА уточни: «Правильно ли я понимаю, что вас интересует оригинальная камера на iPhone …?» (модель из названия лота). После «да» — «Да, в наличии.» (кроме 18 Pro / 18 Pro Max).
«не продали?» / «ещё в продаже?» на лоте ОСНОВНОЙ камеры (iPhone 11–17, в т.ч. 16e) — НЕ зови продавца и НЕ жди «+»: глянь на складе сам и сразу ответь «Да, в наличии.»
"""
if old in prompt:
    PROMPT.write_text(prompt.replace(old, new, 1), encoding="utf-8")
    print("OK prompt")
else:
    print("WARN prompt block not found exact")

print("DONE")
