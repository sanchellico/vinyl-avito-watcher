#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine


async def main():
    async with engine.connect() as conn:
        # Find conversations tied to 15 Plus housing / рама
        rows = (
            await conn.execute(
                text(
                    """
            SELECT c.avito_chat_id, c.updated_at,
                   left(coalesce(c.item_title, i.title, ''), 120) AS title,
                   (
                     SELECT left(m.content, 80)
                     FROM messages m
                     WHERE m.conversation_id = c.id
                     ORDER BY m.created_at DESC LIMIT 1
                   ) AS last_msg
            FROM conversations c
            LEFT JOIN items i ON i.avito_id = c.item_avito_id
            WHERE c.updated_at > now() - interval '7 days'
              AND (
                coalesce(c.item_title, '') ILIKE '%15%плюс%'
                OR coalesce(c.item_title, '') ILIKE '%15%plus%'
                OR coalesce(c.item_title, '') ILIKE '%15+%'
                OR coalesce(i.title, '') ILIKE '%15%плюс%'
                OR coalesce(i.title, '') ILIKE '%15%plus%'
                OR coalesce(i.title, '') ILIKE '%корпус%15%'
                OR coalesce(i.title, '') ILIKE '%рама%15%'
              )
              AND (
                coalesce(c.item_title, i.title, '') ILIKE '%корпус%'
                OR coalesce(c.item_title, i.title, '') ILIKE '%рама%'
                OR coalesce(c.item_title, i.title, '') ILIKE '%крышк%'
              )
            ORDER BY c.updated_at DESC
            LIMIT 30
            """
                )
            )
        ).all()
        print("=== by title ===")
        for r in rows:
            print(r[1], r[0], "|", r[2], "|", r[3])

        # Also by message content: замена корпуса / задней крышки recently
        rows2 = (
            await conn.execute(
                text(
                    """
            SELECT DISTINCT c.avito_chat_id, max(m.created_at) AS last_at,
                   left(coalesce(c.item_title, ''), 100)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.created_at > now() - interval '3 days'
              AND m.sender_type = 'USER'
              AND (
                m.content ILIKE '%замен%корпус%'
                OR m.content ILIKE '%корпус%замен%'
                OR m.content ILIKE '%задн%крыш%'
                OR m.content ILIKE '%крышк%замен%'
                OR m.content ILIKE '%сколько%корпус%'
                OR m.content ILIKE '%замена корпуса%'
              )
            GROUP BY c.avito_chat_id, c.item_title
            ORDER BY last_at DESC
            LIMIT 20
            """
                )
            )
        ).all()
        print("\n=== by message ===")
        for r in rows2:
            print(r[1], r[0], "|", r[2])


asyncio.run(main())
