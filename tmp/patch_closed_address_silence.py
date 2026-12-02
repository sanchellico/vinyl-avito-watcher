#!/usr/bin/env python3
"""Fix: after_send echo mutes bot; closed mode must warn after address photo."""
from pathlib import Path

CS = Path("/root/avito-bot/app/services/conversation_service.py")
cs = CS.read_text(encoding="utf-8")

# --- 1) Register after_send texts so Avito echo does not trigger takeover ---
OLD_DELIVER = '''    async def _deliver_after_send(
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
                    self._arm_stock_confirm_if_warehouse_promise(avito_chat_id, text)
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
'''

NEW_DELIVER = '''    async def _deliver_after_send(
        self,
        avito_chat_id: str,
        conversation_id: UUID,
        after_send: Optional[List[Dict[str, Any]]],
    ) -> None:
        """Optional follow-up messages (text / image) after the main reply."""
        if not after_send:
            return
        from pathlib import Path as _Path
        from app.api.webhook import _register_bot_message

        for step in after_send:
            kind = (step or {}).get("type")
            try:
                if kind == "text":
                    text = (step.get("content") or "").strip()
                    if not text:
                        continue
                    await asyncio.sleep(random.uniform(2.0, 4.0))
                    # Register BEFORE send: Avito may echo webhook immediately
                    _register_bot_message(avito_chat_id, text)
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
                elif kind == "image":
                    path = (step.get("path") or "").strip()
                    if not path or not _Path(path).is_file():
                        logger.warning("after_send_image_missing", path=path)
                        continue
                    await asyncio.sleep(random.uniform(1.0, 2.5))
                    # Keep bot "recently active" so empty media echoes skip takeover
                    _register_bot_message(avito_chat_id, f"[image] {path}")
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
'''

if OLD_DELIVER not in cs:
    raise SystemExit("FAIL: _deliver_after_send block not found")
cs = cs.replace(OLD_DELIVER, NEW_DELIVER, 1)

# --- 2) Closed mode: after address photo — visit notice, not «подъезжайте» ---
OLD_ADDR = '''        # --- Адрес: ответ «в СПб?» → фото адреса ---
        spb_follow = answer_address_spb_followup(current_message, history)
        if spb_follow == "__ADDRESS_PHOTO__":
            from pathlib import Path as _Path
            after: list = []
            if _Path(ADDRESS_IMAGE_PATH).is_file():
                after.append({"type": "image", "path": ADDRESS_IMAGE_PATH})
                after.append(
                    {"type": "text", "content": ADDRESS_AFTER_PHOTO_TEXT}
                )
'''

NEW_ADDR = '''        # --- Адрес: ответ «в СПб?» → фото адреса ---
        spb_follow = answer_address_spb_followup(current_message, history)
        if spb_follow == "__ADDRESS_PHOTO__":
            from pathlib import Path as _Path
            after: list = []
            if _Path(ADDRESS_IMAGE_PATH).is_file():
                after.append({"type": "image", "path": ADDRESS_IMAGE_PATH})
                # Режим отсутствия: не приглашать подъехать — сразу notice
                _after_photo = ADDRESS_AFTER_PHOTO_TEXT
                if _temp_notice:
                    _after_photo = (
                        f"{_temp_notice} "
                        "Завтра подъезжать смысла нет — в офисе никого не будет."
                    )
                after.append(
                    {"type": "text", "content": _after_photo}
                )
'''

if OLD_ADDR not in cs:
    raise SystemExit("FAIL: address photo block not found")
cs = cs.replace(OLD_ADDR, NEW_ADDR, 1)

# --- 3) Broaden closed office_hit: завтра смогу подъехать / где склад ---
OLD_RE = '''            _office_re = re.compile(
                r"когда\\s+(?:можно\\s+)?(?:забрать|подъехать|приехать)|самовывоз|"
                r"адрес|где\\s+вы|офис|мастерск|"
                r"сегодня\\s+(?:можно|приед|забер|подъед|заех)|"
                r"(?:можн\\w*|хочу|хотел\\w*)\\s+(?:сегодня\\s+|завтра\\s+)?(?:приехать|подъехать|заехать|забрать)|"
                r"(?:приехать|подъехать|заехать|забрать).{0,20}(?:сегодня|завтра)",
                re.IGNORECASE,
            )
'''

NEW_RE = '''            _office_re = re.compile(
                r"когда\\s+(?:можно\\s+)?(?:забрать|подъехать|приехать)|самовывоз|"
                r"адрес|где\\s+вы|офис|мастерск|"
                r"где.{0,25}склад|склад.{0,20}(?:наход|адрес|офис)|"
                r"сегодня\\s+(?:можно|приед|забер|подъед|заех)|"
                r"(?:можн\\w*|хочу|хотел\\w*|смог\\w*)\\s+(?:сегодня\\s+|завтра\\s+)?"
                r"(?:приехать|подъехать|заехать|забрать|приеду|подъеду)|"
                r"(?:сегодня|завтра|послезавтра).{0,40}"
                r"(?:приехать|подъехать|заехать|забрать|приеду|подъеду|смог\\w*\\s+подъе)|"
                r"(?:приехать|подъехать|заехать|забрать).{0,20}(?:сегодня|завтра)",
                re.IGNORECASE,
            )
'''

if OLD_RE not in cs:
    raise SystemExit("FAIL: _office_re block not found")
cs = cs.replace(OLD_RE, NEW_RE, 1)

CS.write_text(cs, encoding="utf-8")
print("OK patched conversation_service.py")
