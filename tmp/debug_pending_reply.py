#!/usr/bin/env python3
import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload
from app.core.database import async_session_maker
from app.models import Conversation, Message
from app.services.pending_reply_watch import is_promise_text, is_resolved_text


async def main():
    now = datetime.utcnow()
    since = now - timedelta(hours=48)
    print("now", now, "since", since)
    async with async_session_maker() as session:
        # status values
        r = await session.execute(
            text(
                "SELECT status, count(*) FROM conversations "
                "WHERE last_message_at >= NOW() - INTERVAL '48 hours' "
                "GROUP BY status"
            )
        )
        print("status counts", list(r))

        conv_rows = await session.execute(
            select(Conversation)
            .options(selectinload(Conversation.user), selectinload(Conversation.item))
            .where(Conversation.last_message_at >= since)
        )
        conversations = list(conv_rows.scalars().all())
        print("convs", len(conversations))

        found_promises = 0
        samples = []
        for conv in conversations:
            msg_rows = await session.execute(
                select(Message)
                .where(Message.conversation_id == conv.id)
                .where(Message.created_at >= since)
                .order_by(Message.created_at.asc())
            )
            messages = list(msg_rows.scalars().all())
            promise_msg = None
            promise_idx = -1
            for i, m in enumerate(messages):
                if (m.direction or "").upper() != "OUT":
                    continue
                st = (m.sender_type or "").upper()
                if st not in ("BOT", "HUMAN"):
                    continue
                if is_promise_text(m.content or ""):
                    promise_msg = m
                    promise_idx = i
                    found_promises += 1
            if not promise_msg:
                continue
            age = (now - promise_msg.created_at.replace(tzinfo=None)).total_seconds()
            closed = False
            closer = None
            for m in messages[promise_idx + 1 :]:
                if (m.direction or "").upper() != "OUT":
                    continue
                st = (m.sender_type or "").upper()
                content = m.content or ""
                if st == "HUMAN":
                    if is_promise_text(content) and not is_resolved_text(content):
                        continue
                    if content.strip() in ("_", "..", "…"):
                        continue
                    closed = True
                    closer = ("HUMAN", content[:60])
                    break
                if st == "BOT" and is_resolved_text(content):
                    closed = True
                    closer = ("BOT", content[:60])
                    break
            samples.append(
                {
                    "chat": conv.avito_chat_id,
                    "status": conv.status,
                    "age_h": round(age / 3600, 1),
                    "promise": (promise_msg.content or "")[:70],
                    "closed": closed,
                    "closer": closer,
                    "last_msg_at": conv.last_message_at,
                }
            )

        print("promise_hits_across_msgs", found_promises)
        print("chats_with_latest_promise", len(samples))
        for s in sorted(samples, key=lambda x: -x["age_h"])[:12]:
            print(s)


asyncio.run(main())
