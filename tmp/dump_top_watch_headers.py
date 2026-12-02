#!/usr/bin/env python3
import asyncio
import os
import sys

sys.path.insert(0, "/root/price_bot")
os.chdir("/root/price_bot")

from merge_aw_ap import API_HASH, API_ID, TOP_PRICE_ID
from tg_client import make_client


async def main():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    n = 0
    async for msg in client.iter_messages(TOP_PRICE_ID, limit=80):
        txt = msg.text or ""
        head = (txt.split("\n")[0] if txt else "")[:100]
        flags = []
        if "ЧАСЫ" in txt[:400]:
            flags.append("CHASY")
        if "Apple Watch" in txt:
            flags.append("AW")
        if "Ultra 4" in txt or "Ultra4" in txt:
            flags.append("U4")
        date = msg.date.date().isoformat() if msg.date else ""
        print(f"{msg.id}\t{date}\t{','.join(flags)}\t{head}")
        n += 1
    print("count", n)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
