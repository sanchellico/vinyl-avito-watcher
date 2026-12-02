#!/usr/bin/env python3
"""Install pending_reply_watch service and wire background task in main.py."""
from pathlib import Path
import shutil

SRC = Path("/tmp/pending_reply_watch.py")
DST = Path("/root/avito-bot/app/services/pending_reply_watch.py")
MAIN = Path("/root/avito-bot/app/main.py")

shutil.copyfile(SRC, DST)
print("OK copied service")

text = MAIN.read_text(encoding="utf-8")

old_task = '''async def avito_subscription_watch_task():
    """Probe Avito messenger API so a lapsed Максимальная tariff is noticed."""
    from app.services.avito_subscription_watch import probe_once

    await asyncio.sleep(40)
    while True:
        try:
            await probe_once()
        except Exception as e:
            logger.error("avito_subscription_watch_error", error=str(e))
        await asyncio.sleep(30 * 60)
'''

new_task = '''async def avito_subscription_watch_task():
    """Probe Avito messenger API so a lapsed Максимальная tariff is noticed."""
    from app.services.avito_subscription_watch import probe_once

    await asyncio.sleep(40)
    while True:
        try:
            await probe_once()
        except Exception as e:
            logger.error("avito_subscription_watch_error", error=str(e))
        await asyncio.sleep(30 * 60)


async def pending_reply_watch_loop():
    """Remind in Telegram when «вернусь с ответом» hangs >5h without seller reply."""
    from app.services.pending_reply_watch import pending_reply_watch_task

    await pending_reply_watch_task()
'''

if old_task not in text:
    raise SystemExit("FAIL: avito_subscription_watch_task block not found")
if "pending_reply_watch_loop" in text:
    print("main already has pending_reply_watch_loop")
else:
    text = text.replace(old_task, new_task)
    print("OK added pending_reply_watch_loop")

old_life = '''    refresh_task = asyncio.create_task(token_refresh_task())
    logger.info("token_refresh_task_started")
    sub_task = asyncio.create_task(avito_subscription_watch_task())
    logger.info("avito_subscription_watch_started")

    yield
    
    # Shutdown
    refresh_task.cancel()
    sub_task.cancel()
    try:
        await refresh_task
    except asyncio.CancelledError:
        pass
    try:
        await sub_task
    except asyncio.CancelledError:
        pass
'''

new_life = '''    refresh_task = asyncio.create_task(token_refresh_task())
    logger.info("token_refresh_task_started")
    sub_task = asyncio.create_task(avito_subscription_watch_task())
    logger.info("avito_subscription_watch_started")
    promise_task = asyncio.create_task(pending_reply_watch_loop())
    logger.info("pending_reply_watch_started")

    yield
    
    # Shutdown
    refresh_task.cancel()
    sub_task.cancel()
    promise_task.cancel()
    try:
        await refresh_task
    except asyncio.CancelledError:
        pass
    try:
        await sub_task
    except asyncio.CancelledError:
        pass
    try:
        await promise_task
    except asyncio.CancelledError:
        pass
'''

if "pending_reply_watch_started" in text:
    print("lifespan already wired")
elif old_life not in text:
    raise SystemExit("FAIL: lifespan block not found")
else:
    text = text.replace(old_life, new_life)
    print("OK lifespan wired")

MAIN.write_text(text, encoding="utf-8")
print("DONE")
