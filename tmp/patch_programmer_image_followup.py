#!/usr/bin/env python3
"""After address/pickup warning: pitch JCID programmer + send photo."""
from __future__ import annotations

from pathlib import Path

AVITO = Path("/root/avito-bot/app/services/avito_service.py")
FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"OK {label}")


# --- AvitoService: upload + send image ---
must_replace(
    AVITO,
    '''    async def send_message(self, chat_id: str, text: str) -> Dict[str, Any]:
        token = await self.get_token()
        response = await self.client.post(
            f"{self.base_url}/messenger/v1/accounts/{self.user_id}/chats/{chat_id}/messages",
            json={"message": {"text": text}, "type": "text"},
            headers={"Authorization": f"Bearer {token}"}
        )
        try:
            from app.services.avito_subscription_watch import note_http
            await note_http(response.status_code, response.text or "")
        except Exception:
            pass
        response.raise_for_status()
        return response.json()
''',
    '''    async def send_message(self, chat_id: str, text: str) -> Dict[str, Any]:
        token = await self.get_token()
        response = await self.client.post(
            f"{self.base_url}/messenger/v1/accounts/{self.user_id}/chats/{chat_id}/messages",
            json={"message": {"text": text}, "type": "text"},
            headers={"Authorization": f"Bearer {token}"}
        )
        try:
            from app.services.avito_subscription_watch import note_http
            await note_http(response.status_code, response.text or "")
        except Exception:
            pass
        response.raise_for_status()
        return response.json()

    async def upload_image(self, file_path: str) -> str:
        """Upload image for messenger; returns image_id."""
        from pathlib import Path as _Path

        path = _Path(file_path)
        data = path.read_bytes()
        token = await self.get_token()
        response = await self.client.post(
            f"{self.base_url}/messenger/v1/accounts/{self.user_id}/uploadImages",
            headers={"Authorization": f"Bearer {token}"},
            files={"uploadfile[]": (path.name, data, "image/jpeg")},
        )
        try:
            from app.services.avito_subscription_watch import note_http
            await note_http(response.status_code, response.text or "")
        except Exception:
            pass
        response.raise_for_status()
        payload = response.json() or {}
        if not isinstance(payload, dict) or not payload:
            raise RuntimeError(f"uploadImages empty response: {payload!r}")
        return next(iter(payload.keys()))

    async def send_image(self, chat_id: str, image_id: str) -> Dict[str, Any]:
        token = await self.get_token()
        response = await self.client.post(
            f"{self.base_url}/messenger/v1/accounts/{self.user_id}/chats/{chat_id}/messages/image",
            json={"image_id": image_id},
            headers={"Authorization": f"Bearer {token}"},
        )
        try:
            from app.services.avito_subscription_watch import note_http
            await note_http(response.status_code, response.text or "")
        except Exception:
            pass
        response.raise_for_status()
        return response.json()

    async def send_image_file(self, chat_id: str, file_path: str) -> Dict[str, Any]:
        image_id = await self.upload_image(file_path)
        return await self.send_image(chat_id, image_id)
''',
    "avito upload/send image methods",
)


# --- FAQ constants for follow-up ---
must_replace(
    FAQ,
    '''ADDRESS_VIA_AVITO_PICKUP_REPLY = (
    "К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого "
    "блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите "
    "в Авито заказ на самовывоз — адрес откроется у вас в заказе."
)
''',
    '''ADDRESS_VIA_AVITO_PICKUP_REPLY = (
    "К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого "
    "блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите "
    "в Авито заказ на самовывоз — адрес откроется у вас в заказе."
)

# После ответа про адрес/самовывоз — программатор + фото (файл на диске)
PROGRAMMER_IMAGE_PATH = "/app/data/programmer_jcid.jpg"
PROGRAMMER_FOLLOWUP_TEXT = (
    "Кстати, вам подойдёт вот такой программатор — им переносят данные дисплея "
    "и прописывают True Tone:"
)
''',
    "programmer follow-up constants",
)


# --- conversation_service: deliver after_send + flag on address invite ---
must_replace(
    CONV,
    '''        # Send response to Avito
        if response.get("text"):
            sent = await self._deliver_bot_reply(
                avito_chat_id,
                conversation.id,
                response["text"],
                reply_content,
            )
            if sent:
                response["text"] = sent
            else:
                return {"text": None, "skipped": True, "reason": "duplicate_outgoing"}

        await self.session.commit()
        return response
''',
    '''        # Send response to Avito
        if response.get("text"):
            sent = await self._deliver_bot_reply(
                avito_chat_id,
                conversation.id,
                response["text"],
                reply_content,
            )
            if sent:
                response["text"] = sent
                await self._deliver_after_send(
                    avito_chat_id,
                    conversation.id,
                    response.get("after_send"),
                )
            else:
                return {"text": None, "skipped": True, "reason": "duplicate_outgoing"}

        await self.session.commit()
        return response
''',
    "process_incoming after_send hook",
)


must_replace(
    CONV,
        '''        sent = await self._deliver_bot_reply(
            avito_chat_id,
            conversation.id,
            response["text"],
            target.content,
            delay_log="typing_delay_wake",
        )
        if not sent:
            return {"text": None, "skipped": True, "reason": "duplicate_outgoing"}
        response["text"] = sent
        await self.session.commit()
        return response
''',
    '''        sent = await self._deliver_bot_reply(
            avito_chat_id,
            conversation.id,
            response["text"],
            target.content,
            delay_log="typing_delay_wake",
        )
        if not sent:
            return {"text": None, "skipped": True, "reason": "duplicate_outgoing"}
        response["text"] = sent
        await self._deliver_after_send(
            avito_chat_id,
            conversation.id,
            response.get("after_send"),
        )
        await self.session.commit()
        return response
''',
    "resume_bot after_send hook",
)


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

    def _normalize_query(self, text: str) -> str:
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
        return prepared

    async def _deliver_after_send(
        self,
        avito_chat_id: str,
        conversation_id: UUID,
        after_send: Optional[List[Dict[str, Any]]],
    ) -> None:
        """Optional follow-up messages (text / image) after the main reply."""
        if not after_send:
            return
        from pathlib import Path as _Path

        for step in after_send:
            kind = (step or {}).get("type")
            try:
                if kind == "text":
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
                elif kind == "image":
                    path = (step.get("path") or "").strip()
                    if not path or not _Path(path).is_file():
                        logger.warning("after_send_image_missing", path=path)
                        continue
                    await asyncio.sleep(random.uniform(1.0, 2.5))
                    await self.avito.send_image_file(avito_chat_id, path)
                    await self._save_message(
                        conversation_id=conversation_id,
                        sender_type="BOT",
                        sender_id=None,
                        direction="OUT",
                        content=f"[image] {path}",
                        message_type="image",
                    )
            except Exception as e:
                logger.error("after_send_failed", kind=kind, error=str(e))

    def _normalize_query(self, text: str) -> str:
''',
    "deliver_after_send helper",
)


# Address invite return includes after_send when actually sending pickup reply
must_replace(
    CONV,
    '''        await self.telegram.send_to_all_admins(
            build_normal_alert(
                client_name=client_name or "",
                title=title or "",
                client_message=current_message or "",
                avito_chat_id=avito_chat_id,
                kind=kind,
            )
        )
        return {"text": f"{greeting_prefix}{invite_text}"}
''',
    '''        await self.telegram.send_to_all_admins(
            build_normal_alert(
                client_name=client_name or "",
                title=title or "",
                client_message=current_message or "",
                avito_chat_id=avito_chat_id,
                kind=kind,
            )
        )
        result: Dict[str, Any] = {"text": f"{greeting_prefix}{invite_text}"}
        # После предупреждения про адрес — программатор + фото
        try:
            from app.services.faq_rules import (
                ADDRESS_VIA_AVITO_PICKUP_REPLY,
                PROGRAMMER_FOLLOWUP_TEXT,
                PROGRAMMER_IMAGE_PATH,
            )
            if kind == "address" or ADDRESS_VIA_AVITO_PICKUP_REPLY in (invite_text or ""):
                result["after_send"] = [
                    {"type": "text", "content": PROGRAMMER_FOLLOWUP_TEXT},
                    {"type": "image", "path": PROGRAMMER_IMAGE_PATH},
                ]
        except Exception:
            pass
        return result
''',
    "office invite attaches programmer after_send",
)


# Also when address answer is returned via holding path we should NOT send image.
# Holding already returns early — good.

# Direct address path always goes through _reply_office_invite — covered.

# When sanitize replaces LLM leak with ADDRESS reply — harder. Optional: detect in
# process after deliver if sent text contains pickup reply. Add in _deliver_bot_reply
# caller... Better add check after any successful deliver:

# Actually add in process_incoming after deliver: if sent text is/contains ADDRESS reply
# and no after_send yet, attach programmer. Safer for LLM sanitize path too.

must_replace(
    CONV,
    '''            if sent:
                response["text"] = sent
                await self._deliver_after_send(
                    avito_chat_id,
                    conversation.id,
                    response.get("after_send"),
                )
            else:
                return {"text": None, "skipped": True, "reason": "duplicate_outgoing"}

        await self.session.commit()
        return response

    async def resume_bot_reply(self, avito_chat_id: str) -> Dict[str, Any]:
''',
    '''            if sent:
                response["text"] = sent
                after = response.get("after_send") or self._programmer_after_send_for(sent)
                await self._deliver_after_send(
                    avito_chat_id,
                    conversation.id,
                    after,
                )
            else:
                return {"text": None, "skipped": True, "reason": "duplicate_outgoing"}

        await self.session.commit()
        return response

    def _programmer_after_send_for(self, sent_text: str) -> Optional[List[Dict[str, Any]]]:
        """If we just sent the Avito-pickup address warning — follow with programmer photo."""
        try:
            from app.services.faq_rules import (
                ADDRESS_VIA_AVITO_PICKUP_REPLY,
                ADDRESS_ON_SITE_NO_CHAT_REPLY,
                PROGRAMMER_FOLLOWUP_TEXT,
                PROGRAMMER_IMAGE_PATH,
            )
        except Exception:
            return None
        t = sent_text or ""
        if ADDRESS_VIA_AVITO_PICKUP_REPLY in t or ADDRESS_ON_SITE_NO_CHAT_REPLY in t:
            return [
                {"type": "text", "content": PROGRAMMER_FOLLOWUP_TEXT},
                {"type": "image", "path": PROGRAMMER_IMAGE_PATH},
            ]
        return None

    async def resume_bot_reply(self, avito_chat_id: str) -> Dict[str, Any]:
''',
    "auto programmer follow-up after address warning text",
)


# Fix resume path similarly for after_send resolution
must_replace(
    CONV,
    '''        response["text"] = sent
        await self._deliver_after_send(
            avito_chat_id,
            conversation.id,
            response.get("after_send"),
        )
        await self.session.commit()
        return response

    async def _find_wake_target(
''',
    '''        response["text"] = sent
        after = response.get("after_send") or self._programmer_after_send_for(sent)
        await self._deliver_after_send(
            avito_chat_id,
            conversation.id,
            after,
        )
        await self.session.commit()
        return response

    async def _find_wake_target(
''',
    "resume uses programmer after_send helper",
)


# Webhook confirm: after sending no-addr reply, also send programmer
must_replace(
    WEBHOOK,
    '''                            await avito.send_message(avito_chat_id, invite)
                            _register_bot_message(avito_chat_id, invite)
                            mark_approved(avito_chat_id)
                            clear_pending(avito_chat_id)
                            _activate_human_takeover(avito_chat_id)
                            await _persist_human_takeover(session, avito_chat_id)
                            await _send(
                                "✅ Ответ клиенту отправлен (без адреса — самовывоз через Авито)"
                            )
''',
    '''                            await avito.send_message(avito_chat_id, invite)
                            _register_bot_message(avito_chat_id, invite)
                            # Программатор + фото после предупреждения про адрес
                            try:
                                from app.services.faq_rules import (
                                    ADDRESS_VIA_AVITO_PICKUP_REPLY as _PICKUP,
                                    PROGRAMMER_FOLLOWUP_TEXT as _PROG_TXT,
                                    PROGRAMMER_IMAGE_PATH as _PROG_IMG,
                                )
                                if _PICKUP in (invite or ""):
                                    await avito.send_message(avito_chat_id, _PROG_TXT)
                                    _register_bot_message(avito_chat_id, _PROG_TXT)
                                    await avito.send_image_file(avito_chat_id, _PROG_IMG)
                                    _register_bot_message(
                                        avito_chat_id, f"[image] {_PROG_IMG}"
                                    )
                            except Exception as _img_err:
                                logger.warning(
                                    "programmer_followup_failed",
                                    error=str(_img_err),
                                )
                            mark_approved(avito_chat_id)
                            clear_pending(avito_chat_id)
                            _activate_human_takeover(avito_chat_id)
                            await _persist_human_takeover(session, avito_chat_id)
                            await _send(
                                "✅ Ответ клиенту отправлен (без адреса — самовывоз через Авито)"
                            )
''',
    "webhook confirm programmer image follow-up",
)

print("ALL PATCHES APPLIED")
