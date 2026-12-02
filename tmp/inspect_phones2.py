#!/usr/bin/env python3
import asyncio
from sqlalchemy import text, select, func
from app.core.database import async_session_maker
from app.models import Item


async def main():
    async with async_session_maker() as s:
        r = await s.execute(
            select(Item.category, func.count())
            .where(Item.is_active == True)  # noqa: E712
            .group_by(Item.category)
            .order_by(func.count().desc())
        )
        print("--- categories ---")
        for row in r:
            print(row)

        r = await s.execute(
            select(Item.title, Item.price_rub, Item.category)
            .where(Item.is_active == True)  # noqa: E712
            .where(Item.title.ilike("%iPhone 14 Pro Max%"))
            .limit(20)
        )
        print("--- 14 Pro Max ---")
        for row in r:
            print(row)

        r = await s.execute(
            select(Item.title, Item.price_rub, Item.category)
            .where(Item.is_active == True)  # noqa: E712
            .where(Item.category.ilike("%телефон%"))
            .order_by(Item.price_rub.desc())
            .limit(15)
        )
        print("--- category телефон ---")
        for row in r:
            print(row)


asyncio.run(main())
