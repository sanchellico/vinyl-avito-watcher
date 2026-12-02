#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine


async def main():
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text(
                    """
            SELECT c.avito_chat_id, m.created_at, m.sender_type,
                   left(coalesce(m.content,''), 180),
                   left(coalesce(i.title,''), 100)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            LEFT JOIN items i ON i.id = c.item_id
            WHERE m.created_at > now() - interval '5 days'
              AND (
                coalesce(i.title,'') ILIKE '%15%'
                OR coalesce(m.content,'') ILIKE '%15%'
                OR coalesce(c.context_json::text,'') ILIKE '%15%'
              )
              AND (
                coalesce(m.content,'') ILIKE '%чёрн%'
                OR coalesce(m.content,'') ILIKE '%черн%'
                OR coalesce(m.content,'') ILIKE '%black%'
                OR coalesce(i.title,'') ILIKE '%чёрн%'
                OR coalesce(i.title,'') ILIKE '%черн%'
                OR coalesce(i.title,'') ILIKE '%корпус%15%'
              )
            ORDER BY m.created_at DESC
            LIMIT 80
            """
                )
            )
        ).all()
        seen = set()
        for r in rows:
            if r[0] not in seen:
                seen.add(r[0])
                print("\n=== CHAT", r[0], "|", r[4], "===")
            print(r[1], r[2], r[3])


asyncio.run(main())
