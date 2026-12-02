#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine

CHATS = [
    "u2i-k9azVhgf4sw5h9ISN1P_8w",
]


async def main():
    async with engine.connect() as conn:
        # find chats mentioning 13 pro max camera today
        rows = (
            await conn.execute(
                text(
                    """
            SELECT DISTINCT c.avito_chat_id, COALESCE(i.title,'')
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            LEFT JOIN items i ON i.id = c.item_id
            WHERE m.created_at > now() - interval '2 days'
              AND (
                m.content ILIKE '%13%pro%max%'
                OR m.content ILIKE '%13 про макс%'
                OR m.content ILIKE '%13 Pro Max%'
              )
            """
                )
            )
        ).all()
        print("chats:", rows)

        for cid, title in rows:
            print(f"\n======== {cid} | {title[:60]} ========")
            msgs = (
                await conn.execute(
                    text(
                        """
                SELECT m.created_at, m.sender_type, m.content
                FROM messages m
                JOIN conversations c ON c.id = m.conversation_id
                WHERE c.avito_chat_id = :cid
                  AND m.created_at > now() - interval '2 days'
                ORDER BY m.created_at
                """
                    ),
                    {"cid": cid},
                )
            ).all()
            for r in msgs:
                print(f"[{r[0]}] {r[1]}: {(r[2] or '')[:400]}")


asyncio.run(main())
