#!/usr/bin/env python3
"""Add ₽ to existing DeviceMe price posts (edit only) and preview a Ray-Ban layout.

The new Ray-Ban layout is posted once, silently, into DeviceMe price sync.
The public price channel keeps the current Ray-Ban layout until it is approved.
"""

from __future__ import annotations

import asyncio
import re
import sys

sys.path.insert(0, "/root/price_bot")
from tg_client import make_client
from channel_posts import DEST_ID, MSG_RAYBAN

API_ID = 30002618
API_HASH = "c51c73ce98cfa1355b19ef9c0eb6bac0"
TECH_ID = -1004387129714  # DeviceMe price sync

PRICE_IDS = [
    55, 56, 59, 61, 62, 63, 64, 65, 66, 67, 91, 116, 117,
]

DOTTED = re.compile(r"(\d{1,3}(?:\.\d{3})+)(\s*\**\s*)$")
SPACED = re.compile(
    r"(\d{1,3}(?:[ \u00a0]\d{3})+)(\s*(?:\([^)]*\))?\s*)$"
)
FLAG = re.compile(r"[\U0001F1E0-\U0001F1FF]")


def add_rub_line(line: str) -> str:
    if "₽" in line:
        return line
    match = DOTTED.search(line)
    if match:
        return line[: match.start(1)] + match.group(1) + " ₽" + match.group(2)
    if FLAG.search(line) or re.search(r"ASIS|Asis|CPO", line):
        match = SPACED.search(line)
        if match:
            return line[: match.start(1)] + match.group(1) + " ₽" + match.group(2)
    return line


def add_rub_text(text: str) -> str:
    return "\n".join(add_rub_line(line) for line in text.split("\n"))


def style_rayban_line(raw: str) -> str:
    """Drop the repeated brand, bold model+generation, size, and the price."""
    body = raw.strip().strip("*").strip()
    price_match = re.search(r"(\d{1,3}(?:\.\d{3})+)\s*₽?\s*$", body)
    if not price_match:
        return raw
    price = price_match.group(1)
    name = body[: price_match.start()].strip()
    name = re.sub(r"^(?:Ray-Ban Meta\s+)+", "", name, flags=re.I)
    name = re.sub(r"^Ray[- ]?Ban\s+", "", name, flags=re.I)
    parts = re.match(
        r"^(?P<model>.+?)\s+Gen\s+(?P<gen>\d+)\s+(?P<rest>.+?)\s+(?P<size>[SML])$",
        name,
    )
    if not parts:
        return f"{name} {price} ₽"
    return (
        f"**{parts.group('model')} Gen {parts.group('gen')}** "
        f"{parts.group('rest')} **{parts.group('size')}** **{price} ₽**"
    )


def preview_from_current(text: str) -> str:
    lines = ["**Ray-Ban Meta**", "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬"]
    for raw in text.split("\n"):
        if "Gen" not in raw:
            continue
        lines.append(style_rayban_line(raw))
    return "\n".join(lines)


def patch_sources() -> None:
    """Keep the ruble sign when the scheduled merge rewrites the posts."""
    from pathlib import Path

    root = Path("/root/price_bot")

    def sub(name: str, old: str, new: str, label: str) -> None:
        file = root / name
        src = file.read_text()
        if old not in src:
            if new in src:
                print(f"already {label}", flush=True)
                return
            raise SystemExit(f"missing anchor: {label}")
        file.write_text(src.replace(old, new))
        print(f"patched {label}", flush=True)

    sub(
        "merge_rayban.py",
        'disp = f"{model} {fmt}"',
        'disp = f"{model} {fmt} ₽"',
        "rayban price",
    )
    sub(
        "price_bot.py",
        "return prefix + formatted",
        "return prefix + formatted + ' ₽'",
        "amt price",
    )
    sub(
        "price_bot.py",
        'return f"{new_price:,}".replace(\',\', \' \')',
        'return f"{new_price:,}".replace(\',\', \' \') + \' ₽\'',
        "bigbag price",
    )
    sub(
        "price_bot.py",
        r"(?=\s*(?:ASIS|Asis|CPO|\(|$))",
        r"(?=\s*(?:₽\s*)?(?:ASIS|Asis|CPO|\(|$))",
        "ucenka fingerprint",
    )
    for name in ("merge_aw_ap.py", "merge_dyson.py", "merge_ipad_mac.py"):
        sub(name, "{fmt}", "{fmt} ₽", name)
        text = (root / name).read_text().replace("{fmt} ₽ ₽", "{fmt} ₽")
        (root / name).write_text(text)

    older = root / "merge_iphone_older.py"
    older_src = older.read_text()
    old = 'f"{model_part} {flags}{formatted}"'
    new = 'f"{model_part} {flags}{formatted} ₽"'
    if old not in older_src:
        if new in older_src:
            print("already older iphone", flush=True)
        else:
            raise SystemExit("missing older iphone display")
    else:
        older.write_text(older_src.replace(old, new))
        print("patched older iphone", flush=True)

    iphone = root / "merge_iphone.py"
    src = iphone.read_text()
    # Only the line that places the price into the visible row.
    needle = None
    for line in src.splitlines():
        if "formatted" in line and "display" in line and "₽" not in line:
            needle = line
            break
    if needle is None:
        if "formatted} ₽" in src:
            print("already merge_iphone", flush=True)
        else:
            raise SystemExit("missing merge_iphone display line")
    else:
        iphone.write_text(src.replace(needle, needle.replace("{formatted}", "{formatted} ₽"), 1))
        print("patched merge_iphone", flush=True)


async def main() -> None:
    patch_sources()
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    print("connected", flush=True)

    current = await client.get_messages(DEST_ID, ids=MSG_RAYBAN)
    if not current or not current.text:
        raise SystemExit("rayban post missing")
    preview = preview_from_current(current.text)
    print("--- PREVIEW ---", flush=True)
    print(preview, flush=True)
    sent = await client.send_message(TECH_ID, preview, silent=True)
    print(f"preview msg {sent.id} in tech channel", flush=True)

    for mid in PRICE_IDS:
        msg = await client.get_messages(DEST_ID, ids=mid)
        if not msg or not msg.text:
            print(f"skip empty {mid}", flush=True)
            continue
        updated = add_rub_text(msg.text)
        if updated == msg.text:
            print(f"unchanged {mid}", flush=True)
            continue
        await client.edit_message(DEST_ID, mid, updated)
        print(f"edited {mid}", flush=True)
        await asyncio.sleep(0.8)

    await client.disconnect()
    print("done", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
