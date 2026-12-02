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
    async for msg in client.iter_messages(TOP_PRICE_ID, limit=30):
        txt = msg.message or msg.text or ""
        low = txt.lower()
        keys = [k for k in ("watch", "ultra", "час", "apple", "s12", "milanese") if k in low]
        doc = ""
        if msg.document:
            doc = getattr(msg.document, "mime_type", "") or "doc"
        print(
            f"id={msg.id} len={len(txt)} media={msg.media.__class__.__name__ if msg.media else '-'} "
            f"doc={doc} keys={keys}"
        )
        if msg.id in (1454, 1395, 1406, 1396):
            print(repr(txt[:500]))
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
