#!/usr/bin/env python3
import asyncio
from sqlalchemy import select
from app.core.database import async_session_maker
from app.models import Conversation

CHAT = "u2i-e0ibk7r3ZbwPTx1tIZd27g"


async def main():
    async with async_session_maker() as session:
        row = await session.execute(
            select(Conversation).where(Conversation.avito_chat_id == CHAT)
        )
        conv = row.scalar_one_or_none()
        if not conv:
            raise SystemExit("missing chat")
        ctx = dict(conv.context_json or {})
        print("before", {k: ctx.get(k) for k in ("human_takeover_until", "bot_muted")})
        ctx.pop("human_takeover_until", None)
        ctx.pop("bot_muted", None)
        conv.context_json = ctx
        await session.commit()
        print("db cleared")


asyncio.run(main())
