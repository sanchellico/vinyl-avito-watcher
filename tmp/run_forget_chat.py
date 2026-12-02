#!/usr/bin/env python3
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.services.chat_history_reset import forget_avito_chat

CHAT = "u2i-jDV8ouverROG~xKp6ToTHg"


async def main():
    engine = create_async_engine(settings.DATABASE_URL)
    Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as s:
        print(await forget_avito_chat(s, CHAT))


asyncio.run(main())