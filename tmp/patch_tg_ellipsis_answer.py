#!/usr/bin/env python3
"""TG reply «…» on client question notify → clear takeover + answer THAT question."""
from pathlib import Path

WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: count={text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# Extract client question text from Telegram notification we replied to
must_replace(
    WEBHOOK,
    '''def _is_wake_trigger(content: str) -> bool:
    """Operator sends ".." or "…" in Avito to re-enable the bot for this chat."""
''',
    '''def _client_text_from_tg_notify(reply_text: str) -> Optional[str]:
    """Достать текст вопроса клиента из TG-уведомления (reply_to).

    Формат notify_new_message:
      💬 <b>Новое сообщение от клиента</b>
      …
      💬 {client message}
      reply:CHAT_ID
    Также ловим ❓ / строки после «Ответ бота» не трогаем.
    """
    t = (reply_text or "").strip()
    if not t:
        return None
    # Все строки, начинающиеся с 💬
    lines = re.findall(r"^💬\\s+(.+)$", t, re.M)
    for line in lines:
        s = (line or "").strip()
        if not s or s.startswith("<b>") or s.lower().startswith("новое сообщение"):
            continue
        # Убрать хвост reply: если вдруг в той же строке
        s = re.sub(r"\\s*<code>reply:.*$", "", s).strip()
        s = re.sub(r"\\s*reply:\\S+\\s*$", "", s).strip()
        if len(s) >= 2:
            return s[:2000]
    # ВАЖНО-алерты: «💬 {msg}» или «❓ {msg}»
    m = re.search(
        r"(?:^|\\n)(?:💬|❓)\\s+(?!<b>)(.+?)(?=\\n\\n<code>reply:|\\n\\n|$)",
        t,
        re.S,
    )
    if m:
        s = m.group(1).strip()
        if s and not s.startswith("<b>") and len(s) >= 2:
            return s[:2000]
    return None


def _is_wake_trigger(content: str) -> bool:
    """Operator sends ".." or "…" in Avito to re-enable the bot for this chat."""
''',
    "extract client text from TG notify",
)

# _handle_bot_wake accepts prefer_text
must_replace(
    WEBHOOK,
    '''async def _handle_bot_wake(session: AsyncSession, chat_id: str) -> dict:
    """Clear human takeover and optionally answer the last customer message."""
    await _clear_human_takeover(session, chat_id)
    logger.info("human_takeover_wake", chat_id=chat_id)
    async with _chat_lock(chat_id):
        service = ConversationService(session)
        try:
            return await service.resume_bot_reply(chat_id)
        finally:
            await service.close()
''',
    '''async def _handle_bot_wake(
    session: AsyncSession,
    chat_id: str,
    *,
    prefer_text: Optional[str] = None,
) -> dict:
    """Clear human takeover and answer last (or tagged) customer question."""
    await _clear_human_takeover(session, chat_id)
    logger.info(
        "human_takeover_wake",
        chat_id=chat_id,
        prefer=bool(prefer_text),
        prefer_preview=(prefer_text or "")[:80],
    )
    async with _chat_lock(chat_id):
        service = ConversationService(session)
        try:
            return await service.resume_bot_reply(
                chat_id, prefer_text=prefer_text
            )
        finally:
            await service.close()
''',
    "wake prefer_text",
)

# TG: on wake / bare … extract question from reply_to and answer it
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

                # Указание с «…» в конце: клиенту без точек, бот продолжает с контекстом
                if _is_seller_continue_cue(text):
                    stripped = _strip_continue_ellipsis(text) or text.strip()
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        if stripped:
                            _note_continue_forward(avito_chat_id, stripped)
                            await avito.send_message(avito_chat_id, stripped)
                        result = await _handle_bot_wake(session, avito_chat_id)
''',
    '''                if _is_wake_trigger(text):
                    # Reply «…» на уведомление с вопросом клиента → ответить именно на него
                    tagged = _client_text_from_tg_notify(reply_text)
                    result = await _handle_bot_wake(
                        session, avito_chat_id, prefer_text=tagged
                    )
                    if result and result.get("text"):
                        _register_bot_message(avito_chat_id, result["text"])
                        await _send(
                            "▶️ Бот ответил на вопрос клиента"
                            + (f": «{(tagged or '')[:50]}»" if tagged else "")
                        )
                    else:
                        reason = (result or {}).get("reason") or "no_reply"
                        await _send(
                            f"▶️ Бот снова отвечает в этом чате "
                            f"(пока без ответа: {reason})"
                        )
                    return {"status": "ok"}

                # Указание с «…» в конце: клиенту без точек, бот продолжает с контекстом
                if _is_seller_continue_cue(text):
                    stripped = _strip_continue_ellipsis(text) or text.strip()
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        if stripped:
                            _note_continue_forward(avito_chat_id, stripped)
                            await avito.send_message(avito_chat_id, stripped)
                        tagged = _client_text_from_tg_notify(reply_text)
                        result = await _handle_bot_wake(
                            session, avito_chat_id, prefer_text=tagged
                        )
''',
    "TG wake/continue use tagged question",
)

# Also update help blurb if present
help_old = (
    '                "Фраза с <code>…</code> в конце (reply в Telegram или в чат) — '
    'указание боту продолжить за вас\\n"\n'
)
# optional - skip if fragile

# conversation_service.resume_bot_reply
must_replace(
    CONV,
    '''    async def resume_bot_reply(self, avito_chat_id: str) -> Dict[str, Any]:
        """Re-enable bot: ответить на последний вопрос клиента с учётом текста продавца."""
        result = await self.session.execute(
            select(Conversation)
            .options(selectinload(Conversation.user))
            .where(Conversation.avito_chat_id == avito_chat_id)
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            return {"text": None, "skipped": True, "reason": "no_conversation"}

        target, resume_mode = await self._find_wake_target(conversation.id)
        if not target:
            logger.info(
                "resume_bot_no_target",
                chat_id=avito_chat_id,
                reason=resume_mode or "no_reply_needed",
            )
            return {
                "text": None,
                "skipped": True,
                "reason": resume_mode or "no_reply_needed",
            }

        user = conversation.user
        chat_ctx = await self.avito.get_chat_context(avito_chat_id)
        logger.info(
            "resume_bot_reply_to",
            chat_id=avito_chat_id,
            mode=resume_mode,
            target=(target.content or "")[:80],
        )
        response = await self._generate_response(
            conversation,
            user,
            target.content,
            chat_ctx,
            avito_chat_id,
            resume_mode=resume_mode,
        )
        if not response.get("text"):
            return response

        sent = await self._deliver_bot_reply(
            avito_chat_id,
            conversation.id,
            response["text"],
            target.content,
            delay_log="typing_delay_wake",
        )
''',
    '''    async def resume_bot_reply(
        self,
        avito_chat_id: str,
        *,
        prefer_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Re-enable bot: ответить на тегнутый/последний вопрос клиента."""
        result = await self.session.execute(
            select(Conversation)
            .options(selectinload(Conversation.user))
            .where(Conversation.avito_chat_id == avito_chat_id)
        )
        conversation = result.scalar_one_or_none()
        if not conversation:
            return {"text": None, "skipped": True, "reason": "no_conversation"}

        prefer = (prefer_text or "").strip() or None
        target, resume_mode = await self._find_wake_target(conversation.id)
        reply_content: Optional[str] = None
        if prefer:
            # Явно тегнутый в Telegram вопрос — отвечаем на него
            reply_content = prefer
            if target and _text_soft_match(target.content or "", prefer):
                resume_mode = resume_mode or "unanswered"
            else:
                resume_mode = "unanswered"
            logger.info(
                "resume_bot_prefer_text",
                chat_id=avito_chat_id,
                preview=prefer[:80],
            )
        elif target:
            reply_content = target.content
        else:
            logger.info(
                "resume_bot_no_target",
                chat_id=avito_chat_id,
                reason=resume_mode or "no_reply_needed",
            )
            return {
                "text": None,
                "skipped": True,
                "reason": resume_mode or "no_reply_needed",
            }

        user = conversation.user
        chat_ctx = await self.avito.get_chat_context(avito_chat_id)
        logger.info(
            "resume_bot_reply_to",
            chat_id=avito_chat_id,
            mode=resume_mode,
            target=(reply_content or "")[:80],
        )
        response = await self._generate_response(
            conversation,
            user,
            reply_content,
            chat_ctx,
            avito_chat_id,
            resume_mode=resume_mode,
        )
        if not response.get("text"):
            return response

        # Wake уже снял takeover — не дать 15–37с delay отменить отправку
        sent = await self._deliver_bot_reply(
            avito_chat_id,
            conversation.id,
            response["text"],
            reply_content,
            delay_log="typing_delay_wake",
            skip_takeover_check=True,
            typing_seconds=(4.0, 10.0),
        )
''',
    "resume_bot_reply prefer_text + skip takeover",
)

# Add _text_soft_match helper near _is_nudge_message
must_replace(
    CONV,
    '''def _is_nudge_message(text: str) -> bool:
    """Short ping like '..' — answer the previous customer message instead."""
''',
    '''def _text_soft_match(a: str, b: str) -> bool:
    """True if texts look like the same client question (TG truncates at 200)."""
    def _norm(s: str) -> str:
        t = re.sub(r"\\s+", " ", (s or "").strip().lower())
        t = re.sub(r"[.…]+$", "", t).strip()
        return t
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    # TG notify режет текст ~200 символов и иногда добавляет «...»
    short = na[:180].rstrip(".")
    return nb.startswith(short) or na.startswith(nb[:180].rstrip("."))


def _is_nudge_message(text: str) -> bool:
    """Short ping like '..' — answer the previous customer message instead."""
''',
    "text soft match helper",
)

# Ensure Optional is imported in webhook if needed - already has Optional
print("DONE")
