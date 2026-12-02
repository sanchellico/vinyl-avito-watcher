#!/usr/bin/env python3
"""Panic: ask model when needed; composites keep N parts; soft photo await."""
from pathlib import Path

DEC = Path("/root/avito-bot/app/services/panic_decoder.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")
WH = Path("/root/avito-bot/app/api/webhook.py")


def must(path: Path, old: str, new: str, label: str) -> None:
    t = path.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"FAIL {label} in {path.name}\n{old[:220]!r}")
    path.write_text(t.replace(old, new, 1), encoding="utf-8")
    print("OK", label)


# ---------- decoder: composites + needs_model ----------
must(
    DEC,
    '''    if decoded:
        # Один код → одна деталь (первый известный сенсор — главный вердикт)
        primary_code, primary_part = decoded[0]
        parts_join = primary_part
        line = f"0x{primary_code:X} → {primary_part}"
        notes: List[str] = []
        low = primary_part.lower()
        if "фронт" in low:
            notes.append(
                "Фронт-датчики: при замене может слететь True Tone; Face ID "
                "обычно сохраняется на iOS 15.2+ при корректной сборке."
            )
        if "беспровод" in low or "крышк" in low:
            notes.append(
                "Датчик wireless на крышке сериализован — чужая крышка без "
                "Repair Assistant снова даст панику."
            )
        if "акб" in low:
            notes.append(
                "АКБ: проверить разъём данных; после замены возможен жёлтый статус "
                "без конфигурации."
            )
        detail = f"SMC BSC, группа «{family}». {line}."
        if notes:
            detail += " " + " ".join(notes)
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            "Менять именно эту деталь (и проверить её коннектор на плате). "
            "Просто отключить датчик нельзя — паника останется. "
            "Если новый исправный шлейф не помог — неисправен разъём/плата.",
        )

    code_s = ", ".join(f"0x{c:X}" for c in codes) if codes else "не разобран"
    return PanicHit(
        "SMC PANIC (датчик / sensor array)",
        "Шлейф с обязательным датчиком — уточните модель для точного кода",
        f"Коды sensor array: {code_s}. Без точной модели (13/14/15 Pro…) "
        "один hex означает разные шлейфы. Напишите модель — сопоставлю точнее.",
        "средняя",
        "1) Сообщите модель iPhone.\\n"
        "2) Частые узлы: нижний шлейф, фронт/proximity, wireless coil, АКБ.\\n"
        "3) Не меняйте всё подряд — сначала шлейф по коду.",
    )
''',
    '''    if decoded:
        # Один код → одна деталь; составной bitmask → «A и B»
        lines = [f"0x{c:X} → {p}" for c, p in decoded]
        # unique part names, preserve order
        seen_p = []
        for _, p in decoded:
            for piece in re.split(r"\\s*\\+|\\s+и\\s+", p):
                piece = piece.strip()
                if piece and piece not in seen_p:
                    seen_p.append(piece)
        parts_join = " и ".join(seen_p) if seen_p else decoded[0][1]
        notes: List[str] = []
        low = parts_join.lower()
        if "фронт" in low:
            notes.append(
                "Фронт-датчики: при замене может слететь True Tone; Face ID "
                "обычно сохраняется на iOS 15.2+ при корректной сборке."
            )
        if "беспровод" in low or "крышк" in low:
            notes.append(
                "Датчик wireless на крышке сериализован — чужая крышка без "
                "Repair Assistant снова даст панику."
            )
        if "акб" in low:
            notes.append(
                "АКБ: проверить разъём данных; после замены возможен жёлтый статус "
                "без конфигурации."
            )
        n_parts = len(seen_p)
        detail = f"SMC BSC, группа «{family}». " + " | ".join(lines) + "."
        if notes:
            detail += " " + " ".join(notes)
        steps = (
            "Менять указанные детали (и проверить коннекторы на плате). "
            "Просто отключить датчик нельзя — паника останется. "
            "Если новый исправный шлейф не помог — неисправен разъём/плата."
        )
        if n_parts == 1:
            steps = (
                "Менять именно эту деталь (и проверить её коннектор на плате). "
                "Просто отключить датчик нельзя — паника останется. "
                "Если новый исправный шлейф не помог — неисправен разъём/плата."
            )
        return PanicHit(
            "SMC PANIC → датчик по коду",
            parts_join,
            detail,
            "высокая",
            steps,
        )

    code_s = ", ".join(f"0x{c:X}" for c in codes) if codes else "не разобран"
    return PanicHit(
        "SMC PANIC → нужна модель",
        "нужна модель iPhone",
        f"Коды sensor array: {code_s}. Без модели один и тот же hex "
        f"на 13/14/15/16 означает разные шлейфы.",
        "нужна модель",
        "Напишите модель iPhone (например 13 Pro Max или 16) — "
        "сразу скажу точную деталь по коду.",
    )
''',
    "smc composite + need model",
)

# Restore true multi-flex composites (two different assemblies)
must(
    DEC,
    '''        0xC0000: "нижний шлейф (разъём зарядки)",
        0x140000: "шлейф кнопки питания",
        0x180000: "фронт-датчики / proximity",
        0x1C0000: "нижний шлейф (разъём зарядки)",
''',
    '''        # multi-flex: keep as bitmask atoms; exact keys only when ONE assembly
''',
    "drop 14pro fake singles",
)

must(
    DEC,
    '''        0x600000: "шлейф беспроводной зарядки (крышка)",
''',
    '''        # 0x600000 = 0x200000|0x400000 → bitmask: фронт + wireless
''',
    "drop 14 0x600000",
)

must(
    DEC,
    '''        0xA00000: "верхний шлейф (датчики дисплея)",
        10485760: "верхний шлейф (датчики дисплея)",
        0xE00000: "нижний шлейф (разъём зарядки / барометр)",
        14680064: "нижний шлейф (разъём зарядки / барометр)",
''',
    '''        # 0xA00000 / 0xE00000 — составные, разбирает bitmask
''',
    "drop 17 fake singles",
)

# Add helpers after looks_like_panic_text
must(
    DEC,
    '''def looks_like_panic_text(text: str) -> bool:
    t = (text or "").lower()
    if not t or len(t) < 20:
        return False
    keys = (
        "panic",
        "panicstring",
        "panic-full",
        "bug_type",
        "smc ",
        "watchdog",
        "applebcmwlan",
        "aop panic",
        "sensor array",
        "userspace watchdog",
        "incident_id",
    )
    return any(k in t for k in keys)
''',
    '''def looks_like_panic_text(text: str) -> bool:
    t = (text or "").lower()
    if not t or len(t) < 20:
        return False
    keys = (
        "panic",
        "panicstring",
        "panic-full",
        "bug_type",
        "smc ",
        "watchdog",
        "applebcmwlan",
        "aop panic",
        "sensor array",
        "userspace watchdog",
        "incident_id",
    )
    return any(k in t for k in keys)


PANIC_NEED_MODEL_MARKERS = (
    "нужна модель",
    "напишите модель iphone",
    "уточните модель",
    "без точной модели",
    "без модели один",
)

PANIC_ASK_MODEL_LINE = (
    "Напишите модель iPhone (например 13 Pro Max) — сопоставлю код и скажу деталь."
)


def diagnosis_needs_model(html_or_text: str) -> bool:
    t = (html_or_text or "").lower()
    return any(m in t for m in PANIC_NEED_MODEL_MARKERS)


def extract_model_hint_from_text(text: str) -> str:
    """Pull iPhone model from free text (client reply / chat)."""
    if not text:
        return ""
    m = re.search(
        r"iphone\\s*(?:se\\s*)?(?:\\d{1,2}|x|xr|xs)"
        r"(?:\\s*pro)?(?:\\s*max)?(?:\\s*plus)?(?:\\s*mini)?(?:\\s*air)?|"
        r"\\b(?:1[3-7])\\s*pro\\s*max\\b|"
        r"\\b(?:1[3-7])\\s*pro\\b|"
        r"\\b(?:1[3-7])\\s*mini\\b|"
        r"\\b(?:1[3-7])\\s*plus\\b|"
        r"\\b(?:1[3-7])\\s*air\\b|"
        r"\\b(?:1[3-7])\\s*e\\b|"
        r"\\b(?:1[3-7])\\b",
        text,
        re.I,
    )
    return (m.group(0) if m else "").strip()
''',
    "need model helpers",
)

# format_diagnosis: treat "нужна модель" confidence
must(
    DEC,
    '''    h = hits[0]
    precise = (
        "датчик по коду" in (h.family or "").lower()
        or (h.confidence or "") == "высокая"
    )
''',
    '''    h = hits[0]
    if (h.confidence or "") == "нужна модель" or "нужна модель" in (h.family or "").lower():
        lines.append("\\n<b>Ошибка</b>: SMC PANIC (sensor array)")
        lines.append(_tg_escape(h.detail))
        lines.append("\\n" + PANIC_ASK_MODEL_LINE)
        return "\\n".join(lines)
    precise = (
        "датчик по коду" in (h.family or "").lower()
        or (h.confidence or "") == "высокая"
    )
''',
    "format need model",
)

# decode_panic_image returns ocr via side channel helper
must(
    DEC,
    '''async def decode_panic_image(
    image_bytes: bytes,
    *,
    model_hint: str = "",
) -> str:
    text = await ocr_image_yandex(image_bytes)
    if not text or len(text) < 15:
        return (
            "Не смог прочитать текст со скрина. "
            "Пришлите файл <code>panic-full-…ips</code> или скопируйте PanicString текстом "
            "с подписью /panic."
        )
    body = decode_panic_text(text, source="фото (OCR)", model_hint=model_hint)
    if not looks_like_panic_text(text) and "panic" not in text.lower():
        preview = _tg_escape(text[:400].replace("\\n", " "))
        return f"{body}\\n\\n<i>OCR фрагмент:</i>\\n<code>{preview}</code>"
    return body
''',
    '''async def decode_panic_image(
    image_bytes: bytes,
    *,
    model_hint: str = "",
) -> str:
    body, _ocr = await decode_panic_image_ex(image_bytes, model_hint=model_hint)
    return body


async def decode_panic_image_ex(
    image_bytes: bytes,
    *,
    model_hint: str = "",
) -> Tuple[str, str]:
    """Return (html_diagnosis, ocr_text). ocr_text stored for model follow-up."""
    text = await ocr_image_yandex(image_bytes)
    if not text or len(text) < 15:
        return (
            "Не смог прочитать текст со скрина. "
            "Пришлите файл <code>panic-full-…ips</code> или скопируйте PanicString текстом "
            "с подписью /panic.",
            "",
        )
    body = decode_panic_text(text, source="фото (OCR)", model_hint=model_hint)
    if not looks_like_panic_text(text) and "panic" not in text.lower():
        preview = _tg_escape(text[:400].replace("\\n", " "))
        body = f"{body}\\n\\n<i>OCR фрагмент:</i>\\n<code>{preview}</code>"
    return body, text
''',
    "decode_panic_image_ex",
)

print("--- FAQ ---")

# FAQ redis pending OCR + model reply
must(
    FAQ,
    '''def should_arm_panic_photo_await(bot_reply: str) -> bool:
    t = _t(bot_reply or "")
    return bool(PANIC_FULL_MARKER in t and PANIC_PHOTO_ASK_MARKER in t)
''',
    '''def should_arm_panic_photo_await(bot_reply: str) -> bool:
    t = _t(bot_reply or "")
    return bool(PANIC_FULL_MARKER in t and PANIC_PHOTO_ASK_MARKER in t)


AVITO_PANIC_PENDING_OCR_KEY = "bot:avito_panic_pending_ocr:{chat_id}"
AVITO_PANIC_PENDING_TTL_SEC = 24 * 3600
PANIC_ASK_MODEL_MARKER = "напишите модель iphone"


def _avito_panic_pending_key(chat_id: str) -> str:
    return AVITO_PANIC_PENDING_OCR_KEY.format(chat_id=chat_id)


def set_avito_panic_pending_ocr(chat_id: str, ocr_text: str) -> None:
    """OCR/panic text waiting for client model reply."""
    if not chat_id or not (ocr_text or "").strip():
        return
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        r.setex(
            _avito_panic_pending_key(chat_id),
            AVITO_PANIC_PENDING_TTL_SEC,
            (ocr_text or "")[:12000],
        )
    except Exception:
        pass


def get_avito_panic_pending_ocr(chat_id: str) -> Optional[str]:
    if not chat_id:
        return None
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        return r.get(_avito_panic_pending_key(chat_id))
    except Exception:
        return None


def clear_avito_panic_pending_ocr(chat_id: str) -> None:
    if not chat_id:
        return
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        r.delete(_avito_panic_pending_key(chat_id))
    except Exception:
        pass


def answer_panic_model_followup(
    message: str,
    *,
    chat_id: str = "",
) -> Optional[str]:
    """Client sent model after we asked — re-decode stored OCR."""
    pending = get_avito_panic_pending_ocr(chat_id)
    if not pending:
        return None
    from app.services.panic_decoder import (
        decode_panic_text,
        diagnosis_for_avito,
        diagnosis_needs_model,
        extract_model_hint_from_text,
    )

    hint = extract_model_hint_from_text(message or "")
    if not hint:
        # still waiting for a model name
        if re.search(r"модел|айфон|iphone|\\b1[3-7]\\b", _t(message or ""), re.I):
            return (
                "Не разобрал модель. Напишите как «13 Pro Max» или «iPhone 16»."
            )
        return None
    html = decode_panic_text(pending, source="повтор с моделью", model_hint=hint)
    plain = diagnosis_for_avito(html)
    if diagnosis_needs_model(html):
        return (
            f"По модели «{hint}» код всё ещё неоднозначен.\\n\\n{plain}\\n\\n"
            "Уточните точнее (Pro / Pro Max / Plus) или пришлите кусок с product."
        )
    clear_avito_panic_pending_ocr(chat_id)
    return f"По модели {hint}:\\n\\n{plain}"
''',
    "faq pending ocr",
)

# Wire CS imports + handlers
must(
    CS,
    "    answer_panic_verdict_followup,\n"
    "    answer_panic_full_how_to,\n",
    "    answer_panic_verdict_followup,\n"
    "    answer_panic_model_followup,\n"
    "    answer_panic_full_how_to,\n",
    "cs import model followup",
)

must(
    CS,
    "        # --- Уточнение после расшифровки panic: одна деталь ---\\n"
    "        panic_verdict = answer_panic_verdict_followup(\\n"
    "            current_message, history=history\\n"
    "        )\\n"
    "        if panic_verdict:\\n"
    '            return {"text": f"{greeting_prefix}{panic_verdict}"}\\n',
    "        # --- Модель после SMC без family ---\\n"
    "        if avito_chat_id:\\n"
    "            panic_model = answer_panic_model_followup(\\n"
    "                current_message, chat_id=avito_chat_id\\n"
    "            )\\n"
    "            if panic_model:\\n"
    '                return {"text": f"{greeting_prefix}{panic_model}"}\\n'
    "\\n"
    "        # --- Клиент вставил panic-лог текстом ---\\n"
    "        try:\\n"
    "            from app.services.panic_decoder import (\\n"
    "                looks_like_panic_text,\\n"
    "                decode_panic_text,\\n"
    "                diagnosis_for_avito,\\n"
    "                diagnosis_needs_model,\\n"
    "                extract_model_hint_from_text,\\n"
    "            )\\n"
    "            from app.services.faq_rules import (\\n"
    "                set_avito_panic_pending_ocr,\\n"
    "                PANIC_ASK_MODEL_MARKER,\\n"
    "            )\\n"
    "            if looks_like_panic_text(current_message):\\n"
    "                _hint = extract_model_hint_from_text(current_message)\\n"
    "                if not _hint:\\n"
    "                    for _m in reversed(history or []):\\n"
    "                        if _m.get('role') != 'user':\\n"
    "                            continue\\n"
    "                        _hint = extract_model_hint_from_text(\\n"
    "                            _m.get('content') or ''\\n"
    "                        )\\n"
    "                        if _hint:\\n"
    "                            break\\n"
    "                _html = decode_panic_text(\\n"
    "                    current_message, source='текст Avito', model_hint=_hint\\n"
    "                )\\n"
    "                _plain = diagnosis_for_avito(_html)\\n"
    "                if diagnosis_needs_model(_html) and avito_chat_id:\\n"
    "                    set_avito_panic_pending_ocr(avito_chat_id, current_message)\\n"
    "                return {\\n"
    '                    "text": f"{greeting_prefix}Глянул по логу:\\\\n\\\\n{_plain}"\\n'
    "                }\\n"
    "        except Exception:\\n"
    "            pass\\n"
    "\\n"
    "        # --- Уточнение после расшифровки panic: одна деталь ---\\n"
    "        panic_verdict = answer_panic_verdict_followup(\\n"
    "            current_message, history=history\\n"
    "        )\\n"
    "        if panic_verdict:\\n"
    '            return {"text": f"{greeting_prefix}{panic_verdict}"}\\n',
    "cs panic text + model",
)

print("--- webhook ---")

must(
    WH,
    '''    from app.services.panic_decoder import decode_panic_image, diagnosis_for_avito
''',
    '''    from app.services.panic_decoder import (
        decode_panic_image_ex,
        diagnosis_for_avito,
        diagnosis_needs_model,
        extract_model_hint_from_text,
    )
    from app.services.faq_rules import (
        set_avito_panic_pending_ocr,
        clear_avito_panic_pending_ocr,
    )
''',
    "wh imports",
)

# Fix duplicate import of clear/get - the handler already imports clear/get await
# Replace model regex + decode call + client reply logic
must(
    WH,
    '''                _model_re = _re_model.compile(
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
''',
    '''                for _content, _dir in _mrows.fetchall():
                    if (_dir or "").upper() != "IN":
                        continue
                    model_hint = extract_model_hint_from_text(_content or "")
                    if model_hint:
                        break
''',
    "wh model hint",
)

must(
    WH,
    '''        try:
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
''',
    '''        ocr_text = ""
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
''',
    "wh decode ex + pending",
)

# Soft: process image if recent panic context even without await
must(
    WH,
    '''    # Panic-full screenshot from client (after we asked)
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
''',
    '''    # Panic-full screenshot from client (await OR recent panic talk)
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
''',
    "wh soft panic ctx",
)

# Fix duplicate imports at top of handler - we now import clear/set pending
# but also had clear_avito_panic_await from first import - check
t = WH.read_text(encoding="utf-8")
# The handler starts with:
# from faq_rules import clear_avito_panic_await, get_avito_panic_await
# then we added another from faq_rules import set/clear pending
# and panic_decoder imports - but first line still has decode_panic_image
# We already replaced decode_panic_image import. Good.
# But clear_avito_panic_pending might conflict if first import block doesn't have it.
# Check for double/broken imports in handler
if "from app.services.faq_rules import clear_avito_panic_await, get_avito_panic_await" in t:
    # merge pending into first import of handler
    must(
        WH,
        "from app.services.faq_rules import clear_avito_panic_await, get_avito_panic_await\n"
        "    from app.services.panic_decoder import (\n"
        "        decode_panic_image_ex,\n"
        "        diagnosis_for_avito,\n"
        "        diagnosis_needs_model,\n"
        "        extract_model_hint_from_text,\n"
        "    )\n"
        "    from app.services.faq_rules import (\n"
        "        set_avito_panic_pending_ocr,\n"
        "        clear_avito_panic_pending_ocr,\n"
        "    )\n",
        "from app.services.faq_rules import (\n"
        "        clear_avito_panic_await,\n"
        "        get_avito_panic_await,\n"
        "        set_avito_panic_pending_ocr,\n"
        "        clear_avito_panic_pending_ocr,\n"
        "    )\n"
        "    from app.services.panic_decoder import (\n"
        "        decode_panic_image_ex,\n"
        "        diagnosis_for_avito,\n"
        "        diagnosis_needs_model,\n"
        "        extract_model_hint_from_text,\n"
        "    )\n",
        "wh merge imports",
    )

print("ALL PATCHED")
