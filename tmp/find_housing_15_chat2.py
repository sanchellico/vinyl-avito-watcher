#!/usr/bin/env python3
import asyncio
import json
from sqlalchemy import text
from app.core.database import engine


async def main():
    async with engine.connect() as conn:
        rows2 = (
            await conn.execute(
                text(
                    """
            SELECT c.avito_chat_id, m.created_at, m.sender_type,
                   left(coalesce(m.content,''), 160),
                   left(coalesce(i.title, ''), 100),
                   left(coalesce(c.context_json::text, ''), 200)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            LEFT JOIN items i ON i.id = c.item_id
            WHERE m.created_at > now() - interval '5 days'
              AND (
                coalesce(i.title, '') ILIKE '%15%'
                OR coalesce(c.context_json::text, '') ILIKE '%15%'
                OR m.content ILIKE '%15%'
              )
              AND (
                coalesce(i.title, '') ILIKE '%корпус%'
                OR coalesce(i.title, '') ILIKE '%рам%'
                OR coalesce(c.context_json::text, '') ILIKE '%корпус%'
                OR coalesce(c.context_json::text, '') ILIKE '%рам%'
                OR m.content ILIKE '%корпус%'
                OR m.content ILIKE '%крышк%'
                OR m.content ILIKE '%рам%'
              )
            ORDER BY m.created_at DESC
            LIMIT 60
            """
                )
            )
        ).all()
        print("=== matches ===")
        seen = set()
        for r in rows2:
            cid = r[0]
            if cid not in seen:
                seen.add(cid)
                print("CHAT", cid, "| item:", r[4])
            print(" ", r[1], r[2], r[3])


asyncio.run(main())
