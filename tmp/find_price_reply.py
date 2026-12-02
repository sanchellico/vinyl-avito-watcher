#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine


async def main():
    async with engine.connect() as conn:
        # any OUT after client's сколько in that chat window
        rows = (
            await conn.execute(
                text(
                    """
            SELECT c.avito_chat_id, m.created_at, m.sender_type, m.direction,
                   m.content
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.created_at > timestamptz '2026-11-25 15:27:00'
              AND m.created_at < timestamptz '2026-11-25 18:00:00'
              AND (
                c.avito_chat_id LIKE 'u2i-lOBFneS8somTqU2q%'
                OR m.content ILIKE '%3600%'
                OR (m.content ILIKE '%камер%' AND m.content ILIKE '%13%')
                OR m.content ILIKE '%сколько%'
              )
            ORDER BY m.created_at
            LIMIT 100
            """
                )
            )
        ).all()
        print("=== window ===")
        for r in rows:
            print("---", r[1], r[0], r[2], r[3])
            print((r[4] or "")[:280])

        # inactive/active all camera 13 prices
        cat = (
            await conn.execute(
                text(
                    """
            SELECT title, price_rub, avito_item_id, is_active, updated_at
            FROM items
            WHERE title ILIKE '%камер%'
              AND title ILIKE '%13%'
            ORDER BY is_active DESC, price_rub
            """
                )
            )
        ).all()
        print("\n=== all 13 cameras in DB ===")
        for r in cat:
            print(r)

        # items priced exactly 3600 that are cameras
        cat2 = (
            await conn.execute(
                text(
                    """
            SELECT title, price_rub, avito_item_id, is_active
            FROM items
            WHERE price_rub = 3600
              AND (title ILIKE '%камер%' OR title ILIKE '%13%')
            ORDER BY title
            LIMIT 40
            """
                )
            )
        ).all()
        print("\n=== price 3600 camera-ish/13 ===")
        for r in cat2:
            print(r)


asyncio.run(main())
