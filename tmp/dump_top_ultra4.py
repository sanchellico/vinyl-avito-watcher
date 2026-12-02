#!/usr/bin/env python3
import asyncio
import os
import re
import sys

sys.path.insert(0, "/root/price_bot")
os.chdir("/root/price_bot")

from merge_aw_ap import API_HASH, API_ID, TOP_PRICE_ID
from tg_client import make_client


async def main():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    async for msg in client.iter_messages(TOP_PRICE_ID, limit=50):
        txt = msg.text or ""
        if not txt:
            continue
        hits = []
        for line in txt.splitlines():
            if re.search(r"ultra\s*4|\bu4\b|apple watch|часы", line, re.I):
                hits.append(line[:220])
        if hits:
            print(f"===== MSG {msg.id} hits={len(hits)} len={len(txt)} =====")
            for line in hits[:80]:
                print(line)
            if len(hits) > 80:
                print(f"... {len(hits)-80} more")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
