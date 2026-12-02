#!/usr/bin/env python3
import asyncio
from sqlalchemy import text, select
from app.core.database import async_session_maker
from app.models import Item


async def main():
    async with async_session_maker() as s:
        cols = list(Item.__table__.columns.keys())
        print("cols", cols)
        r = await s.execute(
            select(Item.title, Item.price)
            .where(Item.is_active == True)  # noqa: E712
            .where(Item.title.ilike("%iPhone 14 Pro Max%"))
            .limit(20)
        )
        print("--- 14 Pro Max titles ---")
        for row in r:
            print(row)

        r = await s.execute(
            text(
                r"""
            SELECT title, price FROM items
            WHERE is_active AND title ILIKE '%iPhone%'
              AND title !~* 'дисплей|экран|аккумулятор|акб|камер|корпус|шлейф|крышк|плата|разъем|стекл|тачскрин|динамик|вибро|антенн|кнопк'
            ORDER BY price DESC NULLS LAST
            LIMIT 25
            """
            )
        )
        print("--- phone-like ---")
        for row in r:
            print(row)


asyncio.run(main())
