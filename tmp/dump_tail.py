import asyncio
from sqlalchemy import text
from app.core.database import async_session_maker

CID = "78d71e3b-8e60-4b02-9af5-c6dd47c9e8db"


async def main():
    async with async_session_maker() as s:
        msgs = (
            await s.execute(
                text(
                    """
            SELECT created_at, direction, sender_type, content
            FROM messages
            WHERE conversation_id = :cid
              AND created_at >= '2026-11-25 21:00:00'
            ORDER BY created_at ASC
        """
                ),
                {"cid": CID},
            )
        ).fetchall()
        for m in msgs:
            print(f"{m[0]} | {m[1]} {m[2]}")
            print(m[3])
            print()


asyncio.run(main())
