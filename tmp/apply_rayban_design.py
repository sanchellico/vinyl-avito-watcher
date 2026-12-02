"""Edit the live Ray-Ban post in place. No new channel message."""
import asyncio
import re
import sys

sys.path.insert(0, "/root/price_bot")
from tg_client import make_client
from channel_posts import DEST_ID, MSG_RAYBAN

API_ID = 30002618
API_HASH = open("/root/price_bot/merge_rayban.py", encoding="utf-8").read().split('API_HASH = "', 1)[1].split('"', 1)[0]


def style_rayban_line(model: str, price: str) -> str:
    name = re.sub(r"^(?:Ray-Ban Meta\s+)+", "", model.strip(), flags=re.I)
    name = re.sub(r"^Ray[- ]?Ban\s+", "", name, flags=re.I).strip()
    parts = re.match(
        r"^(?P<model>.+?)\s+Gen\s+(?P<gen>\d+)\s+(?P<rest>.+?)\s+(?P<size>[SML])$",
        name,
    )
    if not parts:
        raise SystemExit(f"line does not match layout: {model}")
    return (
        f"**{parts.group('model')} Gen {parts.group('gen')}** "
        f"{parts.group('rest')} **{parts.group('size')}** **{price} ₽**"
    )


def restyle(text: str) -> str:
    lines = ["**Ray-Ban Meta**", "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬"]
    for raw in text.splitlines():
        if "Gen" not in raw:
            continue
        body = raw.strip().strip("*").strip()
        match = re.search(r"(\d{1,3}(?:\.\d{3})+)\s*₽?\s*$", body)
        if not match:
            raise SystemExit(f"price missing: {raw}")
        lines.append(style_rayban_line(body[: match.start()].strip(), match.group(1)))
    if len(lines) < 3:
        raise SystemExit("no Ray-Ban rows")
    return "\n".join(lines)


async def main() -> None:
    client = make_client("/root/price_bot/price_updater_session", API_ID, API_HASH)
    await client.connect()
    msg = await client.get_messages(DEST_ID, ids=MSG_RAYBAN)
    if not msg or not msg.message:
        raise SystemExit("rayban post missing")
    text = restyle(msg.message)
    print(text, flush=True)
    await client.edit_message(DEST_ID, MSG_RAYBAN, text, parse_mode="md")
    fresh = await client.get_messages(DEST_ID, ids=MSG_RAYBAN)
    body = fresh.message or ""
    bold_prices = [
        body[e.offset : e.offset + e.length]
        for e in (fresh.entities or [])
        if "₽" in body[e.offset : e.offset + e.length]
    ]
    print(f"edited {MSG_RAYBAN} bold_prices={len(bold_prices)}", flush=True)
    if len(bold_prices) != len(text.splitlines()) - 2:
        raise SystemExit("bold price count mismatch")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
