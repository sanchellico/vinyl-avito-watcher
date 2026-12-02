#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine


async def main():
    q = text(
        """
        SELECT c.avito_chat_id, COALESCE(i.title, ''), m.direction, m.sender_type,
               left(m.content, 240), m.created_at
        FROM messages m
        JOIN conversations c ON c.id = m.conversation_id
        LEFT JOIN items i ON i.id = c.item_id
        WHERE m.created_at > now() - interval '3 days'
          AND (
            m.content ILIKE '%3600%'
            OR (
                m.content ILIKE '%камер%'
                AND m.content ILIKE '%13%'
                AND m.content ILIKE '%max%'
            )
          )
        ORDER BY m.created_at DESC
        LIMIT 80
        """
    )
    async with engine.connect() as conn:
        rows = (await conn.execute(q)).all()
        for r in rows:
            print("---")
            print(r[5], r[0], r[2], r[3])
            print("item:", (r[1] or "")[:90])
            print(r[4])
        print("COUNT", len(rows))

        # catalog prices for 13 pro max cameras
        cat = (
            await conn.execute(
                text(
                    """
            SELECT title, price_rub, avito_item_id, is_active
            FROM items
            WHERE title ILIKE '%камер%'
              AND title ILIKE '%13%'
              AND (title ILIKE '%max%')
            ORDER BY price_rub
            LIMIT 40
            """
                )
            )
        ).all()
        print("\n=== CATALOG 13 Pro Max cameras ===")
        for r in cat:
            print(r)


asyncio.run(main())
