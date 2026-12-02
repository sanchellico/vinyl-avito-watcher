#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine


async def main():
    async with engine.connect() as conn:
        # any recent bot/out with 3600
        rows = (
            await conn.execute(
                text(
                    """
            SELECT c.avito_chat_id, COALESCE(i.title,''), m.sender_type,
                   m.content, m.created_at
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            LEFT JOIN items i ON i.id = c.item_id
            WHERE m.created_at > now() - interval '7 days'
              AND m.content ILIKE '%3600%'
            ORDER BY m.created_at DESC
            LIMIT 40
            """
                )
            )
        ).all()
        print("=== messages with 3600 (7d) ===")
        for r in rows:
            print("---", r[4], r[0], r[2])
            print("item:", (r[1] or "")[:70])
            print((r[3] or "")[:300])

        # chat after сколько стоит
        rows2 = (
            await conn.execute(
                text(
                    """
            SELECT m.created_at, m.sender_type, m.content
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.avito_chat_id LIKE 'u2i-lOBFneS8somTqU2q%'
            ORDER BY m.created_at
            """
                )
            )
        ).all()
        print("\n=== full lOBF chat ===")
        for r in rows2:
            print(f"[{r[0]}] {r[1]}: {(r[2] or '')[:250]}")

        # search price answers near camera 13
        rows3 = (
            await conn.execute(
                text(
                    """
            SELECT c.avito_chat_id, m.sender_type, left(m.content,250), m.created_at
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.created_at > now() - interval '2 days'
              AND m.direction = 'OUT'
              AND (
                m.content ~* 'камер.{0,80}(3600|5600|\\d{3,5}\\s*₽|руб)'
                OR m.content ~* '(3600|5600).{0,40}камер'
                OR m.content ~* 'стоит.{0,30}(3600|5600)'
              )
            ORDER BY m.created_at DESC
            LIMIT 30
            """
                )
            )
        ).all()
        print("\n=== OUT price+camera-ish ===")
        for r in rows3:
            print("---", r[3], r[0], r[1])
            print(r[2])


asyncio.run(main())
