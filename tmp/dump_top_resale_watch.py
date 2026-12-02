#!/usr/bin/env python3
import asyncio
import os
import sys

sys.path.insert(0, "/root/price_bot")
os.chdir("/root/price_bot")

from merge_aw_ap import API_HASH, API_ID
from tg_client import make_client

CID = -1001963407298
IDS = [10, 13, 4789, 4790, 4792, 4021, 5018]


async def main():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    for mid in IDS:
        msg = await client.get_messages(CID, ids=mid)
        txt = msg.message or ""
        print(f"\n========== {mid} date={msg.date} edited={msg.edit_date} len={len(txt)}")
        for line in txt.splitlines():
            l = line.lower()
            if any(k in l for k in ("ultra", "watch", "milanese", "trail", "alpine", "ocean", "20/11")):
                print(line[:240])
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
