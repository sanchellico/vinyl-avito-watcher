#!/usr/bin/env python3
"""1) Telegram/Avito cue ending with … → bot continues with seller context.
2) Housing+display same visit → one labor 3000₽ + both parts.
"""
from pathlib import Path
import py_compile

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# --- webhook: continue cue ending with … ---
must_replace(
    WEBHOOK,
    '''def _is_wake_trigger(content: str) -> bool:
    """Operator sends ".." or "…" in Avito to re-enable the bot for this chat."""
    text = (content or "").strip()
    if not text:
        return False
    if text in ("..", "…", "...", "...."):
        return True
    if re.match(r"^[\\.…]{2,}$", text):
        return True
    return text.startswith("..") or text.startswith("…")
''',
    '''def _is_wake_trigger(content: str) -> bool:
    """Operator sends ".." or "…" in Avito to re-enable the bot for this chat."""
    text = (content or "").strip()
    if not text:
        return False
    if text in ("..", "…", "...", "...."):
        return True
    if re.match(r"^[\\.…]{2,}$", text):
        return True
    return text.startswith("..") or text.startswith("…")


def _is_seller_continue_cue(content: str) -> bool:
    """Фраза/слово продавца, в конце «…» — бот продолжает диалог с этим контекстом.

    Пример: «Сможем…», «работа одна 3000 плюс обе детали…».
    Голые точки («..» / «…») — обычный wake, не сюда.
    """
    text = (content or "").strip()
    if not text:
        return False
    if text in ("..", "…", "...", "....") or re.match(r"^[\\.…]{2,}$", text):
        return False
    if not (
        text.endswith("…")
        or text.endswith("...")
        or text.endswith("….")
        or re.search(r"\\.{2,}\\s*$", text)
    ):
        return False
    core = re.sub(r"[.\\s…]+$", "", text).strip()
    return len(core) >= 1


def _strip_continue_ellipsis(content: str) -> str:
    text = (content or "").strip()
    text = re.sub(r"[.……]{2,}\\s*$", "", text).strip()
    text = re.sub(r"…\\s*$", "", text).strip()
    return text
''',
    "webhook_continue_helpers",
)


# Avito outgoing: continue cue before generic human takeover
must_replace(
    WEBHOOK,
    '''        if _is_wake_trigger(content or ""):
            result = await _handle_bot_wake(session, chat_id)
            if result and result.get("text"):
                _register_bot_message(chat_id, result["text"])
            elif result:
                logger.info(
                    "bot_wake_no_reply",
                    chat_id=chat_id,
                    reason=result.get("reason") or result.get("skipped"),
                )
            return {"status": "ok", "note": "bot wake trigger", "result": result}
        if _is_permanent_mute_trigger(content or ""):
''',
    '''        if _is_wake_trigger(content or ""):
            result = await _handle_bot_wake(session, chat_id)
            if result and result.get("text"):
                _register_bot_message(chat_id, result["text"])
            elif result:
                logger.info(
                    "bot_wake_no_reply",
                    chat_id=chat_id,
                    reason=result.get("reason") or result.get("skipped"),
                )
            return {"status": "ok", "note": "bot wake trigger", "result": result}
        # «Сможем…» / указание с «…» в конце — сохранить контекст и бот продолжает
        if _is_seller_continue_cue(content or "") and not _is_bot_message(
            chat_id, content or ""
        ):
            if not _should_process(chat_id, message_id):
                return {"status": "ok", "note": "continue cue dedup"}
            stripped = _strip_continue_ellipsis(content or "") or (content or "").strip()
            service = ConversationService(session)
            try:
                item_avito_id = int(item_id) if item_id else None
                client_avito_id = None
                try:
                    uid = int(user_id) if user_id else None
                    if uid and str(uid) != str(SELLER_AVITO_ID):
                        client_avito_id = uid
                except (TypeError, ValueError):
                    client_avito_id = None
                await service.save_human_outgoing(
                    avito_chat_id=chat_id,
                    content=stripped,
                    message_type=message_type,
                    avito_message_id=message_id or None,
                    item_avito_id=item_avito_id,
                    client_avito_id=client_avito_id,
                )
            finally:
                await service.close()
            result = await _handle_bot_wake(session, chat_id)
            if result and result.get("text"):
                _register_bot_message(chat_id, result["text"])
            logger.info(
                "seller_continue_cue",
                chat_id=chat_id,
                preview=stripped[:80],
                woke=bool(result and result.get("text")),
            )
            return {
                "status": "ok",
                "note": "seller continue cue",
                "result": result,
            }
        if _is_permanent_mute_trigger(content or ""):
''',
    "avito_continue_cue",
)


# Telegram reply: continue cue before plain forward
must_replace(
    WEBHOOK,
    '''                if _is_wake_trigger(text):
                    result = await _handle_bot_wake(session, avito_chat_id)
                    if result and result.get("text"):
                        _register_bot_message(avito_chat_id, result["text"])
                        await _send("▶️ Бот снова отвечает в этом чате (ответ отправлен)")
                    else:
                        await _send("▶️ Бот снова отвечает в этом чате")
                    return {"status": "ok"}

                if _is_permanent_mute_trigger(text):
''',
    '''                if _is_wake_trigger(text):
                    result = await _handle_bot_wake(session, avito_chat_id)
                    if result and result.get("text"):
                        _register_bot_message(avito_chat_id, result["text"])
                        await _send("▶️ Бот снова отвечает в этом чате (ответ отправлен)")
                    else:
                        await _send("▶️ Бот снова отвечает в этом чате")
                    return {"status": "ok"}

                # Указание с «…» в конце: клиенту без точек, бот продолжает с контекстом
                if _is_seller_continue_cue(text):
                    stripped = _strip_continue_ellipsis(text) or text.strip()
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        if stripped:
                            await avito.send_message(avito_chat_id, stripped)
                            # История подтянется исходящим webhook; на всякий случай wake сразу
                        result = await _handle_bot_wake(session, avito_chat_id)
                        if result and result.get("text"):
                            _register_bot_message(avito_chat_id, result["text"])
                            await _send(
                                "▶️ Указание учтено, бот продолжил диалог "
                                f"(клиенту: «{stripped[:60]}»)"
                            )
                        else:
                            await _send(
                                "▶️ Указание отправлено, бот снова отвечает в этом чате"
                            )
                        logger.info(
                            "telegram_continue_cue",
                            avito_chat_id=avito_chat_id,
                            preview=stripped[:80],
                        )
                    except Exception as e:
                        await _send(f"❌ Не удалось обработать указание: {e}")
                        logger.error("telegram_continue_cue_failed", error=str(e))
                    return {"status": "ok"}

                if _is_permanent_mute_trigger(text):
''',
    "tg_continue_cue",
)


# Help text mention
must_replace(
    WEBHOOK,
    '                "В Авито-чате: <code>_</code> — бот молчит навсегда; <code>..</code> — снова отвечает\\n"\n',
    (
        '                "В Авито-чате: <code>_</code> — бот молчит навсегда; <code>..</code> — снова отвечает\\n"\n'
        '                "Фраза с <code>…</code> в конце (reply в Telegram или в чат) — '
        'указание боту продолжить за вас\\n"\n'
    ),
    "help_text",
)


# Prevent Avito echo of TG continue-forward from re-locking takeover
must_replace(
    WEBHOOK,
    '''def _strip_continue_ellipsis(content: str) -> str:
    text = (content or "").strip()
    text = re.sub(r"[.……]{2,}\\s*$", "", text).strip()
    text = re.sub(r"…\\s*$", "", text).strip()
    return text
''',
    '''def _strip_continue_ellipsis(content: str) -> str:
    text = (content or "").strip()
    text = re.sub(r"[.……]{2,}\\s*$", "", text).strip()
    text = re.sub(r"…\\s*$", "", text).strip()
    return text


# chat_id -> (stripped_text, ts) — исходящий echo после TG-указания с «…»
_recent_continue_forwards: dict = {}
_CONTINUE_FORWARD_TTL = 90.0


def _note_continue_forward(chat_id: str, text: str) -> None:
    _recent_continue_forwards[chat_id] = ((text or "").strip(), time.time())


def _is_recent_continue_forward(chat_id: str, content: str) -> bool:
    prev = _recent_continue_forwards.get(chat_id)
    if not prev:
        return False
    text, ts = prev
    if time.time() - ts > _CONTINUE_FORWARD_TTL:
        return False
    return text == (content or "").strip()
''',
    "continue_forward_cache",
)

must_replace(
    WEBHOOK,
                '''                if _is_seller_continue_cue(text):
                    stripped = _strip_continue_ellipsis(text) or text.strip()
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        if stripped:
                            await avito.send_message(avito_chat_id, stripped)
                            # История подтянется исходящим webhook; на всякий случай wake сразу
                        result = await _handle_bot_wake(session, avito_chat_id)
                        if result and result.get("text"):
                            _register_bot_message(avito_chat_id, result["text"])
                            await _send(
                                "▶️ Указание учтено, бот продолжил диалог "
                                f"(клиенту: «{stripped[:60]}»)"
                            )
                        else:
                            await _send(
                                "▶️ Указание отправлено, бот снова отвечает в этом чате"
                            )
                        logger.info(
                            "telegram_continue_cue",
                            avito_chat_id=avito_chat_id,
                            preview=stripped[:80],
                        )
                    except Exception as e:
                        await _send(f"❌ Не удалось обработать указание: {e}")
                        logger.error("telegram_continue_cue_failed", error=str(e))
                    return {"status": "ok"}
''',
                '''                if _is_seller_continue_cue(text):
                    stripped = _strip_continue_ellipsis(text) or text.strip()
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        if stripped:
                            _note_continue_forward(avito_chat_id, stripped)
                            await avito.send_message(avito_chat_id, stripped)
                        result = await _handle_bot_wake(session, avito_chat_id)
                        if result and result.get("text"):
                            _register_bot_message(avito_chat_id, result["text"])
                            await _send(
                                "▶️ Указание учтено, бот продолжил диалог "
                                f"(клиенту: «{stripped[:60]}»)"
                            )
                        else:
                            await _send(
                                "▶️ Указание отправлено, бот снова отвечает в этом чате"
                            )
                        logger.info(
                            "telegram_continue_cue",
                            avito_chat_id=avito_chat_id,
                            preview=stripped[:80],
                        )
                    except Exception as e:
                        await _send(f"❌ Не удалось обработать указание: {e}")
                        logger.error("telegram_continue_cue_failed", error=str(e))
                    return {"status": "ok"}
''',
                "tg_note_forward",
)

# After continue-cue block on Avito out, also skip takeover for echo of TG forward
must_replace(
    WEBHOOK,
    '''            return {
                "status": "ok",
                "note": "seller continue cue",
                "result": result,
            }
        if _is_permanent_mute_trigger(content or ""):
''',
    '''            return {
                "status": "ok",
                "note": "seller continue cue",
                "result": result,
            }
        # Echo после TG-указания с «…» (уже без точек) — не запирать takeover снова
        if _is_recent_continue_forward(chat_id, content or ""):
            await _clear_human_takeover(session, chat_id)
            logger.info(
                "continue_forward_echo_skip_takeover",
                chat_id=chat_id,
                preview=(content or "")[:60],
            )
            return {"status": "ok", "note": "continue forward echo"}
        if _is_permanent_mute_trigger(content or ""):
''',
    "avito_echo_skip",
)


# --- faq_rules: multi-part one labor ---
must_replace(
    FAQ,
    '''def answer_install_total_followup(
    *,
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """«Получается 26600 на круг?» / торг по установке — без «доставка финальная»."""
    msg = _t(message)
    if not is_install_service_context(message, title, history):
        return None

    # Распродажа Авито: клиент поправляет итог на неровную/скидочную сумму
    sale = answer_avito_sale_price_correction(message, history, title=title)
    if sale:
        return sale
''',
    '''def _history_blob_user(
    history: Optional[List[Dict[str, Any]]] = None,
    message: str = "",
) -> str:
    parts = [_t(message or "")]
    for m in history or []:
        if m.get("role") == "user":
            parts.append(_t(m.get("content") or ""))
    return " ".join(parts)


def wants_housing_and_display_install(
    message: str = "",
    title: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> bool:
    """Клиент ставит корпус и дисплей за один визит — работа одна, не 2×3000."""
    blob = _history_blob_user(history, message)
    title_l = _t(title or "")
    has_display = bool(re.search(r"дисплей|экран", blob))
    has_housing = bool(
        re.search(r"корпус", blob)
        or re.search(r"корпус", title_l)
    )
    if not (has_display and has_housing):
        return False
    # явный «оба / и то и то / ещё дисплей» или просто оба упоминания в смете
    if re.search(
        r"и\\s+(?:экран|дисплей)|и\\s+корпус|оба|заодно|"
        r"корпус\\s+и\\s+(?:экран|дисплей)|(?:экран|дисплей)\\s+и\\s+корпус|"
        r"ещ[её]\\s+(?:же\\s+)?(?:дисплей|экран)|вместе",
        blob,
    ):
        return True
    # оба фигурируют в переписке про установку
    return bool(
        re.search(r"установ|замен|поставить|работ", blob)
        and has_display
        and has_housing
    )


def _extract_named_part_prices_from_history(
    history: Optional[List[Dict[str, Any]]] = None,
    message: str = "",
) -> Dict[str, int]:
    """Достаёт цены корпуса/дисплея из реплик клиента и бота."""
    out: Dict[str, int] = {}
    texts = []
    for m in history or []:
        texts.append(_t(m.get("content") or ""))
    texts.append(_t(message or ""))
    blob = "\\n".join(texts)
    # «корпус , 5100» / «5100 корпус» / «дисплей за 5900»
    for kind, pat in (
        (
            "housing",
            r"(?:корпус\\w*.{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*корпус)",
        ),
        (
            "display",
            r"(?:дисплей\\w*|экран\\w*).{0,40}?(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?|"
            r"(\\d[\\d\\s]{2,6})\\s*(?:₽|руб)?\\s*(?:дисплей|экран)|"
            r"который\\s+за\\s+(\\d[\\d\\s]{2,6})",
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


def answer_housing_display_combo_install(
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """Корпус + дисплей за визит: одна работа 3000 ₽ + обе запчасти."""
    if not wants_housing_and_display_install(message, title, history):
        return None
    msg = _t(message)
    # Только когда спрашивают про деньги / итог / «и экран и корпус»
    if not (
        re.search(
            r"скольк|итого|получается|на\\s+круг|за\\s+\\d|₽|руб|"
            r"и\\s+(?:экран|дисплей)|корпус\\s+и|оба|работ|установ|постав",
            msg,
        )
        or INSTALL_TOTAL_CONFIRM_RE.search(msg)
        or BARGAIN_RE.search(msg)
    ):
        # «поставить можно?» при уже известном комбо — тоже кратко
        if not re.search(r"постав|установ|замен", msg):
            return None

    prices = _extract_named_part_prices_from_history(history, message)
    housing = prices.get("housing")
    display = prices.get("display")
    # цена корпуса из текущего лота, если не назвали
    if housing is None:
        if re.search(r"корпус", _t(title or "")):
            housing = _listing_part_price(price, title, description)
    labor = 3000
    if housing is not None and display is not None:
        total = housing + display + labor
        return (
            f"Если ставим корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} (не два раза), плюс обе запчасти: "
            f"корпус {_format_rub(housing)} + дисплей {_format_rub(display)} "
            f"+ работа {_format_rub(labor)} = {_format_rub(total)}. "
            f"{INSTALL_ON_SITE_FINAL_ASK}"
        )
    if housing is not None or display is not None:
        known = []
        if housing is not None:
            known.append(f"корпус {_format_rub(housing)}")
        if display is not None:
            known.append(f"дисплей {_format_rub(display)}")
        return (
            "Если ставим корпус и дисплей за один визит — работа одна, "
            f"{_format_rub(labor)} (не дважды), плюс стоимость обеих запчастей"
            + (f" ({', '.join(known)})" if known else "")
            + f". {INSTALL_ON_SITE_FINAL_ASK}"
        )
    return (
        "Если ставим корпус и дисплей за один визит — работа одна, "
        f"{_format_rub(labor)} (не оплачивается дважды), плюс стоимость "
        f"обеих запчастей. {INSTALL_ON_SITE_FINAL_ASK}"
    )


def answer_install_total_followup(
    *,
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
) -> Optional[str]:
    """«Получается 26600 на круг?» / торг по установке — без «доставка финальная»."""
    msg = _t(message)
    if not is_install_service_context(message, title, history):
        return None

    combo = answer_housing_display_combo_install(
        message, title, description, price, history
    )
    if combo and (
        wants_housing_and_display_install(message, title, history)
        and re.search(
            r"и\\s+(?:экран|дисплей)|корпус\\s+и|оба|ещ[её]\\s+(?:же\\s+)?(?:дисплей|экран)|"
            r"8100|12000|итого|получается|за\\s+\\d",
            msg,
        )
    ):
        return combo

    # Распродажа Авито: клиент поправляет итог на неровную/скидочную сумму
    sale = answer_avito_sale_price_correction(message, history, title=title)
    if sale:
        return sale
''',
    "faq_multipart",
)


# Wire combo into answer_install_pricing return path (multi note)
must_replace(
    FAQ,
    '''    return (
        f"Стоимость замены — 3000 ₽ плюс стоимость запчасти.{note}"
        " Если меняют несколько деталей сразу — скидка на работу."
    )
''',
    '''    if wants_housing_and_display_install(message, title, history):
        combo = answer_housing_display_combo_install(
            message, title, description, price, history
        )
        if combo:
            return combo
        return (
            f"Стоимость замены — 3000 ₽ плюс стоимость запчастей.{note}"
            " Если ставите корпус и дисплей за один визит — работа одна "
            "(3000 ₽), не дважды, плюс обе детали."
        )
    return (
        f"Стоимость замены — 3000 ₽ плюс стоимость запчасти.{note}"
        " Если меняют несколько деталей сразу — скидка на работу."
    )
''',
    "install_pricing_multipart",
)


# conversation_service: import + early wire
must_replace(
    CONV,
    '''    answer_install_total_followup,
''',
    '''    answer_install_total_followup,
    answer_housing_display_combo_install,
''',
    "conv_import_combo",
)

must_replace(
    CONV,
    '''            # --- Распродажа Авито: клиент поправляет цену бота ---
            sale_fix = answer_avito_sale_price_correction(
                current_message, history, title=title
            )
            if sale_fix:
                return {"text": f"{greeting_prefix}{sale_fix}"}
''',
    '''            combo_install = answer_housing_display_combo_install(
                current_message,
                title=title,
                description=description,
                price=price,
                history=history,
            )
            if combo_install:
                return {"text": f"{greeting_prefix}{combo_install}"}

            # --- Распродажа Авито: клиент поправляет цену бота ---
            sale_fix = answer_avito_sale_price_correction(
                current_message, history, title=title
            )
            if sale_fix:
                return {"text": f"{greeting_prefix}{sale_fix}"}
''',
    "conv_wire_combo",
)


# Strengthen wake prompt for continue cues
must_replace(
    CONV,
    '''        if wake_mode:
            seller_lines = [
                ln for ln in (history_role_lines or [])
                if ln.startswith("ПРОДАВЕЦ:")
            ][-8:]
            system_content += (
                "\\n\\nРЕЖИМ ПРОБУЖДЕНИЯ (продавец вызвал бота точками «....» в чате):\\n"
                "Ответь на вопрос клиента, опираясь на хронологию выше.\\n"
            )
''',
    '''        if wake_mode:
            seller_lines = [
                ln for ln in (history_role_lines or [])
                if ln.startswith("ПРОДАВЕЦ:")
            ][-8:]
            system_content += (
                "\\n\\nРЕЖИМ ПРОБУЖДЕНИЯ (продавец вызвал бота «..» / фразой с «…» в конце):\\n"
                "Ответь на вопрос клиента, опираясь на хронологию выше.\\n"
                "Если продавец написал короткое указание («Сможем», «да», цену, условие) — "
                "разверни его в нормальный ответ клиенту и продолжай диалог "
                "(наличие, запись, когда приехать), не противореча указанию.\\n"
            )
''',
    "wake_prompt",
)


# llm prompt
must_replace(
    PROMPT,
    '''НИКОГДА не предлагай скидку при самовывозе на стоимость замены/установки — это ремонт, не покупка запчасти.
''',
    '''НИКОГДА не предлагай скидку при самовывозе на стоимость замены/установки — это ремонт, не покупка запчасти.

--- КОРПУС + ДИСПЛЕЙ ЗА ОДИН ВИЗИТ ---
Если клиент ставит и корпус, и дисплей (экран) за один визит — работа ОДНА: 3000 ₽ (не 3000+3000).
Итого = цена корпуса + цена дисплея + 3000 ₽ работы. Не удваивай работу.
''',
    "prompt_multipart",
)

for p in (FAQ, CONV, WEBHOOK, PROMPT):
    py_compile.compile(str(p), doraise=True)
    print(f"COMPILE_OK {p.name}")
