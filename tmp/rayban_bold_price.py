import asyncio
import re

from tg_client import make_client
import merge_rayban as m

TECH = -1004387129714
MID = 2830


def style(raw: str) -> str:
    body = raw.strip()
    price_match = re.search(r"(\d{1,3}(?:\.\d{3})+)\s*₽?\s*$", body)
    if not price_match:
        return raw
    price = price_match.group(1)
    name = body[: price_match.start()].strip()
    parts = re.match(
        r"^(?P<model>.+?)\s+Gen\s+(?P<gen>\d+)\s+(?P<rest>.+?)\s+(?P<size>[SML])$",
        name,
    )
    if not parts:
        return raw
    return (
        f"**{parts.group('model')} Gen {parts.group('gen')}** "
        f"{parts.group('rest')} **{parts.group('size')}** **{price} ₽**"
    )


async def main() -> None:
    client = make_client("/root/price_bot/price_updater_session", m.API_ID, m.API_HASH)
    await client.connect()
    msg = await client.get_messages(TECH, ids=MID)
    lines = ["**Ray-Ban Meta**", "▬▬▬▬▬▬▬▬▬▬▬▬▬▬▬"]
    for raw in (msg.message or "").splitlines():
        if "Gen" not in raw:
            continue
        lines.append(style(raw))
    text = "\n".join(lines)
    print(text, flush=True)
    await client.edit_message(TECH, MID, text, parse_mode="md")
    fresh = await client.get_messages(TECH, ids=MID)
    body = fresh.message or ""
    bold_prices = [
        body[e.offset : e.offset + e.length]
        for e in (fresh.entities or [])
        if "₽" in body[e.offset : e.offset + e.length]
    ]
    print("bold prices", len(bold_prices), bold_prices[0] if bold_prices else "", flush=True)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
