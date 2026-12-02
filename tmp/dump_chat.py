#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine

CHAT = "u2i-lOBFneS8somTqU2q~DVqCw"


async def main():
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text(
                    """
            SELECT m.created_at, m.direction, m.sender_type, m.content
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
            who = "BOT" if r[2] == "BOT" else ("SELLER" if r[2] == "HUMAN" else "CLIENT")
            print(f"[{r[0]}] {who}: {r[3]}")
        print("TOTAL", len(rows))


asyncio.run(main())
