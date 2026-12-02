#!/usr/bin/env python3
"""Wire model-ask + soft photo await into CS and webhook."""
from pathlib import Path

CS = Path("/root/avito-bot/app/services/conversation_service.py")
WH = Path("/root/avito-bot/app/api/webhook.py")


def must(path: Path, old: str, new: str, label: str) -> None:
    t = path.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"FAIL {label}\n{old[:200]!r}")
    path.write_text(t.replace(old, new, 1), encoding="utf-8")
    print("OK", label)


must(
    CS,
    """        # --- Уточнение после расшифровки panic: одна деталь ---
        panic_verdict = answer_panic_verdict_followup(
            current_message, history=history
        )
        if panic_verdict:
            return {"text": f"{greeting_prefix}{panic_verdict}"}
""",
    """        # --- Модель после SMC без family ---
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
""",
    "cs wire",
)

must(
    WH,
    """    from app.services.faq_rules import clear_avito_panic_await, get_avito_panic_await
    from app.services.panic_decoder import decode_panic_image, diagnosis_for_avito
""",
    """    from app.services.faq_rules import (
        clear_avito_panic_await,
        get_avito_panic_await,
        set_avito_panic_pending_ocr,
        clear_avito_panic_pending_ocr,
    )
    from app.services.panic_decoder import (
        decode_panic_image_ex,
        diagnosis_for_avito,
        diagnosis_needs_model,
        extract_model_hint_from_text,
    )
""",
    "wh imports",
)

must(
    WH,
    """                _model_re = _re_model.compile(
                    r"iphone\\s*(?:se\\s*)?(?:\\d{1,2}|x|xr|xs)"
                    r"(?:\\s*pro)?(?:\\s*max)?(?:\\s*plus)?(?:\\s*mini)?|"
                    r"\\b(?:13|14|15|16)\\s*pro\\s*max\\b|"
                    r"\\b(?:13|14|15|16)\\s*pro\\b|"
                    r"\\b(?:13|14|15|16)\\s*mini\\b|"
                    r"\\b(?:13|14|15|16)\\s*plus\\b",
                    _re_model.I,
                )
                for _content, _dir in _mrows.fetchall():
                    if (_dir or "").upper() != "IN":
                        continue
                    _mm = _model_re.search(_content or "")
                    if _mm:
                        model_hint = _mm.group(0)
                        break
""",
    """                for _content, _dir in _mrows.fetchall():
                    if (_dir or "").upper() != "IN":
                        continue
                    model_hint = extract_model_hint_from_text(_content or "")
                    if model_hint:
                        break
""",
    "wh model hint",
)

must(
    WH,
    """        try:
            html_reply = await decode_panic_image(raw, model_hint=model_hint)
        except Exception as e:
            logger.error("panic_photo_ocr_failed", error=str(e))
            html_reply = (
                f"❌ Не разобрал скрин: {e}. "
                "Пришлите более чёткое фото или текст PanicString."
            )

        try:
            await tg.send_to_all_admins(
                "🔬 <b>Расшифровка (Avito)</b>\\n"
                f"<code>reply:{chat_id}</code>\\n\\n" + html_reply
            )
        except Exception as e:
            logger.warning("panic_photo_tg_diag_failed", error=str(e))

        plain = diagnosis_for_avito(html_reply)
        client_text = "Глянул по скрину:\\n\\n" + plain
        if len(client_text) > 990:
            client_text = client_text[:989].rstrip() + "…"
""",
    """        ocr_text = ""
        try:
            html_reply, ocr_text = await decode_panic_image_ex(
                raw, model_hint=model_hint
            )
        except Exception as e:
            logger.error("panic_photo_ocr_failed", error=str(e))
            html_reply = (
                f"❌ Не разобрал скрин: {e}. "
                "Пришлите более чёткое фото или текст PanicString."
            )

        try:
            await tg.send_to_all_admins(
                "🔬 <b>Расшифровка (Avito)</b>\\n"
                f"<code>reply:{chat_id}</code>\\n\\n" + html_reply
            )
        except Exception as e:
            logger.warning("panic_photo_tg_diag_failed", error=str(e))

        plain = diagnosis_for_avito(html_reply)
        if diagnosis_needs_model(html_reply) and ocr_text:
            set_avito_panic_pending_ocr(chat_id, ocr_text)
        else:
            clear_avito_panic_pending_ocr(chat_id)
        client_text = "Глянул по скрину:\\n\\n" + plain
        if len(client_text) > 990:
            client_text = client_text[:989].rstrip() + "…"
""",
    "wh decode pending",
)

must(
    WH,
    """    # Panic-full screenshot from client (after we asked)
    if (message_type or "") in ("image", "photo") and chat_id:
        from app.services.faq_rules import get_avito_panic_await
        if get_avito_panic_await(chat_id):
            if not _should_process(chat_id, message_id, f"panic-img:{message_id}"):
                return {"status": "ok", "note": "panic photo dedup"}
            result = await _handle_avito_panic_photo(
                session,
                chat_id,
                message_id,
                item_id,
                user_id,
                content_data if isinstance(content_data, dict) else {},
            )
            return {"status": "ok", "result": result}
""",
    """    # Panic-full screenshot (await OR recent panic talk in chat)
    if (message_type or "") in ("image", "photo") and chat_id:
        from app.services.faq_rules import get_avito_panic_await, set_avito_panic_await
        _panic_await = get_avito_panic_await(chat_id)
        _panic_ctx = False
        if not _panic_await:
            try:
                from sqlalchemy import select as _sel_ctx
                from app.models import Conversation as _ConvCtx, Message as _MsgCtx
                import re as _re_ctx

                _crow = await session.execute(
                    _sel_ctx(_ConvCtx).where(_ConvCtx.avito_chat_id == chat_id)
                )
                _cobj = _crow.scalar_one_or_none()
                if _cobj:
                    _mrows = await session.execute(
                        _sel_ctx(_MsgCtx.content, _MsgCtx.direction)
                        .where(_MsgCtx.conversation_id == _cobj.id)
                        .order_by(_MsgCtx.created_at.desc())
                        .limit(12)
                    )
                    for _c, _d in _mrows.fetchall():
                        _cl = (_c or "").lower()
                        if "panic-full" in _cl or "пришлите сюда скрин" in _cl:
                            _panic_ctx = True
                            break
                        if (_d or "").upper() == "IN" and _re_ctx.search(
                            r"panic|паник|ребут|перезагруз", _cl
                        ):
                            _panic_ctx = True
                            break
            except Exception as _e_ctx:
                logger.warning("panic_ctx_check_failed", error=str(_e_ctx))
        if _panic_await or _panic_ctx:
            if _panic_ctx and not _panic_await:
                set_avito_panic_await(chat_id, "soft_ctx")
            if not _should_process(chat_id, message_id, f"panic-img:{message_id}"):
                return {"status": "ok", "note": "panic photo dedup"}
            result = await _handle_avito_panic_photo(
                session,
                chat_id,
                message_id,
                item_id,
                user_id,
                content_data if isinstance(content_data, dict) else {},
            )
            return {"status": "ok", "result": result}
""",
    "wh soft ctx",
)

# Drop unused re import in model_hint block if left dangling
t = WH.read_text(encoding="utf-8")
if "import re as _re_model" in t and "extract_model_hint_from_text" in t:
    t2 = t.replace(
        "            from sqlalchemy import select as _sel\n"
        "            from app.models import Conversation as _Conv, Message as _Msg\n"
        "            import re as _re_model\n",
        "            from sqlalchemy import select as _sel\n"
        "            from app.models import Conversation as _Conv, Message as _Msg\n",
        1,
    )
    if t2 != t:
        WH.write_text(t2, encoding="utf-8")
        print("OK drop unused re")

print("DONE")
