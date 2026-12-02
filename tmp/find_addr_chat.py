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
                   left(coalesce(m.content,''), 220), coalesce(m.message_type,'')
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.created_at > now() - interval '24 hours'
              AND (
                m.content ILIKE '%ориентир по адресу%'
                OR m.content ILIKE '%Вот ориентир%'
                OR m.content ILIKE '%нет в городе%'
                OR m.content ILIKE '%понедельник%'
                OR m.content ILIKE '%Санкт-Петербург%'
                OR m.content ILIKE '%завтра%'
              )
            ORDER BY m.created_at DESC
            LIMIT 40
            """
                )
            )
        ).all()
        for r in rows:
            print("---", r[1], r[0], r[2], r[4])
            print(r[3])


asyncio.run(main())
