import asyncio
from sqlalchemy import text
from app.core.database import async_session_maker


async def main():
    async with async_session_maker() as s:
        items = (
            await s.execute(
                text(
                    """
            SELECT id, avito_item_id, title FROM items
            WHERE title ILIKE :q OR description ILIKE :q2
            ORDER BY updated_at DESC NULLS LAST
            LIMIT 15
        """
                ),
                {"q": "%диагност%", "q2": "%panic-full%"},
            )
        ).fetchall()
        print("items:")
        for r in items:
            print(r)

        rows = (
            await s.execute(
                text(
                    """
            SELECT c.id, c.avito_chat_id, c.last_message_at, c.item_id
            FROM conversations c
            JOIN items i ON i.id = c.item_id
            WHERE i.title ILIKE :q OR i.description ILIKE :q2
            ORDER BY c.last_message_at DESC NULLS LAST
            LIMIT 10
        """
                ),
                {"q": "%диагност%", "q2": "%panic-full%"},
            )
        ).fetchall()
        print("chats:")
        for r in rows:
            print(r)

        if not rows:
            # fallback by message content
            hits = (
                await s.execute(
                    text(
                        """
                SELECT c.id, c.avito_chat_id, c.last_message_at, LEFT(m.content, 100)
                FROM messages m
                JOIN conversations c ON c.id = m.conversation_id
                WHERE m.content ILIKE :q
                ORDER BY m.created_at DESC
                LIMIT 20
            """
                    ),
                    {"q": "%panic%"},
                )
            ).fetchall()
            print("panic msg hits:")
            for r in hits:
                print(r)
            return

        conv_id = rows[0][0]
        chat = rows[0][1]
        print("DUMP", chat, conv_id)
        msgs = (
            await s.execute(
                text(
                    """
            SELECT created_at, direction, sender_type, content
            FROM messages
            WHERE conversation_id = :cid
            ORDER BY created_at ASC
        """
                ),
                {"cid": str(conv_id)},
            )
        ).fetchall()
        for m in msgs:
            print("---")
            print(m[0], m[1], m[2])
            print((m[3] or "")[:600])


asyncio.run(main())
