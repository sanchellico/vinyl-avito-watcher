#!/usr/bin/env python3
import asyncio
import os
import sys

sys.path.insert(0, "/root/price_bot")
os.chdir("/root/price_bot")

from merge_aw_ap import AMT_ID, API_HASH, API_ID, BIGBAG_ID
from tg_client import make_client


async def dump_channel(client, cid, label):
    print(f"\n######## {label} {cid}")
    n = 0
    async for msg in client.iter_messages(cid, limit=60):
        txt = msg.message or ""
        low = txt.lower()
        if "ultra 4" in low or "ultra4" in low or "apple watch" in low or "\nu4 " in low or low.startswith("u4"):
            print(f"--- {msg.id} {msg.date} len={len(txt)}")
            for line in txt.splitlines():
                l = line.lower()
                if "ultra" in l or "u4" in l or "apple watch" in l or "часы" in l:
                    print(line[:240])
            n += 1
    print(f"matched {n}")


async def main():
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    async for dialog in client.iter_dialogs(limit=80):
        title = dialog.title or ""
        low = title.lower()
        if any(k in low for k in ("топ", "top", "прайс", "price", "час", "watch", "amt", "big")):
            print(f"DIALOG {dialog.id} {title}")
    await dump_channel(client, BIGBAG_ID, "BIGBAG")
    await dump_channel(client, AMT_ID, "AMT")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
