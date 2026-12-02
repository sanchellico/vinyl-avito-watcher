#!/usr/bin/env python3
"""Distinguish lot «переклей или родной?» from service «занимаетесь переклейкой?».

Also: within 1 hour, do not resend near-identical long replies — answer in 4–5 words.
"""
from __future__ import annotations

from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"OK {label}")


FAQ_INSERT_AFTER = """def is_buy_part_not_glass(message: str) -> bool:
    return bool(BUY_PART_NOT_GLASS_RE.search(_t(message)))


def answer_avito_order_status("""

FAQ_INSERT = '''def is_buy_part_not_glass(message: str) -> bool:
    return bool(BUY_PART_NOT_GLASS_RE.search(_t(message)))


# --- Переклей: состояние ЛОТА vs услуга сервиса --------------------------------
# «Дисплей переклей или родной?» — про продаваемый модуль.
# «Занимаетесь переклейкой?» / «можно заменить стекло на моём дисплее?» — услуга.

_LOT_PEREKLEY_RE = re.compile(
    r"(?:переклей|переклеен)\\w*\\s+или\\s+(?:родн|снят|оригинал|донор)"
    r"|(?:родн|снят|оригинал|донор)\\w*\\s+или\\s+(?:переклей|переклеен)"
    r"|(?:это|данн\\w*|ваш\\w*|лот|модул\\w*|дисплей\\w*|экран\\w*|крышк\\w*|корпус\\w*)"
    r".{0,25}(?:переклей|переклеен)"
    r"|(?:переклей|переклеен)\\w*\\s*\\?"
    r"|не\\s+переклей|без\\s+переклей|не\\s+переклеен"
    r"|стекл\\w*\\s+родн|родн\\w*\\s+стекл"
    r"|был\\w*\\s+ли\\s+(?:переклей|замен\\w*\\s+стекл)"
    r"|подвергал\\w*.{0,20}переклей"
    r"|стекл\\w*\\s+(?:было\\s+)?замен"
    r"|замен\\w*\\s+ли\\s+стекл",
    re.IGNORECASE,
)

_PEREKLEY_SERVICE_RE = re.compile(
    r"занимает\\w*.{0,30}переклей"
    r"|делает\\w*.{0,30}переклей"
    r"|делаете\\s+переклей"
    r"|переклейк\\w*\\s+(?:заказать|сделать|выполн)"
    r"|заказать\\s+переклей"
    r"|сделать\\s+переклей"
    r"|можно\\s+ли\\s+(?:у\\s+вас\\s+)?"
    r"(?:заменить|переклеить|сделать)\\s+.{0,40}стекл"
    r"|замен\\w*\\s+отдельно\\s+стекл"
    r"|отдельно\\s+стекл\\w*.{0,20}замен"
    r"|на\\s+мо[её]м\\s+(?:дисплее|экране|модуле)"
    r"|на\\s+сво[её]м\\s+(?:дисплее|экране|модуле)"
    r"|у\\s+меня\\s+(?:дисплей|экран).{0,50}(?:переклей|стекл)"
    r"|(?:сколько|стоимост|стоит|цена|прайс).{0,30}переклей"
    r"|переклей.{0,30}(?:сколько|стоимост|стоит|цена|прайс)"
    r"|вариант\\w*.{0,30}переклейк\\w*\\s+стекл",
    re.IGNORECASE,
)

_LOT_CLARIFY_AFTER_SERVICE_RE = re.compile(
    r"я\\s+про\\s+(?:ваш\\w*\\s+)?(?:объявлен|лот|дисплей|экран|товар)"
    r"|про\\s+(?:это|ваш)\\s+(?:объявлен|лот|дисплей)"
    r"|не\\s+про\\s+услуг"
    r"|про\\s+продаж"
    r"|имел\\s+в\\s+виду\\s+(?:лот|объявлен|дисплей)",
    re.IGNORECASE,
)

_LISTING_GLASS_REPLACED_RE = re.compile(
    r"переклей|переклеен"
    r"|стекл\\w*\\s+(?:было\\s+)?замен"
    r"|замен\\w*\\s+(?:передн\\w*\\s+)?стекл"
    r"|стекло\\s+не\\s+родн"
    r"|не\\s+родн\\w*\\s+стекл"
    r"|восстановлен\\w*\\s+(?:дисплей|экран|модул)",
    re.IGNORECASE,
)

LOT_PEREKLEY_ORIGINAL = (
    "Всё как в описании: если там не сказано, что стекло меняли — оно родное. "
    "Дисплей заводской оригинал, снятый с устройства, с родным стеклом."
)

LOT_PEREKLEY_REPLACED = (
    "По описанию этого лота стекло меняли / модуль восстановленный — "
    "смотрите формулировку и фото в объявлении."
)

DUPLICATE_SHORT_REPLIES = (
    "Как писал выше.",
    "Уже ответил выше.",
    "См. ответ выше.",
    "Повторно то же самое.",
    "Ответ выше в чате.",
)


def is_perekley_service_question(message: str) -> bool:
    return bool(_PEREKLEY_SERVICE_RE.search(_t(message)))


def is_lot_perekley_question(message: str) -> bool:
    """Про состояние продаваемого лота (родное стекло / переклей), не услуга."""
    msg = _t(message)
    if not msg:
        return False
    if is_perekley_service_question(msg):
        return False
    return bool(_LOT_PEREKLEY_RE.search(msg))


def is_lot_perekley_clarification(message: str) -> bool:
    return bool(_LOT_CLARIFY_AFTER_SERVICE_RE.search(_t(message)))


def listing_glass_was_replaced(title: str = "", description: str = "") -> bool:
    blob = _strip_html(f"{title}\\n{description}")
    return bool(blob and _LISTING_GLASS_REPLACED_RE.search(blob))


def answer_lot_perekley_question(
    message: str,
    title: str = "",
    description: str = "",
    *,
    force: bool = False,
) -> Optional[str]:
    if not force and not is_lot_perekley_question(message):
        return None
    if listing_glass_was_replaced(title, description):
        return LOT_PEREKLEY_REPLACED
    return LOT_PEREKLEY_ORIGINAL


def pick_duplicate_short_reply(seed: str = "") -> str:
    if not DUPLICATE_SHORT_REPLIES:
        return "Как писал выше."
    idx = sum(ord(c) for c in (seed or "x")) % len(DUPLICATE_SHORT_REPLIES)
    return DUPLICATE_SHORT_REPLIES[idx]


def answer_avito_order_status('''

must_replace(FAQ, FAQ_INSERT_AFTER, FAQ_INSERT, "faq lot/service perekley helpers")


CONV_IMPORT_OLD = """    is_buy_part_not_glass,
    answer_battery_percent_question,"""

CONV_IMPORT_NEW = """    is_buy_part_not_glass,
    is_lot_perekley_question,
    is_lot_perekley_clarification,
    is_perekley_service_question,
    answer_lot_perekley_question,
    pick_duplicate_short_reply,
    answer_battery_percent_question,"""

must_replace(CONV, CONV_IMPORT_OLD, CONV_IMPORT_NEW, "conv imports")


HAS_FG_OLD = r'''def _has_front_glass_intent(text: str) -> bool:
    t = (text or "").lower()
    if re.search(REAR_GLASS_PATTERN, t):
        return False
    if _has_face_id_topic_for_exclusion(t):
        return False
    # «не переклей / снятый не переклей» — покупка модуля, не услуга
    if re.search(
        r"не\s+переклей|без\s+переклей|не\s+переклеен|снят\w*.{0,25}не\s+переклей",
        t,
    ):
        return False
    # Чужие цены «за переклей просят» без вопроса к нам — не старт услуги
    if re.search(r"за\s+переклей\w*\s+(?:просят|берут|стоят)", t) and not re.search(
        r"(?:у\s+вас|вы\s+(?:дела|занима)|сколько\s+у\s+вас).{0,20}переклей|"
        r"переклей.{0,20}(?:у\s+вас|сколько|стоит)",
        t,
    ):
        return False
    return any(re.search(p, t) for p in FRONT_GLASS_PATTERNS)'''

HAS_FG_NEW = r'''def _has_front_glass_intent(text: str) -> bool:
    t = (text or "").lower()
    if re.search(REAR_GLASS_PATTERN, t):
        return False
    if _has_face_id_topic_for_exclusion(t):
        return False
    # Состояние лота («переклей или родной?») — не прайс услуги
    if is_lot_perekley_question(t):
        return False
    # Явный интерес к услуге переклейки / замене стекла у клиента
    if is_perekley_service_question(t):
        return True
    # «не переклей / снятый не переклей» — покупка модуля, не услуга
    if re.search(
        r"не\s+переклей|без\s+переклей|не\s+переклеен|снят\w*.{0,25}не\s+переклей",
        t,
    ):
        return False
    # Чужие цены «за переклей просят» без вопроса к нам — не старт услуги
    if re.search(r"за\s+переклей\w*\s+(?:просят|берут|стоят)", t) and not re.search(
        r"(?:у\s+вас|вы\s+(?:дела|занима)|сколько\s+у\s+вас).{0,20}переклей|"
        r"переклей.{0,20}(?:у\s+вас|сколько|стоит)",
        t,
    ):
        return False
    # Голое «переклей» без сервисных маркеров — не услуга (часто про лот)
    if re.search(r"переклей", t) and not is_perekley_service_question(t):
        return any(
            re.search(p, t)
            for p in FRONT_GLASS_PATTERNS
            if "переклей" not in p
        )
    return any(re.search(p, t) for p in FRONT_GLASS_PATTERNS)'''

must_replace(CONV, HAS_FG_OLD, HAS_FG_NEW, "has_front_glass_intent")


FG_CONV_OLD = '''    recent = list(reversed(history or []))[:8]
    for msg in recent:
        if msg.get("role") != "user":
            continue
        content = msg.get("content") or ""
        if is_wrong_item_complaint(content) or is_buy_part_not_glass(content):
            continue
        if _has_front_glass_intent(content):
            return True
    return False'''

FG_CONV_NEW = '''    recent = list(reversed(history or []))[:8]
    for msg in recent:
        if msg.get("role") != "user":
            continue
        content = msg.get("content") or ""
        if is_wrong_item_complaint(content) or is_buy_part_not_glass(content):
            continue
        if is_lot_perekley_question(content):
            continue
        if _has_front_glass_intent(content):
            return True
    return False'''

must_replace(CONV, FG_CONV_OLD, FG_CONV_NEW, "front_glass_in_conversation")


TRY_FG_OLD = '''    async def _try_front_glass_response(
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

        bot_asked_model = bool(
            last_bot_msg
            and (
                "переклей" in last_bot_msg.lower()
                or "переднего стекла" in last_bot_msg.lower()
            )
            and any(re.search(p, last_bot_msg.lower()) for p in MODEL_ASK_PATTERNS)
        )
        price_question = bool(
            re.search(r"сколько|стоимост|стоит|цена|прайс|ориентир", msg_lower)
        )
        model_str = _resolve_iphone_model(
            msg_norm, title, history, self._normalize_query
        )

        if model_str and (
            front_glass_now
            or price_question
            or bot_asked_model
            or front_glass_context
        ):
            return await self._quote_front_glass_repair(model_str, greeting_prefix)

        if front_glass_now or price_question or front_glass_context:
            if _bot_already_explained_front_glass(history):
                return {
                    "text": f"{greeting_prefix}Подскажите модель iPhone — назову сумму точнее."
                }
            return {"text": _front_glass_intro_text(greeting_prefix, ask_model=True)}

        return None'''

TRY_FG_NEW = '''    async def _try_front_glass_response(
        self,
        current_message: str,
        msg_norm: str,
        msg_lower: str,
        history: Optional[List[Dict]],
        title: str,
        last_bot_msg: Optional[str],
        greeting_prefix: str,
        description: str = "",
    ) -> Optional[Dict[str, Any]]:
        if face_id_in_conversation(history, current_message):
            return None
        # Жалоба «не тот товар» — никогда не уводим в переклейку
        if is_wrong_item_complaint(current_message):
            return None
        # Состояние лота / уточнение «я про объявление» — не прайс услуги
        if is_lot_perekley_question(current_message) or (
            is_lot_perekley_clarification(current_message)
            and _bot_already_explained_front_glass(history)
        ):
            return None
        # Покупка модуля («не переклей» как фильтр товара) — не услуга
        if is_buy_part_not_glass(current_message) and not is_perekley_service_question(
            current_message
        ):
            return None

        front_glass_now = _has_front_glass_intent(current_message)
        front_glass_context = _front_glass_in_conversation(history, current_message)
        if not front_glass_now and not front_glass_context:
            return None

        bot_asked_model = bool(
            last_bot_msg
            and (
                "переклей" in last_bot_msg.lower()
                or "переднего стекла" in last_bot_msg.lower()
            )
            and any(re.search(p, last_bot_msg.lower()) for p in MODEL_ASK_PATTERNS)
        )
        price_question = bool(
            re.search(r"сколько|стоимост|стоит|цена|прайс|ориентир", msg_lower)
        )
        model_str = _resolve_iphone_model(
            msg_norm, title, history, self._normalize_query
        )
        already = _bot_already_explained_front_glass(history)

        # Уже давали полный ответ по услуге — не копируем его снова
        if already and not (bot_asked_model and model_str and front_glass_now):
            if front_glass_now and (
                price_question or is_perekley_service_question(current_message)
            ):
                return {
                    "text": f"{greeting_prefix}{pick_duplicate_short_reply(current_message)}"
                }
            if front_glass_context and not front_glass_now:
                return {
                    "text": f"{greeting_prefix}{pick_duplicate_short_reply(current_message)}"
                }

        if model_str and (
            front_glass_now
            or (price_question and front_glass_now)
            or bot_asked_model
        ):
            return await self._quote_front_glass_repair(model_str, greeting_prefix)

        if front_glass_now or (price_question and front_glass_now):
            if already:
                return {
                    "text": f"{greeting_prefix}Подскажите модель iPhone — назову сумму точнее."
                }
            return {"text": _front_glass_intro_text(greeting_prefix, ask_model=True)}

        return None'''

must_replace(CONV, TRY_FG_OLD, TRY_FG_NEW, "try_front_glass_response")


WIRE_OLD = '''        front_glass_reply = await self._try_front_glass_response(
            current_message,
            msg_norm,
            msg_lower,
            history,
            title,
            last_bot_msg,
            greeting_prefix,
        )
        if front_glass_reply:
            return front_glass_reply'''

WIRE_NEW = '''        # --- Переклей лота (родное стекло?) до прайса услуги переклейки ---
        lot_perekley = answer_lot_perekley_question(
            current_message, title=title, description=description
        )
        if not lot_perekley and is_lot_perekley_clarification(current_message):
            # «Я про объявление» после ошибочного прайса услуги
            if _bot_already_explained_front_glass(history) or any(
                is_lot_perekley_question(m.get("content") or "")
                for m in (history or [])
                if m.get("role") == "user"
            ):
                lot_perekley = answer_lot_perekley_question(
                    current_message,
                    title=title,
                    description=description,
                    force=True,
                )
        if lot_perekley:
            return {"text": f"{greeting_prefix}{lot_perekley}"}

        front_glass_reply = await self._try_front_glass_response(
            current_message,
            msg_norm,
            msg_lower,
            history,
            title,
            last_bot_msg,
            greeting_prefix,
            description=description,
        )
        if front_glass_reply:
            return front_glass_reply'''

must_replace(CONV, WIRE_OLD, WIRE_NEW, "wire lot perekley before front glass")


RECENT_OLD = '''    async def _get_recent_bot_texts(
        self, conversation_id: UUID, limit: int = 3
    ) -> List[str]:
        result = await self.session.execute(
            select(Message.content)
            .where(
                Message.conversation_id == conversation_id,
                Message.direction == "OUT",
                Message.sender_type == "BOT",
            )
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        return [text for text in result.scalars().all() if text]

    async def _ensure_unique_reply(
        self,
        text: str,
        recent_bot_texts: List[str],
        current_message: str,
    ) -> Optional[str]:
        if not text or not recent_bot_texts:
            return text
        if not _is_duplicate_of_recent(text, recent_bot_texts):
            return text

        previous = recent_bot_texts[0]
        logger.info(
            "duplicate_reply_detected",
            similarity=round(_reply_similarity(text, previous), 3),
        )

        for attempt, temperature in enumerate((0.7, 0.9), start=1):
            try:
                rephrase_prompt = (
                    "Клиент снова спрашивает по той же теме. Перефразируй ответ: "
                    "сохрани все факты, цифры и условия, но измени формулировки. "
                    "Не копируй дословно предыдущий ответ. Без приветствия, 2–5 предложений.\\n\\n"
                    f"Вопрос клиента: {current_message[:300]}\\n"
                    f"Предыдущий ответ бота: {previous[:700]}\\n"
                    f"Черновик (слишком похож): {text[:700]}"
                )
                response = await self.llm.chat(
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Ты помощник продавца запчастей для iPhone. "
                                "Пиши кратко, естественно, по-русски."
                            ),
                        },
                        {"role": "user", "content": rephrase_prompt},
                    ],
                    temperature=temperature,
                    max_tokens=300,
                )
                new_text = response["choices"][0]["message"].get("content", "").strip()
                new_text = sanitize_llm_output(new_text)
                new_text = _strip_leading_greeting(new_text)
                new_text = _strip_phone_numbers(new_text)
                if new_text and not _is_duplicate_of_recent(new_text, recent_bot_texts):
                    logger.info("reply_rephrased", attempt=attempt)
                    return new_text
                if new_text:
                    text = new_text
            except Exception as e:
                logger.warning("reply_rephrase_failed", attempt=attempt, error=str(e))

        fallback = _light_rephrase_fallback(text)
        if not _is_duplicate_of_recent(fallback, recent_bot_texts):
            logger.info("reply_rephrased", attempt="fallback")
            return fallback
        logger.info("skip_send_still_duplicate")
        return None

    async def _prepare_outgoing_text(
        self,
        conversation_id: UUID,
        text: str,
        current_message: str,
        *,
        on_duplicate: str = "rephrase",
    ) -> Optional[str]:
        if not (text or "").strip():
            return None
        recent = await self._get_recent_bot_texts(conversation_id, limit=3)
        if on_duplicate == "skip":
            if recent and _is_duplicate_of_recent(text, recent):
                logger.info(
                    "duplicate_reply_skip",
                    similarity=round(_reply_similarity(text, recent[0]), 3),
                )
                return None
            return text
        return await self._ensure_unique_reply(text, recent, current_message)'''

RECENT_NEW = '''    async def _get_recent_bot_texts(
        self, conversation_id: UUID, limit: int = 3, within_seconds: Optional[int] = None
    ) -> List[str]:
        result = await self.session.execute(
            select(Message.content, Message.created_at)
            .where(
                Message.conversation_id == conversation_id,
                Message.direction == "OUT",
                Message.sender_type == "BOT",
            )
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        rows = result.all()
        now = datetime.utcnow()
        out: List[str] = []
        for content, created_at in rows:
            if not content:
                continue
            if within_seconds is not None and created_at is not None:
                try:
                    age = (now - created_at.replace(tzinfo=None)).total_seconds()
                except Exception:
                    age = 0
                if age > within_seconds:
                    continue
            out.append(content)
        return out

    async def _ensure_unique_reply(
        self,
        text: str,
        recent_bot_texts: List[str],
        current_message: str,
    ) -> Optional[str]:
        if not text or not recent_bot_texts:
            return text
        if not _is_duplicate_of_recent(text, recent_bot_texts):
            return text

        previous = recent_bot_texts[0]
        logger.info(
            "duplicate_reply_detected",
            similarity=round(_reply_similarity(text, previous), 3),
        )
        # В течение часа не шлём ту же портянку — кратко 4–5 слов
        short = pick_duplicate_short_reply(current_message or text)
        logger.info("duplicate_reply_short_ack")
        return short

    async def _prepare_outgoing_text(
        self,
        conversation_id: UUID,
        text: str,
        current_message: str,
        *,
        on_duplicate: str = "rephrase",
    ) -> Optional[str]:
        if not (text or "").strip():
            return None
        # Антидубль: смотрим ответы бота за последний час
        recent = await self._get_recent_bot_texts(
            conversation_id, limit=6, within_seconds=3600
        )
        if on_duplicate == "skip":
            if recent and _is_duplicate_of_recent(text, recent):
                logger.info(
                    "duplicate_reply_skip",
                    similarity=round(_reply_similarity(text, recent[0]), 3),
                )
                return None
            return text
        return await self._ensure_unique_reply(text, recent, current_message)'''

must_replace(CONV, RECENT_OLD, RECENT_NEW, "duplicate within 1h → short reply")


PROMPT_OLD = """--- ЗАКАЗ ДИСПЛЕЯ ≠ ПЕРЕКЛЕЙКА ---
«Заказываю?», «хочу купить дисплей», «снятый не переклей» — клиент покупает модуль. НЕ отвечай прайсом переклейки стекла, даже если раньше в чате мелькало слово «переклей»."""

PROMPT_NEW = """--- ЗАКАЗ ДИСПЛЕЯ ≠ ПЕРЕКЛЕЙКА ---
«Заказываю?», «хочу купить дисплей», «снятый не переклей» — клиент покупает модуль. НЕ отвечай прайсом переклейки стекла, даже если раньше в чате мелькало слово «переклей».

--- ПЕРЕКЛЕЙ ЛОТА ≠ УСЛУГА ПЕРЕКЛЕЙКИ ---
«Дисплей переклей или родной?», «не переклей?», «стекло родное?» — вопрос про ЭТОТ лот в объявлении, НЕ про услугу и НЕ про цену переклейки.
Ответ: всё как в описании; если в описании не сказано, что стекло меняли — стекло родное; дисплей заводской оригинал, снятый с устройства, с родным стеклом. НЕ пиши 40%, срок 3–4 часа и «пришлите фото экрана».
Услугу описывай ТОЛЬКО на: «занимаетесь переклейкой?», «можно заменить стекло на моём дисплее?», «заказать переклейку стекла», «сколько стоит переклейка»."""

must_replace(PROMPT, PROMPT_OLD, PROMPT_NEW, "llm prompt lot vs service")

print("ALL PATCHES APPLIED")
