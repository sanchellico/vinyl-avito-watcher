#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine

CHAT = "u2i-e0ibk7r3ZbwPTx1tIZd27g"


async def main():
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text(
                    """
            SELECT m.created_at, m.sender_type, coalesce(m.message_type,''),
                   left(coalesce(m.content,''), 400)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.avito_chat_id = :cid
            ORDER BY m.created_at
            """
                ),
                {"cid": CHAT},
            )
        ).all()
        for r in rows:
            print(f"{r[0]} | {r[1]:6} | {r[2]:6} | {r[3]}")


asyncio.run(main())
