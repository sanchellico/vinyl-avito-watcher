#!/usr/bin/env python3
"""After panic diagnosis — dump catalog links for the faulty part."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")
WH = Path("/root/avito-bot/app/api/webhook.py")
HELPERS = Path("/tmp/_panic_catalog_helpers.py")


def must(path: Path, old: str, new: str, label: str) -> None:
    t = path.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"FAIL {label}\n{old[:240]!r}")
    path.write_text(t.replace(old, new, 1), encoding="utf-8")
    print("OK", label)


helpers = HELPERS.read_text(encoding="utf-8").rstrip() + "\n"

anchor = """def should_suppress_stale_panic_ask(
    outgoing: str,
    recent_bot_texts: Optional[List[str]] = None,
) -> bool:
    # After typing delay: don't re-ask for screenshot if diagnosis already went out.
    if not is_panic_screenshot_ask(outgoing or ""):
        return False
    for prev in recent_bot_texts or []:
        if is_panic_diagnosis_reply(prev or ""):
            return True
    return False
"""

if "def extract_panic_diagnosis_model_part" not in FAQ.read_text(encoding="utf-8"):
    must(FAQ, anchor, anchor + "\n\n" + helpers, "faq helpers")
else:
    print("faq helpers already")

must(
    CS,
    "    should_suppress_stale_panic_ask,\n",
    "    should_suppress_stale_panic_ask,\n"
    "    extract_panic_diagnosis_model_part,\n"
    "    panic_part_to_catalog_query,\n"
    "    format_panic_catalog_block,\n"
    "    is_panic_catalog_followup_ask,\n"
    "    is_panic_diagnosis_reply,\n",
    "cs imports",
)

method = '''
    async def build_panic_catalog_appendix(
        self,
        diagnosis_text: str,
        *,
        model_hint: str = "",
        limit: int = 5,
    ) -> str:
        # Search catalog for diagnosed part; empty if nothing useful.
        model, part = extract_panic_diagnosis_model_part(diagnosis_text or "")
        if model_hint and (
            not model
            or re.match(r"iphone\\d+,\\d+", model or "", re.I)
        ):
            model = model_hint.strip() or model
        query = panic_part_to_catalog_query(model, part)
        if not query or not part:
            return ""
        try:
            results = await self.avito.search_items(query, limit=limit)
        except Exception as e:
            logger.warning("panic_catalog_search_failed", error=str(e), query=query)
            return ""
        if not results and model and "iphone" not in (model or "").lower():
            try:
                q2 = query if "iphone" in query.lower() else f"{query}"
                results = await self.avito.search_items(q2, limit=limit)
            except Exception:
                results = []
        return format_panic_catalog_block(results or [], query)

'''

cs = CS.read_text(encoding="utf-8")
if "async def build_panic_catalog_appendix" not in cs:
    must(
        CS,
        "    async def seller_catalog_search_reply(\n"
        "        self, avito_chat_id: str, seller_message: str\n"
        "    ) -> Dict[str, Any]:\n",
        method
        + "    async def seller_catalog_search_reply(\n"
        "        self, avito_chat_id: str, seller_message: str\n"
        "    ) -> Dict[str, Any]:\n",
        "cs method",
    )
else:
    print("cs method already")

# Replace panic block in _generate_response
old_block = '''        # --- Модель после SMC без family ---
        if avito_chat_id:
            panic_model = answer_panic_model_followup(
                current_message, chat_id=avito_chat_id
            )
            if panic_model:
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
                return {
                    "text": f"{greeting_prefix}Глянул по логу:\\n\\n{_plain}"
                }
        except Exception:
            pass

        # --- Уточнение после расшифровки panic: одна деталь ---
        panic_verdict = answer_panic_verdict_followup(
            current_message, history=history
        )
        if panic_verdict:
            return {"text": f"{greeting_prefix}{panic_verdict}"}
'''

# The file has real newlines in the f-string, not \\n\\n
old_block = old_block.replace("\\n\\n", "\n\n")

new_block = '''        # --- Модель после SMC без family ---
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
                            panic_model = f"{panic_model}\\n\\n{_cat}"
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
                        _plain = f"{_plain}\\n\\n{_cat}"
                return {
                    "text": f"{greeting_prefix}Глянул по логу:\\n\\n{_plain}"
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
# Convert intentional \\n\\n in f-strings to real backslash-n for Python source
new_block = new_block.replace("\\\\n\\\\n", "<<BNL>>").replace("\\n\\n", "\n\n")
# Wait - in the new_block string above I used \\n\\n which in this file's ''' is \n\n (one escape)
# Actually in the Write contents, new_block = '''... f"{x}\\n\\n{_cat}" ...'''
# In the .py file on disk, \\n becomes \n (two chars backslash n) when Python reads the patch script.
# Good for producing Python source with \n escapes.

must(CS, old_block, new_block, "cs wire")

# Webhook
old_wh = '''        plain = diagnosis_for_avito(html_reply)
        if diagnosis_needs_model(html_reply) and ocr_text:
            set_avito_panic_pending_ocr(chat_id, ocr_text)
        else:
            clear_avito_panic_pending_ocr(chat_id)
        client_text = "Глянул по скрину:\\n\\n" + plain
        if len(client_text) > 990:
            client_text = client_text[:989].rstrip() + "…"

        _register_bot_message(chat_id, client_text)
        await avito.send_message(chat_id, client_text)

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
                await session.commit()
        except Exception as e:
            logger.warning("panic_photo_save_failed", error=str(e))

        clear_avito_panic_await(chat_id)
        await _clear_human_takeover(session, chat_id)
        logger.info("avito_panic_photo_done", chat_id=chat_id, bytes=len(raw))
        return {"status": "ok", "note": "panic photo decoded", "text": client_text}
'''
old_wh = old_wh.replace("\\n\\n", "\n\n")

new_wh = '''        plain = diagnosis_for_avito(html_reply)
        if diagnosis_needs_model(html_reply) and ocr_text:
            set_avito_panic_pending_ocr(chat_id, ocr_text)
        else:
            clear_avito_panic_pending_ocr(chat_id)
        client_text = "Глянул по скрину:\\n\\n" + plain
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
# In new_wh, client_text line has \\n\\n in the source of THIS patch file.
# When Python runs it inside '''...''', \\n\\n → \n\n (backslash-n) in the string value... 
# Actually in ''' "Глянул по скрину:\\n\\n" '''  → the value contains \n\n as two-char escapes. Good.
# But I also did old_wh.replace("\\n\\n", "\n\n") to match file which has real newlines in "Глянул по скрину:\n\n"
# Wait - in the webhook SOURCE file, is it "Глянул по скрину:\n\n" with escaped newlines in Python string?
# Looking at earlier sed: client_text = "Глянул по скрину:\n\n" + plain
# Yes that's backslash-n in the .py source file.

# So old_wh should keep \\n\\n as written in the patch's triple quotes (= \n\n two-char in value matching file)
# I wrongly converted old_wh with replace. Fix: don't replace for wh.

old_wh = '''        plain = diagnosis_for_avito(html_reply)
        if diagnosis_needs_model(html_reply) and ocr_text:
            set_avito_panic_pending_ocr(chat_id, ocr_text)
        else:
            clear_avito_panic_pending_ocr(chat_id)
        client_text = "Глянул по скрину:\\n\\n" + plain
        if len(client_text) > 990:
            client_text = client_text[:989].rstrip() + "…"

        _register_bot_message(chat_id, client_text)
        await avito.send_message(chat_id, client_text)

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
                await session.commit()
        except Exception as e:
            logger.warning("panic_photo_save_failed", error=str(e))

        clear_avito_panic_await(chat_id)
        await _clear_human_takeover(session, chat_id)
        logger.info("avito_panic_photo_done", chat_id=chat_id, bytes=len(raw))
        return {"status": "ok", "note": "panic photo decoded", "text": client_text}
'''

must(WH, old_wh, new_wh, "wh catalog")

print("DONE")
