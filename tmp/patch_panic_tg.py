#!/usr/bin/env python3
"""Wire /panic into Telegram admin webhook."""
from pathlib import Path

WH = Path("/root/avito-bot/app/api/webhook.py")
t = WH.read_text(encoding="utf-8")


def must(old, new, label):
    global t
    if old not in t:
        raise SystemExit(f"FAIL: {label}")
    t = t.replace(old, new, 1)


# Capture photo + helper after document =
must(
    '''        text = (update.message.text or update.message.caption or "").strip()
        document = update.message.document
''',
    '''        text = (update.message.text or update.message.caption or "").strip()
        document = update.message.document
        photos = update.message.photo or []
''',
    "photo var",
)

# Help line
must(
    '''                "/ad — генератор описания объявления Avito\\n"
                "/call — репетиция звонка по каталогу\\n"
                "/catalog — обновить базу объявлений (пришли .xlsx автозагрузки)\\n"
''',
    '''                "/ad — генератор описания объявления Avito\\n"
                "/panic — расшифровка panic-лога iPhone (фото / .ips / текст)\\n"
                "/call — репетиция звонка по каталогу\\n"
                "/catalog — обновить базу объявлений (пришли .xlsx автозагрузки)\\n"
''',
    "help panic",
)

HANDLER = '''
        elif text.startswith("/panic") or (
            document
            and (document.file_name or "").lower().endswith(
                (".ips", ".panic", ".log", ".txt", ".json")
            )
            and (
                text.startswith("/panic")
                or "panic" in (document.file_name or "").lower()
            )
        ) or (
            photos
            and (
                text.startswith("/panic")
                or await _redis.get(f"bot:panic_await:{user_id}")
            )
        ):
            from app.services.panic_decoder import (
                PANIC_HELP,
                decode_panic_file,
                decode_panic_image,
                decode_panic_text,
                looks_like_panic_text,
            )

            # bare /panic → wait for next photo/file
            if text.startswith("/panic") and not document and not photos:
                rest = text[len("/panic"):].strip()
                if rest and looks_like_panic_text(rest):
                    await _send(decode_panic_text(rest, source="текст"))
                elif rest and len(rest) > 40:
                    await _send(decode_panic_text(rest, source="текст"))
                else:
                    await _redis.setex(f"bot:panic_await:{user_id}", 600, "1")
                    await _send(PANIC_HELP + "\\n\\nЖду фото или файл в течение 10 минут.")
                return {"status": "ok"}

            await _send("⏳ Читаю panic-лог…")
            try:
                async with tg_async_client(timeout=60) as client:
                    file_id = None
                    fname = "panic.bin"
                    if photos:
                        file_id = photos[-1].file_id
                        fname = "panic.jpg"
                    elif document:
                        file_id = document.file_id
                        fname = document.file_name or "panic.bin"
                    if not file_id:
                        await _send(PANIC_HELP)
                        return {"status": "ok"}
                    gf = await client.get(
                        f"{api}/getFile", params={"file_id": file_id}
                    )
                    gf.raise_for_status()
                    file_path = (gf.json().get("result") or {}).get("file_path")
                    if not file_path:
                        raise RuntimeError(f"getFile empty: {gf.text[:300]}")
                    dl = await client.get(f"{api}/{file_path}")
                    if dl.status_code >= 400:
                        dl = await client.get(
                            f"https://tg-proxy.sanchellico.workers.dev/file/bot"
                            f"{settings.telegram_bot_token}/{file_path}"
                        )
                    dl.raise_for_status()
                    raw = dl.content

                await _redis.delete(f"bot:panic_await:{user_id}")
                if photos or (fname.lower().endswith(
                    (".png", ".jpg", ".jpeg", ".webp", ".heic", ".gif")
                )):
                    reply = await decode_panic_image(raw)
                else:
                    reply = await decode_panic_file(fname, raw)
                # Telegram hard limit ~4096
                if len(reply) > 4000:
                    reply = reply[:3900] + "\\n…"
                await _send(reply)
            except Exception as e:
                logger.error("panic_decode_failed", error=str(e))
                await _send(f"❌ Не разобрал лог: <code>{e}</code>")
            return {"status": "ok"}

'''

# Insert before /catalog
must(
    '''        elif text.startswith("/catalog"):
''',
    HANDLER + '''        elif text.startswith("/catalog"):
''',
    "wire panic handler",
)

WH.write_text(t, encoding="utf-8")
print("OK webhook")
