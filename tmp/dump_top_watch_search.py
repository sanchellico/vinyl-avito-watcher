#!/usr/bin/env python3
import asyncio
import os
import sys

sys.path.insert(0, "/root/price_bot")
os.chdir("/root/price_bot")

from merge_aw_ap import API_HASH, API_ID, TOP_PRICE_ID
from tg_client import make_client

NEEDLES = (
    "apple watch",
    "trail loop",
    "ocean band",
    "milanese",
    "alpine",
    "ultra 4",
    "ultra4",
    " u4 ",
    "aw u",
    "часы",
)


async def main():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    entity = await client.get_entity(TOP_PRICE_ID)
    print("title", getattr(entity, "title", ""))
    print("forum", getattr(entity, "forum", None))
    print("megagroup", getattr(entity, "megagroup", None))
    async for msg in client.iter_messages(TOP_PRICE_ID, limit=200):
        txt = (msg.message or "") 
        low = txt.lower()
        hit = [n for n in NEEDLES if n in low]
        if hit:
            print(f"HIT {msg.id} {hit} len={len(txt)}")
            for line in txt.splitlines():
                l = line.lower()
                if any(n in l for n in NEEDLES):
                    print(" ", line[:220])
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
