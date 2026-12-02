#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine

CHAT = "u2i-x95fmcNStdeSKNuHjXL14w"


async def main():
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text(
                    """
            SELECT m.created_at, m.sender_type, left(coalesce(m.content,''), 500)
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
            print(f"\n--- {r[0]} | {r[1]} ---")
            print(r[2])

        item = (
            await conn.execute(
                text(
                    """
            SELECT i.title, i.price_rub, left(coalesce(i.description,''), 400), i.url
            FROM conversations c
            LEFT JOIN items i ON i.id = c.item_id
            WHERE c.avito_chat_id = :cid
            """
                ),
                {"cid": CHAT},
            )
        ).first()
        print("\n=== ITEM ===")
        print(item)


asyncio.run(main())
