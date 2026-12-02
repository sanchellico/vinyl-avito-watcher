#!/usr/bin/env python3
"""Wrong-item after delivery + stop sticky front-glass loops (15 Pro Max display chat)."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def _replace(path: Path, old: str, new: str, label: str) -> None:
    src = path.read_text(encoding="utf-8")
    if old not in src:
        raise SystemExit(f"{path.name}: not found: {label}")
    path.write_text(src.replace(old, new, 1), encoding="utf-8")
    print(f"OK {path.name}: {label}")


# --- faq_rules: wrong-item complaint ---
# Insert after ORDER_PACK_SHIP_BOT_RE block if present, else after ORDER_RECEIVED_RE area.
# Prefer appending near answer_avito_order_status imports aren't needed — add functions
# right before answer_avito_order_status.

_replace(
    FAQ,
    '''def answer_avito_order_status(
    message: str,
    history: Optional[List[Dict]] = None,
) -> Optional[str]:
    """Клиент сообщил об оплате / спрашивает про этап заказа — не путать с получением."""
''',
    '''# Жалоба: приехал не тот товар / отказ после получения (не путать с Face ID «отказал»).
WRONG_ITEM_COMPLAINT_RE = re.compile(
    r"\\bфиаско\\b|"
    r"не\\s+тот\\s+(?:дисплей|экран|товар|модул|акб|батаре|камер|корпус|шлейф)|"
    r"(?:дисплей|экран|товар|модул)\\s+не\\s+тот|"
    r"не\\s+от\\s+этой\\s+модели|"
    r"(?:дисплей|экран|товар)\\s+не\\s+от|"
    r"приш[её]л\\w*.{0,60}(?:не\\s+тот|не\\s+та|друг(?:ой|ая|ое)|не\\s+та\\s+модел)|"
    r"(?:не\\s+тот|не\\s+та|друг(?:ой|ая)).{0,40}приш[её]л|"
    r"(?:\\d{1,2}|eleven|twelve)\\s*про(?:\\s*max)?\\s+(?:дисплей|экран)\\s+приш|"
    r"(?:\\d{1,2})\\s*pro(?:\\s*max)?\\s+(?:дисплей|экран)\\s+приш|"
    r"отправил\\w*\\s+(?:не\\s+ту|не\\s+тот|не\\s+ту\\s+модел)|"
    r"ошибл\\w*.{0,40}(?:модел|товар|дисплей|экран)|"
    r"это\\s+отказ\\b|"
    r"хочу\\s+отказ|"
    r"отказываюсь|"
    r"верну\\s+(?:товар|дисплей|экран)|"
    r"оформить\\s+возврат|сделать\\s+возврат",
    re.IGNORECASE,
)

WRONG_ITEM_COMPLAINT_REPLY = (
    "Понял, похоже приехала не та деталь — извините, это серьёзно. "
    "Сейчас разберёмся и напишем, как исправить."
)


def is_wrong_item_complaint(message: str) -> bool:
    return bool(WRONG_ITEM_COMPLAINT_RE.search(_t(message)))


def answer_wrong_item_complaint(message: str) -> Optional[str]:
    if not is_wrong_item_complaint(message):
        return None
    return WRONG_ITEM_COMPLAINT_REPLY


# Покупка модуля / заказ — не услуга переклейки стекла.
BUY_PART_NOT_GLASS_RE = re.compile(
    r"заказываю|"
    r"хочу\\s+(?:его\\s+)?заказ|"
    r"хочу\\s+(?:его\\s+)?куп|"
    r"\\bкуплю\\b|"
    r"суть\\s+вопроса.{0,40}(?:куп|заказ)|"
    r"вчера\\s+общал|"
    r"дисплей\\s+заказыва|"
    r"заказать\\s+(?:хочу\\s+)?дисплей|"
    r"снят\\w*.{0,30}не\\s+переклей|"
    r"не\\s+переклей|"
    r"без\\s+переклей|"
    r"не\\s+переклеен",
    re.IGNORECASE,
)


def is_buy_part_not_glass(message: str) -> bool:
    return bool(BUY_PART_NOT_GLASS_RE.search(_t(message)))


def answer_avito_order_status(
    message: str,
    history: Optional[List[Dict]] = None,
) -> Optional[str]:
    """Клиент сообщил об оплате / спрашивает про этап заказа — не путать с получением."""
''',
    "wrong-item + buy-not-glass helpers",
)


# --- conversation_service: import + front glass guards + wire wrong item ---
_replace(
    CONV,
    '''from app.services.faq_rules import (
    answer_avito_order_status,
    sanitize_stale_shipping_after_receipt,
    answer_battery_percent_question,
''',
    '''from app.services.faq_rules import (
    answer_avito_order_status,
    sanitize_stale_shipping_after_receipt,
    answer_wrong_item_complaint,
    is_wrong_item_complaint,
    is_buy_part_not_glass,
    answer_battery_percent_question,
''',
    "import wrong-item helpers",
)

_replace(
    CONV,
    '''def _has_front_glass_intent(text: str) -> bool:
    t = (text or "").lower()
    if re.search(REAR_GLASS_PATTERN, t):
        return False
    if _has_face_id_topic_for_exclusion(t):
        return False
    return any(re.search(p, t) for p in FRONT_GLASS_PATTERNS)
''',
    '''def _has_front_glass_intent(text: str) -> bool:
    t = (text or "").lower()
    if re.search(REAR_GLASS_PATTERN, t):
        return False
    if _has_face_id_topic_for_exclusion(t):
        return False
    # «не переклей / снятый не переклей» — покупка модуля, не услуга
    if re.search(
        r"не\\s+переклей|без\\s+переклей|не\\s+переклеен|снят\\w*.{0,25}не\\s+переклей",
        t,
    ):
        return False
    # Чужие цены «за переклей просят» без вопроса к нам — не старт услуги
    if re.search(r"за\\s+переклей\\w*\\s+(?:просят|берут|стоят)", t) and not re.search(
        r"(?:у\\s+вас|вы\\s+(?:дела|занима)|сколько\\s+у\\s+вас).{0,20}переклей|"
        r"переклей.{0,20}(?:у\\s+вас|сколько|стоит)",
        t,
    ):
        return False
    return any(re.search(p, t) for p in FRONT_GLASS_PATTERNS)
''',
    "_has_front_glass_intent guards",
)

_replace(
    CONV,
    '''def _front_glass_in_conversation(history: Optional[List[Dict]], current_message: str) -> bool:
    if _has_front_glass_intent(current_message):
        return True
    for msg in reversed(history or []):
        content = msg.get("content") or ""
        if _has_front_glass_intent(content):
            return True
        if msg.get("role") == "assistant":
            t = content.lower()
            if "переклей" in t and "стекл" in t:
                return True
            if "40%" in t and "стекл" in t:
                return True
    return False
''',
    '''def _front_glass_in_conversation(history: Optional[List[Dict]], current_message: str) -> bool:
    """Активный интерес к переклейке — только по недавним USER-сообщениям.

    Не липнем на собственные ответы бота про переклейку и не тащим
    упоминание «переклей» с прошлой недели в новую тему (заказ / брак).
    """
    if is_wrong_item_complaint(current_message) or is_buy_part_not_glass(current_message):
        return False
    if _has_front_glass_intent(current_message):
        return True
    recent = list(reversed(history or []))[:8]
    for msg in recent:
        if msg.get("role") != "user":
            continue
        content = msg.get("content") or ""
        if is_wrong_item_complaint(content) or is_buy_part_not_glass(content):
            continue
        if _has_front_glass_intent(content):
            return True
    return False
''',
    "_front_glass_in_conversation no sticky bot",
)

_replace(
    CONV,
    '''    async def _try_front_glass_response(
        self,
        current_message: str,
        msg_norm: str,
        msg_lower: str,
        history: Optional[List[Dict]],
        title: str,
        last_bot_msg: Optional[str],
        greeting_prefix: str,
    ) -> Optional[Dict[str, Any]]:
        if face_id_in_conversation(history, current_message):
            return None

        front_glass_now = _has_front_glass_intent(current_message)
        front_glass_context = _front_glass_in_conversation(history, current_message)
        if not front_glass_now and not front_glass_context:
            return None
''',
    '''    async def _try_front_glass_response(
        self,
        current_message: str,
        msg_norm: str,
        msg_lower: str,
        history: Optional[List[Dict]],
        title: str,
        last_bot_msg: Optional[str],
        greeting_prefix: str,
    ) -> Optional[Dict[str, Any]]:
        if face_id_in_conversation(history, current_message):
            return None
        # Жалоба «не тот товар» / покупка модуля — никогда не уводим в переклейку
        if is_wrong_item_complaint(current_message) or is_buy_part_not_glass(
            current_message
        ):
            return None

        front_glass_now = _has_front_glass_intent(current_message)
        front_glass_context = _front_glass_in_conversation(history, current_message)
        if not front_glass_now and not front_glass_context:
            return None
''',
    "_try_front_glass early exits",
)

_replace(
    CONV,
    '''        on_site_reply = await self._try_on_site_repair_response(
            current_message,
            history,
            title,
            last_bot_msg,
            greeting_prefix,
            client_name,
            avito_chat_id,
        )
        if on_site_reply:
            return on_site_reply

        front_glass_reply = await self._try_front_glass_response(
''',
    '''        on_site_reply = await self._try_on_site_repair_response(
            current_message,
            history,
            title,
            last_bot_msg,
            greeting_prefix,
            client_name,
            avito_chat_id,
        )
        if on_site_reply:
            return on_site_reply

        # --- Не тот товар / отказ после получения (до переклейки!) ---
        wrong_item = answer_wrong_item_complaint(current_message)
        if wrong_item:
            await self.telegram.send_to_all_admins(
                f"\\U0001F6A8 <b>ВАЖНО — не тот товар / отказ после получения!</b>\\n\\n"
                f"\\U0001F464 {client_name}\\n"
                f"\\U0001F4E6 {title or 'Не указан'}\\n"
                f"\\U0001F4AC {current_message[:300]}"
                f"\\n\\n<code>reply:{avito_chat_id}</code>"
            )
            from app.api.webhook import (
                _activate_human_takeover,
                _persist_human_takeover,
            )
            _activate_human_takeover(avito_chat_id)
            await _persist_human_takeover(self.session, avito_chat_id)
            return {"text": f"{greeting_prefix}{wrong_item}"}

        front_glass_reply = await self._try_front_glass_response(
''',
    "wire wrong-item before front glass",
)

# Prompt backstop
src_p = PROMPT.read_text(encoding="utf-8")
marker = "--- ЛОГИКА ЗАКАЗОВ АВИТО С ДОСТАВКОЙ (этапы) ---"
if marker not in src_p:
    raise SystemExit("llm_prompts: order stage marker missing")
block = '''--- НЕ ТОТ ТОВАР / ОТКАЗ ПОСЛЕ ПОЛУЧЕНИЯ ---
Если клиент пишет «фиаско», «отказ», «пришёл 15 про вместо 15 Pro Max», «не тот дисплей», «дисплей не от этой модели» — это ЖАЛОБА на доставку, не переклейка стекла и не прайс услуги.
Ответ: извиниться, сказать что разберётесь и напишете как исправить. НЕ пиши про переклейку, 40%, артефакты и тач. Продавца уже зовут отдельно.

--- ЗАКАЗ ДИСПЛЕЯ ≠ ПЕРЕКЛЕЙКА ---
«Заказываю?», «хочу купить дисплей», «снятый не переклей» — клиент покупает модуль. НЕ отвечай прайсом переклейки стекла, даже если раньше в чате мелькало слово «переклей».

'''
if "--- НЕ ТОТ ТОВАР" not in src_p:
    PROMPT.write_text(src_p.replace(marker, block + marker, 1), encoding="utf-8")
    print("OK llm_prompts.py: wrong-item / buy≠glass")
else:
    print("SKIP llm_prompts.py: already present")

print("All patches applied.")
