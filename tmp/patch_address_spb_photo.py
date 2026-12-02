#!/usr/bin/env python3
"""Address ask: Avito rules + 50% profile map tip + «в СПб?» → on yes send address photo."""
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
    '''# Авито блокирует диалог ~на сутки, если продавец пишет адрес в чате.
# Адрес клиент видит только после оформления самовывоза в Авито.
ADDRESS_VIA_AVITO_PICKUP_REPLY = (
    "К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого "
    "блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите "
    "в Авито заказ на самовывоз — адрес откроется у вас в заказе."
)

# После ответа про адрес/самовывоз — программатор + фото (файл на диске)
PROGRAMMER_IMAGE_PATH = "/app/data/programmer_jcid.jpg"
PROGRAMMER_FOLLOWUP_TEXT = (
    "Кстати, вам подойдёт вот такой программатор — им переносят данные дисплея "
    "и прописывают True Tone:"
)

ADDRESS_ON_SITE_NO_CHAT_REPLY = (
    "В чате адрес и ориентиры подсказать не могу — Авито после этого блокирует диалог "
    "примерно на сутки. Если уже оформили самовывоз, смотрите адрес в заказе на Авито; "
    "если ещё нет — оформите самовывоз, и пункт выдачи станет виден там."
)


def answer_office_find_question(message: str) -> Optional[str]:
    if not is_client_on_site_signal(message):
        return None
    return ADDRESS_ON_SITE_NO_CHAT_REPLY


ADDRESS_DIRECTIONS_RE = re.compile(
    r"(?:какой|где).{0,15}(?:адрес|находит)|где\\s+вы\\s+наход|"
    r"как\\s+до\\s+вас|как\\s+добраться|как\\s+вас\\s+найти",
    re.IGNORECASE,
)


def answer_address_directions(message: str) -> Optional[str]:
    if not ADDRESS_DIRECTIONS_RE.search(_t(message)):
        return None
    return ADDRESS_VIA_AVITO_PICKUP_REPLY
''',
    '''# Авито блокирует диалог ~на сутки, если продавец пишет адрес в чате.
# Адрес клиент видит только после оформления самовывоза в Авито.
ADDRESS_VIA_AVITO_PICKUP_REPLY = (
    "К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого "
    "блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите "
    "в Авито заказ на самовывоз — адрес откроется у вас в заказе."
)

# После правил Авито — иногда подсказка про точку в профиле, затем вопрос про СПб.
ADDRESS_PROFILE_MAP_TIP = (
    "Примерный адрес можно посмотреть у меня в профиле — там есть точка на карте."
)

ADDRESS_SPB_ASK = "Вы находитесь в Санкт-Петербурге?"

ADDRESS_SPB_ASK_MARKER = "находитесь в санкт-петербурге"

ADDRESS_SPB_NO_REPLY = (
    "Если вы не в Петербурге — удобнее оформить самовывоз в Авито или доставку."
)

ADDRESS_SPB_PHOTO_HOLD = (
    "Секунду — пришлю ориентир по адресу."
)

ADDRESS_IMAGE_PATH = "/app/data/office_address.jpg"
ADDRESS_IMAGE_FOLLOWUP_TEXT = "Вот ориентир по адресу:"

# После ответа про адрес/самовывоз — программатор + фото (файл на диске)
PROGRAMMER_IMAGE_PATH = "/app/data/programmer_jcid.jpg"
PROGRAMMER_FOLLOWUP_TEXT = (
    "Кстати, вам подойдёт вот такой программатор — им переносят данные дисплея "
    "и прописывают True Tone:"
)

ADDRESS_ON_SITE_NO_CHAT_REPLY = (
    "В чате адрес и ориентиры подсказать не могу — Авито после этого блокирует диалог "
    "примерно на сутки. Если уже оформили самовывоз, смотрите адрес в заказе на Авито; "
    "если ещё нет — оформите самовывоз, и пункт выдачи станет виден там."
)


def answer_office_find_question(message: str) -> Optional[str]:
    if not is_client_on_site_signal(message):
        return None
    return ADDRESS_ON_SITE_NO_CHAT_REPLY


ADDRESS_DIRECTIONS_RE = re.compile(
    r"(?:какой|где).{0,15}(?:адрес|находит)|где\\s+вы\\s+наход|"
    r"как\\s+до\\s+вас|как\\s+добраться|как\\s+вас\\s+найти",
    re.IGNORECASE,
)

_ADDRESS_SPB_YES_RE = re.compile(
    r"^(?:да+|ага|угу|конечно|верно|именно|ок|хорошо|давайте)[.!]?$"
    r"|\\bда\\b|в\\s+питер|в\\s+спб|в\\s+петербург|в\\s+санкт|"
    r"\\bпитер\\b|\\bспб\\b|петербург|санкт.?петербург|"
    r"находясь\\s+в\\s+(?:питер|спб|петербург)|"
    r"я\\s+в\\s+(?:питер|спб|петербург|санкт)",
    re.IGNORECASE,
)

_ADDRESS_SPB_NO_RE = re.compile(
    r"^(?:нет|неа|не)[.!]?$|"
    r"не\\s+в\\s+(?:питер|спб|петербург|санкт)|"
    r"из\\s+другого\\s+город|другой\\s+город|"
    r"\\bмоскв|\\bновосиб|\\bекатерин|\\bказан|\\bкраснодар|"
    r"не\\s+петербург|не\\s+в\\s+спб|живу\\s+не\\s+в",
    re.IGNORECASE,
)


def build_address_directions_reply(
    *,
    include_profile_tip: Optional[bool] = None,
) -> str:
    """Правила Авито + (50%) точка в профиле + вопрос «вы в СПб?»."""
    parts = [ADDRESS_VIA_AVITO_PICKUP_REPLY]
    if include_profile_tip is None:
        include_profile_tip = random.random() < 0.5
    if include_profile_tip:
        parts.append(ADDRESS_PROFILE_MAP_TIP)
    parts.append(ADDRESS_SPB_ASK)
    return " ".join(parts)


def answer_address_directions(message: str) -> Optional[str]:
    if not ADDRESS_DIRECTIONS_RE.search(_t(message)):
        return None
    return build_address_directions_reply()


def _last_bot_asked_address_spb(
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    for msg in reversed(history or []):
        if msg.get("role") != "assistant":
            continue
        return ADDRESS_SPB_ASK_MARKER in _t(msg.get("content") or "")
    return False


def answer_address_spb_followup(
    message: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """
    После «Вы находитесь в Санкт-Петербурге?».
    «__ADDRESS_PHOTO__» — прислать фото адреса; текст — отказ; None — не наш follow-up.
    """
    if not _last_bot_asked_address_spb(history):
        return None
    t = _t(message).strip()
    if not t or len(t) > 220:
        return None
    if _ADDRESS_SPB_NO_RE.search(t) and not _ADDRESS_SPB_YES_RE.search(t):
        return ADDRESS_SPB_NO_REPLY
    if _ADDRESS_SPB_YES_RE.search(t) or _SERIOUS_STOCK_SHORT_YES_RE.match(t):
        return "__ADDRESS_PHOTO__"
    if re.search(r"\\bда\\b|питер|спб|петербург", t) and not re.search(
        r"\\bнет\\b|не\\s+в\\s+|другой\\s+город", t
    ):
        return "__ADDRESS_PHOTO__"
    return None
''',
    "faq_address_spb_block",
)

# try_faq still uses bare constant — leave it; main path is answer_address_directions.
# But update the tuple to call builder would break static list. Keep constant as base;
# answer_address_directions is wired first in conversation_service.

# --- conversation_service imports ---
must_replace(
    CONV,
    '''    answer_address_directions,
''',
    '''    answer_address_directions,
    answer_address_spb_followup,
    ADDRESS_IMAGE_PATH,
    ADDRESS_IMAGE_FOLLOWUP_TEXT,
    ADDRESS_SPB_PHOTO_HOLD,
''',
    "conv_imports",
)

# Wire SPb follow-up BEFORE address ask (and early enough for short «да»)
must_replace(
    CONV,
    '''        # --- Адрес / как добраться ---
        address_answer = answer_address_directions(current_message)
        if address_answer:
            return await self._reply_office_invite(
                invite_text=address_answer,
                kind="address",
                current_message=current_message,
                client_name=client_name,
                title=title,
                avito_chat_id=avito_chat_id,
                greeting_prefix=greeting_prefix,
            )
''',
    '''        # --- Адрес: ответ «в СПб?» → фото адреса ---
        spb_follow = answer_address_spb_followup(current_message, history)
        if spb_follow == "__ADDRESS_PHOTO__":
            from pathlib import Path as _Path
            if _Path(ADDRESS_IMAGE_PATH).is_file():
                return {
                    "text": f"{greeting_prefix}{ADDRESS_IMAGE_FOLLOWUP_TEXT}",
                    "after_send": [
                        {"type": "image", "path": ADDRESS_IMAGE_PATH},
                    ],
                }
            await self.telegram.send_to_all_admins(
                f"\\U0001F4CD <b>Адрес — нужно фото</b>\\n\\n"
                f"Клиент подтвердил, что в СПб, а файла "
                f"<code>{ADDRESS_IMAGE_PATH}</code> нет.\\n\\n"
                f"\\U0001F464 {client_name}\\n"
                f"\\U0001F4E6 {title or 'Не указан'}\\n"
                f"\\U0001F4AC {(current_message or '')[:200]}"
                f"\\n\\n<code>reply:{avito_chat_id}</code>"
            )
            return {"text": f"{greeting_prefix}{ADDRESS_SPB_PHOTO_HOLD}"}
        if spb_follow:
            return {"text": f"{greeting_prefix}{spb_follow}"}

        # --- Адрес / как добраться ---
        address_answer = answer_address_directions(current_message)
        if address_answer:
            return await self._reply_office_invite(
                invite_text=address_answer,
                kind="address",
                current_message=current_message,
                client_name=client_name,
                title=title,
                avito_chat_id=avito_chat_id,
                greeting_prefix=greeting_prefix,
            )
''',
    "conv_wire_spb",
)

# --- llm_prompts ---
must_replace(
    PROMPT,
    '''Вопрос: Какой адрес? / Где вы находитесь? / Как вас найти? / Как добраться?

Ответ: К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите в Авито заказ на самовывоз — адрес откроется у вас в заказе.
''',
    '''Вопрос: Какой адрес? / Где вы находитесь? / Как вас найти? / Как добраться?

Ответ: К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите в Авито заказ на самовывоз — адрес откроется у вас в заказе.
Иногда (не всегда) добавь: «Примерный адрес можно посмотреть у меня в профиле — там есть точка на карте.»
Затем ВСЕГДА спроси: «Вы находитесь в Санкт-Петербурге?»
Если клиент подтвердил, что в СПб — пришли фото-ориентир адреса (это делает отдельное правило; НЕ пиши улицу/офис текстом).
Если не в СПб — предложи самовывоз через Авито или доставку, без адреса в чате.
''',
    "prompt_address",
)

print("DONE")
