#!/usr/bin/env python3
"""Finish stock-confirm: not-found alerts + webhook + handler."""
from pathlib import Path

CONV = Path("/root/avito-bot/app/services/conversation_service.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found")
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"FAIL {label}: expected 1 match, got {n}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


must_replace(
    CONV,
    '''        await self.telegram.send_to_all_admins(
            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
            f"\\U0001F464 {client_name}\\n"
            f"\\U0001F4E6 {title or 'Не указан'}\\n"
            f"\\u2753 {current_message[:200]}\\n"
            f"\\U0001F50D Запрос: {query}\\n\\n"
            f"<code>reply:{avito_chat_id}</code>"
        )
        from app.api.webhook import _human_takeover''',
    '''        await self.telegram.send_to_all_admins(
            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
            f"\\U0001F464 {client_name}\\n"
            f"\\U0001F4E6 {title or 'Не указан'}\\n"
            f"\\u2753 {current_message[:200]}\\n"
            f"\\U0001F50D Запрос: {query}\\n\\n"
            f"Ответьте <b>+</b> — клиенту уйдёт подтверждение наличия "
            f"(доставка / самовывоз).\\n\\n"
            f"<code>reply:{avito_chat_id}</code>"
        )
        set_stock_confirm_pending(avito_chat_id, "not_found_catalog")
        from app.api.webhook import _human_takeover''',
    "not_found_with_query",
)

must_replace(
    CONV,
    '''                        await self.telegram.send_to_all_admins(
                            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                            f"\\U0001F464 {client_name}\\n"
                            f"\\U0001F4E6 {title or 'Не указан'}\\n"
                            f"\\u2753 {current_message[:200]}"
                            f"\\n\\n<code>reply:{avito_chat_id}</code>"
                        )
                        from app.api.webhook import _human_takeover
                        import time as _time
                        _human_takeover[avito_chat_id] = _time.time()
                        return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Direct product request with model''',
    '''                        await self.telegram.send_to_all_admins(
                            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                            f"\\U0001F464 {client_name}\\n"
                            f"\\U0001F4E6 {title or 'Не указан'}\\n"
                            f"\\u2753 {current_message[:200]}"
                            f"\\n\\nОтветьте <b>+</b> — клиенту уйдёт подтверждение наличия "
                            f"(доставка / самовывоз)."
                            f"\\n\\n<code>reply:{avito_chat_id}</code>"
                        )
                        set_stock_confirm_pending(avito_chat_id, "not_found_catalog")
                        from app.api.webhook import _human_takeover
                        import time as _time
                        _human_takeover[avito_chat_id] = _time.time()
                        return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Direct product request with model''',
    "not_found_clarification",
)

must_replace(
    CONV,
    '''                await self.telegram.send_to_all_admins(
                    f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\u2753 {current_message[:200]}"
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
                from app.api.webhook import _human_takeover
                import time as _time
                _human_takeover[avito_chat_id] = _time.time()
                return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Клиент хочет Почту России''',
    '''                await self.telegram.send_to_all_admins(
                    f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\u2753 {current_message[:200]}"
                    f"\\n\\nОтветьте <b>+</b> — клиенту уйдёт подтверждение наличия "
                    f"(доставка / самовывоз)."
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
                set_stock_confirm_pending(avito_chat_id, "not_found_catalog")
                from app.api.webhook import _human_takeover
                import time as _time
                _human_takeover[avito_chat_id] = _time.time()
                return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Клиент хочет Почту России''',
    "not_found_direct_product",
)

must_replace(
    WEBHOOK,
    '''                    # Свободный текст продавца — обычная пересылка, снимаем ожидание
                    clear_pending(avito_chat_id)
                    mark_approved(avito_chat_id)

                try:
                    from app.services.avito_service import AvitoService
                    avito = AvitoService()
                    await avito.send_message(avito_chat_id, text)
                    _activate_human_takeover(avito_chat_id)
                    await _persist_human_takeover(session, avito_chat_id)
                    await _send(f"✅ Отправлено клиенту в Авито")
                    logger.info("telegram_reply_to_avito", avito_chat_id=avito_chat_id, text=text[:100])
                except Exception as e:
                    await _send(f"❌ Не удалось отправить: {e}")
                    logger.error("telegram_reply_to_avito_failed", error=str(e))
                return {"status": "ok"}
''',
    '''                    # Свободный текст продавца — обычная пересылка, снимаем ожидание
                    clear_pending(avito_chat_id)
                    mark_approved(avito_chat_id)

                # --- Наличие: «+» на уведомлении → подтвердить клиенту ---
                try:
                    from app.services.office_invite_gate import is_confirm as _is_stock_ok
                    from app.services.faq_rules import (
                        is_stock_presence_alert,
                        get_stock_confirm_pending,
                        clear_stock_confirm_pending,
                        pick_stock_confirmed_reply,
                    )
                    _stock_pend = get_stock_confirm_pending(avito_chat_id)
                    _stock_alert = is_stock_presence_alert(reply_text)
                except Exception:
                    _is_stock_ok = None
                    _stock_pend = None
                    _stock_alert = False
                    pick_stock_confirmed_reply = None
                    clear_stock_confirm_pending = None

                if (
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

                try:
                    from app.services.avito_service import AvitoService
                    avito = AvitoService()
                    await avito.send_message(avito_chat_id, text)
                    _activate_human_takeover(avito_chat_id)
                    await _persist_human_takeover(session, avito_chat_id)
                    await _send(f"✅ Отправлено клиенту в Авито")
                    logger.info("telegram_reply_to_avito", avito_chat_id=avito_chat_id, text=text[:100])
                except Exception as e:
                    await _send(f"❌ Не удалось отправить: {e}")
                    logger.error("telegram_reply_to_avito_failed", error=str(e))
                return {"status": "ok"}
''',
    "webhook_stock_plus",
)

print("FINISH OK")
