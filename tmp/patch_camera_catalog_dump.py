#!/usr/bin/env python3
"""Camera requests → catalog links (price+URL), not invented prices / bare «да»."""
from pathlib import Path

faq = Path("/root/avito-bot/app/services/faq_rules.py")
ft = faq.read_text(encoding="utf-8")

# --- Replace answer_camera_type_followup body to return __SEARCH_* ---
old_fu = '''def answer_camera_type_followup(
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
        if re.search(r"обе|любая|вс[её\\s]*равно|без\\s+разницы", t):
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

new_fu = '''def answer_camera_type_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """После «основная или фронтальная?» → «__SEARCH_MAIN__» / «__SEARCH_FRONT__»."""
    if not _last_bot_asked_camera_type(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 180:
        return None
    kind = message_names_camera_type(message)
    if not kind:
        if re.search(r"обе|любая|вс[её\\s]*равно|без\\s+разницы", t):
            return CAMERA_TYPE_CLARIFY_REPLY
        return None
    return "__SEARCH_MAIN__" if kind == "main" else "__SEARCH_FRONT__"


# --- КАТАЛОГ КАМЕР: ССЫЛКИ ПО ЗАПРОСУ ---------------------------------------

CAMERA_CATALOG_INTRO = "Вот что есть по камерам:"

CAMERA_NEED_MODEL = (
    "Подскажите модель iPhone — пришлю ссылки на камеры из каталога."
)

CAMERA_NOT_FOUND = (
    "Сейчас в каталоге камер на эту модель не вижу. "
    "Запомнил запрос — если появится, напишу."
)

_CAMERA_PRICE_Q_RE = re.compile(
    r"скольк|стоимост|стоит|цена|поч[её]м|почем|руб",
    re.IGNORECASE,
)


def _camera_model_from_history(
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> Optional[str]:
    model = _camera_model_from_prior_user(history)
    if model:
        return model
    for m in reversed(history or []):
        if m.get("role") != "user":
            continue
        model = _extract_model_from_texts(m.get("content") or "")
        if model:
            return model
    return _extract_model_from_texts(title or "") or None


def _recent_user_camera_kind(
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    for m in reversed(history or []):
        if m.get("role") != "user":
            continue
        c = m.get("content") or ""
        if not (
            BARE_CAMERA_RE.search(_t(c))
            or FRONT_CAMERA_CTX_RE.search(_t(c))
            or REAR_MAIN_CAMERA_CTX_RE.search(_t(c))
        ):
            continue
        return message_names_camera_type(c) or "main"
    return None


def is_camera_catalog_request(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> bool:
    """Запрос камеры (наличие/нужна/цена) — отдать ссылки из каталога."""
    msg = _t(message)
    if not msg:
        return False
    if is_camera_diagnostic_question(message):
        return False
    # Комплектация корпуса на этом лоте
    if is_housing_listing(title, description) and "камер" in msg:
        if _models_match(message, title):
            return False
    price_follow = bool(_CAMERA_PRICE_Q_RE.search(msg)) and bool(
        _recent_user_camera_kind(history)
    )
    cam_in_msg = bool(
        BARE_CAMERA_RE.search(msg)
        or FRONT_CAMERA_CTX_RE.search(msg)
        or REAR_MAIN_CAMERA_CTX_RE.search(msg)
        or re.search(r"фронталк|селфи|truedepth", msg)
    )
    if not cam_in_msg and not price_follow:
        return False
    if cam_in_msg and not (
        _CAMERA_NEED_ASK_RE.search(msg)
        or _CAMERA_PRICE_Q_RE.search(msg)
        or AVAILABILITY_Q_RE.search(msg)
    ):
        # «камера новая задняя» без «нужна» — тоже запрос, если есть модель в истории
        if not (
            re.search(r"нужн|ищу|куп|подбер|есть|наличи", msg)
            or _extract_model_from_texts(message)
            or _camera_model_from_history(history, title)
        ):
            return False
    # Лот-камера про ЭТУ позицию — listing confirm / auto-yes
    if is_camera_part_listing(title) and cam_in_msg:
        msg_model = _extract_model_from_texts(message)
        if not msg_model or _models_match(message, title):
            if (
                AVAILABILITY_Q_RE.search(msg) or _SOLD_CHECK_RE.search(msg)
            ) and not price_follow:
                return False
    if price_follow:
        return True
    # Нужен тип (иначе clarify снаружи) или уже назван
    if message_names_camera_type(message):
        return True
    # Голое «камера на модель» — clarify, не каталог
    if needs_camera_type_clarify(message, title, description):
        return False
    return bool(_extract_model_from_texts(message) or _camera_model_from_history(history, title))


def camera_catalog_query(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    kind: Optional[str] = None,
) -> Optional[str]:
    """Строка поиска: «основная камера 13 pro max» / «фронтальная камера …»."""
    kind = kind or message_names_camera_type(message) or _recent_user_camera_kind(
        history
    )
    if not kind:
        kind = "main"
    model = _extract_model_from_texts(message or "") or _camera_model_from_history(
        history, title
    )
    if not model:
        return None
    pretty = re.sub(r"\\s+", " ", _normalize_model_text(model)).strip()
    if kind == "front":
        return f"фронтальная камера {pretty}"
    return f"основная камера {pretty}"


def format_camera_catalog_block(results: List[Dict[str, Any]]) -> str:
    lines = [CAMERA_CATALOG_INTRO]
    for sr in results[:8]:
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}\\n"
            f"{sr.get('url') or ''}"
        )
    return "\\n".join(lines).strip()


def filter_camera_catalog_results(
    results: List[Dict[str, Any]],
    kind: str = "main",
) -> List[Dict[str, Any]]:
    """Убрать стекло/не тот тип, если есть более точные лоты."""
    if not results:
        return []
    out = []
    for r in results:
        title = _t(r.get("title") or "")
        if re.search(r"стекл\\w*\\s+камер|линз", title):
            continue
        if kind == "main":
            if FRONT_CAMERA_CTX_RE.search(title) and not REAR_MAIN_CAMERA_CTX_RE.search(
                title
            ):
                continue
            if re.search(r"шлейф", title) and not REAR_MAIN_CAMERA_CTX_RE.search(title):
                continue
        if kind == "front":
            if REAR_MAIN_CAMERA_CTX_RE.search(title) and not FRONT_CAMERA_CTX_RE.search(
                title
            ):
                continue
        out.append(r)
    return out or list(results)[:4]
'''

# Fix escaping - I used double backslash in new_fu for the file write incorrectly.
# Write with real single backslashes for regex in the Python source on server.

new_fu = r'''def answer_camera_type_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """После «основная или фронтальная?» → «__SEARCH_MAIN__» / «__SEARCH_FRONT__»."""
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
    return "__SEARCH_MAIN__" if kind == "main" else "__SEARCH_FRONT__"


# --- КАТАЛОГ КАМЕР: ССЫЛКИ ПО ЗАПРОСУ ---------------------------------------

CAMERA_CATALOG_INTRO = "Вот что есть по камерам:"

CAMERA_NEED_MODEL = (
    "Подскажите модель iPhone — пришлю ссылки на камеры из каталога."
)

CAMERA_NOT_FOUND = (
    "Сейчас в каталоге камер на эту модель не вижу. "
    "Запомнил запрос — если появится, напишу."
)

_CAMERA_PRICE_Q_RE = re.compile(
    r"скольк|стоимост|стоит|цена|поч[её]м|почем|руб",
    re.IGNORECASE,
)


def _camera_model_from_history(
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
) -> Optional[str]:
    model = _camera_model_from_prior_user(history)
    if model:
        return model
    for m in reversed(history or []):
        if m.get("role") != "user":
            continue
        model = _extract_model_from_texts(m.get("content") or "")
        if model:
            return model
    return _extract_model_from_texts(title or "") or None


def _recent_user_camera_kind(
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    for m in reversed(history or []):
        if m.get("role") != "user":
            continue
        c = m.get("content") or ""
        if not (
            BARE_CAMERA_RE.search(_t(c))
            or FRONT_CAMERA_CTX_RE.search(_t(c))
            or REAR_MAIN_CAMERA_CTX_RE.search(_t(c))
        ):
            continue
        return message_names_camera_type(c) or "main"
    return None


def is_camera_catalog_request(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    description: str = "",
) -> bool:
    """Запрос камеры (наличие/нужна/цена) — отдать ссылки из каталога."""
    msg = _t(message)
    if not msg:
        return False
    if is_camera_diagnostic_question(message):
        return False
    if is_housing_listing(title, description) and "камер" in msg:
        if _models_match(message, title):
            return False
    price_follow = bool(_CAMERA_PRICE_Q_RE.search(msg)) and bool(
        _recent_user_camera_kind(history)
    )
    cam_in_msg = bool(
        BARE_CAMERA_RE.search(msg)
        or FRONT_CAMERA_CTX_RE.search(msg)
        or REAR_MAIN_CAMERA_CTX_RE.search(msg)
        or re.search(r"фронталк|селфи|truedepth", msg)
    )
    if not cam_in_msg and not price_follow:
        return False
    if cam_in_msg and not (
        _CAMERA_NEED_ASK_RE.search(msg)
        or _CAMERA_PRICE_Q_RE.search(msg)
        or AVAILABILITY_Q_RE.search(msg)
        or re.search(r"нужн|ищу|куп|подбер|новая|нов(ую|ая|ый)", msg)
    ):
        if not (
            _extract_model_from_texts(message)
            or _camera_model_from_history(history, title)
        ):
            return False
    if is_camera_part_listing(title) and cam_in_msg:
        msg_model = _extract_model_from_texts(message)
        if not msg_model or _models_match(message, title):
            if (
                AVAILABILITY_Q_RE.search(msg) or _SOLD_CHECK_RE.search(msg)
            ) and not price_follow:
                return False
    if price_follow:
        return True
    if message_names_camera_type(message):
        return True
    if needs_camera_type_clarify(message, title, description):
        return False
    return bool(
        _extract_model_from_texts(message)
        or _camera_model_from_history(history, title)
    )


def camera_catalog_query(
    message: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
    title: str = "",
    kind: Optional[str] = None,
) -> Optional[str]:
    """Строка поиска: «основная камера 13 pro max» / «фронтальная камера …»."""
    kind = kind or message_names_camera_type(message) or _recent_user_camera_kind(
        history
    )
    if not kind:
        kind = "main"
    model = _extract_model_from_texts(message or "") or _camera_model_from_history(
        history, title
    )
    if not model:
        return None
    pretty = re.sub(r"\s+", " ", _normalize_model_text(model)).strip()
    if kind == "front":
        return f"фронтальная камера {pretty}"
    return f"основная камера {pretty}"


def format_camera_catalog_block(results: List[Dict[str, Any]]) -> str:
    lines = [CAMERA_CATALOG_INTRO]
    for sr in results[:8]:
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}\n"
            f"{sr.get('url') or ''}"
        )
    return "\n".join(lines).strip()


def filter_camera_catalog_results(
    results: List[Dict[str, Any]],
    kind: str = "main",
) -> List[Dict[str, Any]]:
    """Убрать стекло/не тот тип, если есть более точные лоты."""
    if not results:
        return []
    out = []
    for r in results:
        title = _t(r.get("title") or "")
        if re.search(r"стекл\w*\s+камер|линз", title):
            continue
        if kind == "main":
            if FRONT_CAMERA_CTX_RE.search(title) and not REAR_MAIN_CAMERA_CTX_RE.search(
                title
            ):
                continue
            if re.search(r"шлейф", title) and not REAR_MAIN_CAMERA_CTX_RE.search(title):
                continue
        if kind == "front":
            if REAR_MAIN_CAMERA_CTX_RE.search(title) and not FRONT_CAMERA_CTX_RE.search(
                title
            ):
                continue
        out.append(r)
    return out or list(results)[:4]
'''

if "CAMERA_CATALOG_INTRO" not in ft:
    if "def answer_camera_type_followup(" not in ft:
        raise SystemExit("followup not found")
    # find and replace from def answer_camera_type_followup through end of that function
    start = ft.find("def answer_camera_type_followup(")
    # next section marker
    end = ft.find("# --- КАМЕРА НА ЛОТЕ:", start)
    if start < 0 or end < 0:
        raise SystemExit(f"bounds start={start} end={end}")
    ft = ft[:start] + new_fu + "\n\n" + ft[end:]
    print("OK faq catalog + followup")
else:
    print("SKIP faq catalog")

# Guard answer_main_camera_availability for catalog requests
guard = '''    if needs_camera_type_clarify(message, title, description):
        return None
'''
guard2 = '''    if needs_camera_type_clarify(message, title, description):
        return None
    # Запрос с моделью/типом — ссылки из каталога, не голое «да»
    if is_camera_catalog_request(message, title=title, description=description):
        return None
'''
# Note: is_camera_catalog_request without history may be weaker; still OK for typed+model in message
if "if is_camera_catalog_request(message, title=title, description=description):" not in ft:
    if guard not in ft:
        raise SystemExit("clarify guard not found in mca")
    ft = ft.replace(guard, guard2, 1)
    print("OK mca catalog guard")
else:
    print("SKIP mca guard")

faq.write_text(ft, encoding="utf-8")

# --- conversation_service ---
cs = Path("/root/avito-bot/app/services/conversation_service.py")
ct = cs.read_text(encoding="utf-8")

imp_old = """    answer_camera_type_clarify,
    answer_camera_type_followup,
    needs_camera_type_clarify,
"""
imp_new = """    answer_camera_type_clarify,
    answer_camera_type_followup,
    needs_camera_type_clarify,
    is_camera_catalog_request,
    camera_catalog_query,
    format_camera_catalog_block,
    filter_camera_catalog_results,
    CAMERA_NEED_MODEL,
    CAMERA_NOT_FOUND,
    message_names_camera_type,
"""
if "format_camera_catalog_block" not in ct:
    if imp_old not in ct:
        raise SystemExit("imports missing")
    ct = ct.replace(imp_old, imp_new, 1)
    print("OK imports")
else:
    print("SKIP imports")

flow_method = r'''
    async def _try_camera_catalog_flow(
        self,
        *,
        current_message: str,
        history,
        greeting_prefix: str,
        avito_chat_id: str,
        item_id=None,
        title: str = "",
        description: str = "",
    ):
        """Камера по запросу → уточнение типа при необходимости → ссылки из каталога."""

        async def _dump(kind: str):
            query = camera_catalog_query(
                current_message, history, title=title, kind=kind
            )
            if not query:
                return {"text": f"{greeting_prefix}{CAMERA_NEED_MODEL}"}
            search_results = await self.avito.search_items(
                query, limit=CATALOG_SEARCH_LIMIT
            )
            if item_id:
                search_results = [
                    r
                    for r in (search_results or [])
                    if str(r.get("avito_item_id")) != str(item_id)
                ]
            search_results = filter_camera_catalog_results(
                search_results or [], kind=kind
            )
            if not search_results:
                self._remember_waitlist(
                    avito_chat_id, query, source="camera_miss"
                )
                return {"text": f"{greeting_prefix}{CAMERA_NOT_FOUND}"}
            block = format_camera_catalog_block(search_results)
            text = f"{greeting_prefix}{block}"
            if len(text) > 980:
                text = text[:960].rsplit("\n", 1)[0] + "\n…"
            return {"text": text}

        follow = answer_camera_type_followup(
            current_message,
            history,
            title=title,
            description=description,
        )
        if follow == "__SEARCH_MAIN__":
            return await _dump("main")
        if follow == "__SEARCH_FRONT__":
            return await _dump("front")
        if follow:
            return {"text": f"{greeting_prefix}{follow}"}

        cam_type_q = answer_camera_type_clarify(
            current_message, title=title, description=description
        )
        if cam_type_q:
            return {"text": f"{greeting_prefix}{cam_type_q}"}

        if not is_camera_catalog_request(
            current_message, history, title, description
        ):
            return None

        kind = message_names_camera_type(current_message) or "main"
        # цена «сколько стоит» после разговора о камере
        from app.services.faq_rules import _recent_user_camera_kind

        if not message_names_camera_type(current_message):
            kind = _recent_user_camera_kind(history) or kind
        return await _dump(kind)


'''

if "_try_camera_catalog_flow" not in ct:
    needle = "    def _try_camera_listing_confirm_flow("
    if needle not in ct:
        raise SystemExit("listing confirm method not found")
    ct = ct.replace(needle, flow_method + needle, 1)
    print("OK method")
else:
    print("SKIP method")

old_inline = '''        # --- Камера без типа: «основная или фронтальная?» ---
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

        # --- Камера на лоте: уточнение «оригинал на модель?» → да в наличии ---
        cam_confirm = self._try_camera_listing_confirm_flow(
'''

new_inline = '''        # --- Камера: тип? → ссылки из каталога ---
        cam_cat = await self._try_camera_catalog_flow(
            current_message=current_message,
            history=history,
            greeting_prefix=greeting_prefix,
            avito_chat_id=avito_chat_id,
            item_id=item_id,
            title=title,
            description=description,
        )
        if cam_cat:
            return cam_cat

        # --- Камера на лоте: уточнение «оригинал на модель?» → да в наличии ---
        cam_confirm = self._try_camera_listing_confirm_flow(
'''

if "_try_camera_catalog_flow(" in ct and "cam_cat = await" in ct:
    print("SKIP wire")
elif old_inline not in ct:
    raise SystemExit("inline block not found")
else:
    ct = ct.replace(old_inline, new_inline, 1)
    print("OK wire")

# early avail: skip glance for catalog camera
old_e = '''                or needs_camera_type_clarify(
                    current_message, title, description
                )
'''
new_e = '''                or needs_camera_type_clarify(
                    current_message, title, description
                )
                or is_camera_catalog_request(
                    current_message, history, title, description
                )
'''
if "is_camera_catalog_request(\n                    current_message, history, title, description\n                )" not in ct:
    if old_e in ct:
        ct = ct.replace(old_e, new_e, 1)
        print("OK early")
    else:
        print("WARN early")
else:
    print("SKIP early")

cs.write_text(ct, encoding="utf-8")

# llm prompt backstop
lp = Path("/root/avito-bot/app/services/llm_prompts.py")
lt = lp.read_text(encoding="utf-8")
section = """
--- КАМЕРА: ЦЕНА И ССЫЛКИ ---
Если клиент спрашивает камеру (основная/задняя/фронтальная) на модель или «сколько стоит» после такого запроса — НЕ выдумывай цену.
Нужны ссылки из каталога объявлений (их подставляет система). Если ссылок в контексте нет — скажи, что уточнишь наличие и цену по каталогу, без цифр «от себя».
"""
if "КАМЕРА: ЦЕНА И ССЫЛКИ" not in lt:
    # insert after НАЛИЧИЕ КАМЕР if exists else at end of prompts-ish
    if "--- НАЛИЧИЕ КАМЕР ---" in lt:
        idx = lt.find("--- НАЛИЧИЕ КАМЕР ---")
        # after that section's next ---
        nxt = lt.find("\n--- ", idx + 5)
        if nxt > 0:
            lt = lt[:nxt] + "\n" + section + lt[nxt:]
        else:
            lt += "\n" + section
    else:
        lt += "\n" + section
    lp.write_text(lt, encoding="utf-8")
    print("OK prompt")
else:
    print("SKIP prompt")

print("DONE")
