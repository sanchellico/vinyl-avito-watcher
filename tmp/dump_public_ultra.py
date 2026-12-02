#!/usr/bin/env python3
import asyncio
import os
import sys

sys.path.insert(0, "/root/price_bot")
os.chdir("/root/price_bot")

from merge_aw_ap import API_HASH, API_ID
from tg_client import make_client

DEST = -1004367295800


async def main():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    for mid in (55, 56, 57):
        msg = await client.get_messages(DEST, ids=mid)
        txt = (msg.message or "") if msg else ""
        print(f"\n===== {mid} len={len(txt)} edited={getattr(msg, 'edit_date', None)}")
        for line in txt.splitlines():
            if "ultra" in line.lower() or "Ultra" in line:
                print(line[:220])
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
