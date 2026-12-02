#!/usr/bin/env python3
import asyncio
from app.services.pending_reply_watch import (
    is_promise_text,
    is_resolved_text,
    find_stale_promises,
    build_reminder_text,
)

assert is_promise_text("Гляну на складе, чуть позже вернусь с ответом.")
assert is_promise_text("Уточню у мастера и чуть позже вернусь с ответом.")
assert is_promise_text("Хорошо, сейчас найду на складе и сообщу.")
assert not is_promise_text(
    "можете сами глянуть, если нажмёте кнопку купить с доставкой"
)
assert is_resolved_text("Да, глянул на складе — есть в наличии 100%.")
assert not is_resolved_text("Здравствуйте, чем могу помочь?")


async def main():
    stale = await find_stale_promises()
    print(f"stale_count={len(stale)}")
    for item in stale[:5]:
        print(
            item["chat_id"],
            item["age_hours"],
            "h |",
            (item["promise_text"] or "")[:60],
        )
        print(build_reminder_text(item)[:200])
        print("---")
    print("SMOKE OK")


asyncio.run(main())
