#!/usr/bin/env python3
import asyncio
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, "/tmp")
sys.path.insert(0, "/app")

from sqlalchemy import select, text
from import_avito_xlsx import parse_xlsx
from app.core.database import async_session_maker
from app.models import Item


async def main() -> None:
    listings = parse_xlsx(Path("/tmp/avito_autoload.xlsx"))
    ids = set(listings.keys())
    now = datetime.utcnow()
    deactivated = 0
    async with async_session_maker() as session:
        async with session.begin():
            result = await session.execute(select(Item).where(Item.is_active == 1))
            for row in result.scalars().all():
                if row.avito_item_id not in ids:
                    row.is_active = 0
                    row.updated_at = now
                    deactivated += 1
    async with async_session_maker() as session:
        r = await session.execute(text("select count(*), coalesce(sum(is_active),0) from items"))
        print(f"active_in_file={len(ids)} deactivated_stale={deactivated} after={r.fetchone()}")


if __name__ == "__main__":
    asyncio.run(main())
