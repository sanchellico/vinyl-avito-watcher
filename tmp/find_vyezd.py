import asyncio
from sqlalchemy import text
from app.core.database import async_session_maker

ITEM_UUID = "1dc5d077-eae8-4097-a872-79bb9c92d2d3"
AVITO_ITEM = 1145048999


async def main():
    async with async_session_maker() as s:
        rows = (
            await s.execute(
                text(
                    """
            SELECT c.id, c.avito_chat_id, c.last_message_at, c.item_id
            FROM conversations c
            WHERE c.item_id = CAST(:item AS uuid)
               OR c.context_json::text ILIKE :pat
            ORDER BY c.last_message_at DESC NULLS LAST
            LIMIT 20
        """
                ),
                {"item": ITEM_UUID, "pat": f"%{AVITO_ITEM}%"},
            )
        ).fetchall()
        print("chats:")
        for r in rows:
            print(r)

        # also by title in recent messages mentioning выезд + repair context
        hits = (
            await s.execute(
                text(
                    """
            SELECT c.id, c.avito_chat_id, c.last_message_at, LEFT(m.content, 100)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.content ILIKE :q1
              AND (m.content ILIKE :q2 OR c.context_json::text ILIKE :pat)
            ORDER BY m.created_at DESC
            LIMIT 30
        """
                ),
                {
                    "q1": "%выезд%",
                    "q2": "%iphone%",
                    "pat": "%выезд%",
                },
            )
        ).fetchall()
        print("msg hits:")
        for r in hits:
            print(r)

        if not rows:
            # fallback: most recent conversation with item uuid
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
        print(f"messages ({len(msgs)}):")
        for m in msgs:
            print("---")
            print(m[0], m[1], m[2])
            print((m[3] or "")[:500])


asyncio.run(main())
