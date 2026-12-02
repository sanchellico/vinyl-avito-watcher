#!/usr/bin/env python3
"""«+» in Telegram on warehouse-look / availability → confirm in stock + bot continues."""
from pathlib import Path
import py_compile

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


must_replace(
    FAQ,
    '''_STOCK_PRESENCE_ALERT_MARKERS = (
    "проверить наличие на складе",
    "товар не найден в каталоге",
    "наличие на складе",
    "stock_confirm",
)


def pick_stock_confirmed_reply() -> str:
    return random.choice(STOCK_CONFIRMED_VARIANTS)


def is_stock_presence_alert(reply_text: str) -> bool:
    t = (reply_text or "").lower()
    if not t:
        return False
    return any(m in t for m in _STOCK_PRESENCE_ALERT_MARKERS)
''',
    '''_STOCK_PRESENCE_ALERT_MARKERS = (
    "проверить наличие на складе",
    "товар не найден в каталоге",
    "наличие на складе",
    "stock_confirm",
    # обычные уведомления / текст бота «гляну и вернусь»
    "гляну на складе",
    "вернусь с ответом",
    "вернусь с вариантами",
    "чуть позже вернусь",
    "сейчас посмотрю",
    "ответьте +",
    "ответьте <b>+</b>",
)

_WAREHOUSE_LOOK_PROMISE_RE = re.compile(
    r"гляну\\s+на\\s+складе|"
    r"чуть\\s+позже\\s+верну|"
    r"вернус[ья]\\s+с\\s+(?:ответом|вариантами)|"
    r"сейчас\\s+посмотрю|"
    r"уточню\\s+и\\s+верну|"
    r"пока\\s+не\\s+готов\\s+ответить",
    re.IGNORECASE,
)


def is_warehouse_look_promise(text: str) -> bool:
    """Бот пообещал глянуть на складе / вернуться с ответом по наличию."""
    return bool(_WAREHOUSE_LOOK_PROMISE_RE.search(text or ""))


def pick_stock_confirmed_reply() -> str:
    return random.choice(STOCK_CONFIRMED_VARIANTS)


def is_stock_presence_alert(reply_text: str) -> bool:
    t = (reply_text or "").lower()
    if not t:
        return False
    if any(m in t for m in _STOCK_PRESENCE_ALERT_MARKERS):
        return True
    return is_warehouse_look_promise(t)
''',
    "faq_markers",
)


must_replace(
    CONV,
    '''    set_stock_confirm_pending,
''',
    '''    set_stock_confirm_pending,
    is_warehouse_look_promise,
''',
    "conv_import",
)


# Insert helper + arm call at end of _deliver_bot_reply
must_replace(
    CONV,
    '''        await self.avito.send_message(avito_chat_id, prepared)
        await self._save_message(
            conversation_id=conversation_id,
            sender_type="BOT",
            sender_id=None,
            direction="OUT",
            content=prepared,
            message_type="text",
        )
        return prepared

    async def _deliver_after_send(
        self,
        avito_chat_id: str,
        conversation_id: UUID,
        after_send: Optional[List[Dict[str, Any]]],
    ) -> None:
        """Optional follow-up messages (text / image) after the main reply."""
''',
    '''        await self.avito.send_message(avito_chat_id, prepared)
        await self._save_message(
            conversation_id=conversation_id,
            sender_type="BOT",
            sender_id=None,
            direction="OUT",
            content=prepared,
            message_type="text",
        )
        self._arm_stock_confirm_if_warehouse_promise(avito_chat_id, prepared)
        return prepared

    def _arm_stock_confirm_if_warehouse_promise(
        self, avito_chat_id: str, sent_text: str
    ) -> None:
        """Если бот сказал «гляну… вернусь» — «+» в Telegram подтвердит наличие."""
        if not avito_chat_id or not is_warehouse_look_promise(sent_text or ""):
            return
        set_stock_confirm_pending(avito_chat_id, "warehouse_look")
        logger.info(
            "stock_confirm_pending_armed",
            chat_id=avito_chat_id,
            preview=(sent_text or "")[:80],
        )

    async def _deliver_after_send(
        self,
        avito_chat_id: str,
        conversation_id: UUID,
        after_send: Optional[List[Dict[str, Any]]],
    ) -> None:
        """Optional follow-up messages (text / image) after the main reply."""
''',
    "deliver_arm",
)


# Arm also for after_send text steps
must_replace(
    CONV,
    '''                if kind == "text":
                    text = (step.get("content") or "").strip()
                    if not text:
                        continue
                    await asyncio.sleep(random.uniform(2.0, 4.0))
                    await self.avito.send_message(avito_chat_id, text)
                    await self._save_message(
                        conversation_id=conversation_id,
                        sender_type="BOT",
                        sender_id=None,
                        direction="OUT",
                        content=text,
                        message_type="text",
                    )
''',
    '''                if kind == "text":
                    text = (step.get("content") or "").strip()
                    if not text:
                        continue
                    await asyncio.sleep(random.uniform(2.0, 4.0))
                    await self.avito.send_message(avito_chat_id, text)
                    await self._save_message(
                        conversation_id=conversation_id,
                        sender_type="BOT",
                        sender_id=None,
                        direction="OUT",
                        content=text,
                        message_type="text",
                    )
                    self._arm_stock_confirm_if_warehouse_promise(avito_chat_id, text)
''',
    "after_send_arm",
)


must_replace(
    WEBHOOK,
    '''                if (
                    _is_stock_ok
                    and _is_stock_ok(text)
                    and (_stock_pend or _stock_alert)
                    and pick_stock_confirmed_reply
                ):
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        stock_msg = pick_stock_confirmed_reply()
                        await avito.send_message(avito_chat_id, stock_msg)
                        _register_bot_message(avito_chat_id, stock_msg)
                        if clear_stock_confirm_pending:
                            clear_stock_confirm_pending(avito_chat_id)
                        # Бот продолжает диалог — снимаем паузу takeover
                        await _clear_human_takeover(session, avito_chat_id)
                        await _send(
                            "✅ Наличие подтверждено клиенту "
                            "(Авито Доставка / самовывоз). Бот снова отвечает."
                        )
                        logger.info(
                            "stock_confirm_plus",
                            avito_chat_id=avito_chat_id,
                            preview=stock_msg[:80],
                        )
                    except Exception as e:
                        await _send(f"❌ Не удалось подтвердить наличие: {e}")
                        logger.error("stock_confirm_plus_failed", error=str(e))
                    return {"status": "ok"}
''',
    '''                if (
                    _is_stock_ok
                    and _is_stock_ok(text)
                    and (_stock_pend or _stock_alert)
                    and pick_stock_confirmed_reply
                ):
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        stock_msg = pick_stock_confirmed_reply()
                        await avito.send_message(avito_chat_id, stock_msg)
                        _register_bot_message(avito_chat_id, stock_msg)
                        if clear_stock_confirm_pending:
                            clear_stock_confirm_pending(avito_chat_id)
                        # Бот продолжает диалог — снимаем паузу takeover
                        await _clear_human_takeover(session, avito_chat_id)
                        cont = await _handle_bot_wake(session, avito_chat_id)
                        if cont and cont.get("text"):
                            _register_bot_message(avito_chat_id, cont["text"])
                            await _send(
                                "✅ Наличие подтверждено клиенту. "
                                "Бот продолжил беседу."
                            )
                        else:
                            await _send(
                                "✅ Наличие подтверждено клиенту "
                                "(Авито Доставка / самовывоз). Бот снова отвечает."
                            )
                        logger.info(
                            "stock_confirm_plus",
                            avito_chat_id=avito_chat_id,
                            preview=stock_msg[:80],
                            continued=bool(cont and cont.get("text")),
                        )
                    except Exception as e:
                        await _send(f"❌ Не удалось подтвердить наличие: {e}")
                        logger.error("stock_confirm_plus_failed", error=str(e))
                    return {"status": "ok"}
''',
    "webhook_plus_continue",
)

for p in (FAQ, CONV, WEBHOOK):
    py_compile.compile(str(p), doraise=True)
    print(f"COMPILE_OK {p.name}")
