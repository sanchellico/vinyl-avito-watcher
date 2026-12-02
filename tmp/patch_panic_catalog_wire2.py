#!/usr/bin/env python3
from pathlib import Path

CS = Path("/root/avito-bot/app/services/conversation_service.py")
WH = Path("/root/avito-bot/app/api/webhook.py")

cs = CS.read_text(encoding="utf-8")
start = cs.find("        # --- Модель после SMC без family ---")
end2 = cs.find("        # --- Почему перезагружается", start)
if start < 0 or end2 < 0:
    raise SystemExit(f"cs anchors {start} {end2}")

new_cs = r'''        # --- Модель после SMC без family ---
        if avito_chat_id:
            panic_model = answer_panic_model_followup(
                current_message, chat_id=avito_chat_id
            )
            if panic_model:
                try:
                    from app.services.panic_decoder import diagnosis_needs_model

                    if not diagnosis_needs_model(panic_model):
                        _cat = await self.build_panic_catalog_appendix(
                            panic_model,
                            model_hint=current_message,
                        )
                        if _cat:
                            panic_model = f"{panic_model}\n\n{_cat}"
                except Exception:
                    pass
                return {"text": f"{greeting_prefix}{panic_model}"}

        # --- Клиент вставил panic-лог текстом ---
        try:
            from app.services.panic_decoder import (
                looks_like_panic_text,
                decode_panic_text,
                diagnosis_for_avito,
                diagnosis_needs_model,
                extract_model_hint_from_text,
            )
            from app.services.faq_rules import set_avito_panic_pending_ocr

            if looks_like_panic_text(current_message):
                _hint = extract_model_hint_from_text(current_message)
                if not _hint:
                    for _m in reversed(history or []):
                        if _m.get("role") != "user":
                            continue
                        _hint = extract_model_hint_from_text(
                            _m.get("content") or ""
                        )
                        if _hint:
                            break
                _html = decode_panic_text(
                    current_message,
                    source="текст Avito",
                    model_hint=_hint,
                )
                _plain = diagnosis_for_avito(_html)
                if diagnosis_needs_model(_html) and avito_chat_id:
                    set_avito_panic_pending_ocr(avito_chat_id, current_message)
                else:
                    _cat = await self.build_panic_catalog_appendix(
                        _plain, model_hint=_hint
                    )
                    if _cat:
                        _plain = f"{_plain}\n\n{_cat}"
                return {
                    "text": f"{greeting_prefix}Глянул по логу:\n\n{_plain}"
                }
        except Exception:
            pass

        # --- После расшифровки: «сколько стоит?» → ссылки, без «сам/сервис» ---
        if is_panic_catalog_followup_ask(current_message, history):
            _diag = ""
            for _m in reversed(history or []):
                if _m.get("role") == "assistant" and is_panic_diagnosis_reply(
                    _m.get("content") or ""
                ):
                    _diag = _m.get("content") or ""
                    break
            if _diag:
                _cat = await self.build_panic_catalog_appendix(
                    _diag, model_hint=current_message
                )
                if _cat:
                    return {"text": f"{greeting_prefix}{_cat}"}
                return {
                    "text": (
                        f"{greeting_prefix}По этой детали сейчас в каталоге "
                        "пусто — наличие уточню отдельно."
                    )
                }

        # --- Уточнение после расшифровки panic: одна деталь ---
        panic_verdict = answer_panic_verdict_followup(
            current_message, history=history
        )
        if panic_verdict:
            return {"text": f"{greeting_prefix}{panic_verdict}"}

'''

CS.write_text(cs[:start] + new_cs + cs[end2:], encoding="utf-8")
print("OK cs wire")

wh = WH.read_text(encoding="utf-8")
wstart = wh.find("        plain = diagnosis_for_avito(html_reply)")
wend = wh.find('        return {"status": "ok", "note": "panic photo decoded", "text": client_text}')
if wstart < 0 or wend < 0:
    raise SystemExit(f"wh anchors {wstart} {wend}")
# include the return line
wend_line_end = wh.find("\n", wend)
if wend_line_end < 0:
    raise SystemExit("no eol")
wend = wend_line_end + 1

new_wh = r'''        plain = diagnosis_for_avito(html_reply)
        if diagnosis_needs_model(html_reply) and ocr_text:
            set_avito_panic_pending_ocr(chat_id, ocr_text)
        else:
            clear_avito_panic_pending_ocr(chat_id)
        client_text = "Глянул по скрину:\n\n" + plain
        if len(client_text) > 990:
            client_text = client_text[:989].rstrip() + "…"

        _register_bot_message(chat_id, client_text)
        await avito.send_message(chat_id, client_text)

        catalog_text = ""
        if not diagnosis_needs_model(html_reply):
            try:
                catalog_text = await service.build_panic_catalog_appendix(
                    plain, model_hint=model_hint or ""
                )
            except Exception as e:
                logger.warning("panic_catalog_appendix_failed", error=str(e))
            if catalog_text:
                import asyncio as _asyncio_cat
                await _asyncio_cat.sleep(1.2)
                if len(catalog_text) > 990:
                    catalog_text = catalog_text[:989].rstrip() + "…"
                _register_bot_message(chat_id, catalog_text)
                try:
                    await avito.send_message(chat_id, catalog_text)
                except Exception as e:
                    logger.warning("panic_catalog_send_failed", error=str(e))
                    catalog_text = ""

        try:
            result = await session.execute(
                select(Conversation).where(Conversation.avito_chat_id == chat_id)
            )
            conv_obj = result.scalar_one_or_none()
            if conv_obj:
                await service._save_message(
                    conversation_id=conv_obj.id,
                    sender_type="USER",
                    sender_id=None,
                    direction="IN",
                    content="[фото panic-full]",
                    message_type="image",
                    avito_message_id=message_id or None,
                )
                await service._save_message(
                    conversation_id=conv_obj.id,
                    sender_type="BOT",
                    sender_id=None,
                    direction="OUT",
                    content=client_text,
                    message_type="text",
                )
                if catalog_text:
                    await service._save_message(
                        conversation_id=conv_obj.id,
                        sender_type="BOT",
                        sender_id=None,
                        direction="OUT",
                        content=catalog_text,
                        message_type="text",
                    )
                await session.commit()
        except Exception as e:
            logger.warning("panic_photo_save_failed", error=str(e))

        clear_avito_panic_await(chat_id)
        await _clear_human_takeover(session, chat_id)
        logger.info("avito_panic_photo_done", chat_id=chat_id, bytes=len(raw))
        return {
            "status": "ok",
            "note": "panic photo decoded",
            "text": client_text,
            "catalog": catalog_text or None,
        }
'''

WH.write_text(wh[:wstart] + new_wh + wh[wend:], encoding="utf-8")
print("OK wh")
print("DONE")
