#!/usr/bin/env python3
import asyncio
from app.core.database import async_session_maker
from app.services.chat_history_reset import forget_avito_chat

CHATS = [
    "u2i-lo5iRORCjJ~QpBpH8m3nPw",  # выезд test
    "u2i-FsZOKDlxPM_S5qX5yA99CA",  # 12 Pro Max closed test
]


async def main():
    async with async_session_maker() as session:
        for chat in CHATS:
            info = await forget_avito_chat(session, chat)
            print(chat, info)


asyncio.run(main())
