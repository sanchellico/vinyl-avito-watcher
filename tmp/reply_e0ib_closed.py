#!/usr/bin/env python3
"""Clear takeover and send closed-office reply to the silent chat."""
import asyncio

CHAT = "u2i-e0ibk7r3ZbwPTx1tIZd27g"
TEXT = (
    "К сожалению, сейчас меня нет в городе — в офисе принять не смогу. "
    "Завтра подъезжать смысла нет — никого в офисе не будет. "
    "Приехать в мастерскую или отправить заказ смогу только с понедельника (30 ноября)."
)


async def main():
    from sqlalchemy import select
    from app.core.database import engine
    from app.models import Conversation
    from app.services.avito_service import AvitoService
    from app.api.webhook import (
        _clear_human_takeover,
        _register_bot_message,
        _human_takeover,
    )
    from app.core.database import async_session_maker

    async with async_session_maker() as session:
        # Clear in-memory + persisted takeover
        await _clear_human_takeover(session, CHAT)
        _human_takeover.pop(CHAT, None)

        row = await session.execute(
            select(Conversation).where(Conversation.avito_chat_id == CHAT)
        )
        conv = row.scalar_one_or_none()
        if not conv:
            raise SystemExit("chat not found")

        avito = AvitoService()
        _register_bot_message(CHAT, TEXT)
        await avito.send_message(CHAT, TEXT)

        from app.services.conversation_service import ConversationService

        svc = ConversationService(session)
        await svc._save_message(
            conversation_id=conv.id,
            sender_type="BOT",
            sender_id=None,
            direction="OUT",
            content=TEXT,
            message_type="text",
        )
        await session.commit()
        print("OK sent + takeover cleared")


asyncio.run(main())
