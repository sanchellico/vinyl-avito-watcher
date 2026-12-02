#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine

CHAT = "u2i-IBTuRSSp9s8KNcQor5vjCw"


async def main():
    async with engine.connect() as conn:
        item = (
            await conn.execute(
                text(
                    """
            SELECT i.title, i.price_rub, left(coalesce(i.description,''), 500), i.url
            FROM conversations c LEFT JOIN items i ON i.id = c.item_id
            WHERE c.avito_chat_id = :c
            """
                ),
                {"c": CHAT},
            )
        ).first()
        print("ITEM:", item)
        rows = (
            await conn.execute(
                text(
                    """
            SELECT m.created_at, m.sender_type, coalesce(m.content,'')
            FROM messages m JOIN conversations c ON c.id = m.conversation_id
            WHERE c.avito_chat_id = :c ORDER BY m.created_at
            """
                ),
                {"c": CHAT},
            )
        ).all()
        for r in rows:
            print(f"\n--- {r[0]} | {r[1]} ---\n{r[2]}")


asyncio.run(main())
