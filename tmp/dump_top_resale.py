#!/usr/bin/env python3
import asyncio
import os
import sys

sys.path.insert(0, "/root/price_bot")
os.chdir("/root/price_bot")

from merge_aw_ap import API_HASH, API_ID
from tg_client import make_client

CID = -1001963407298


async def main():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    entity = await client.get_entity(CID)
    print("title", getattr(entity, "title", ""), "forum", getattr(entity, "forum", None))
    n = 0
    async for msg in client.iter_messages(CID, limit=80):
        txt = msg.message or ""
        head = (txt.split("\n")[0] if txt else "")[:90]
        low = txt.lower()
        flag = ""
        if "ultra" in low or "watch" in low or "час" in low:
            flag = "WATCH"
        print(f"{msg.id}\t{msg.date.date() if msg.date else ''}\t{flag}\tlen={len(txt)}\t{head}")
        n += 1
        if flag and ("ultra 4" in low or "u4" in low or "apple watch" in low):
            print("---- body lines ----")
            for line in txt.splitlines():
                l = line.lower()
                if "ultra" in l or "u4" in l or "watch" in l:
                    print(line[:240])
    print("count", n)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
