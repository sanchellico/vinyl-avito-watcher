#!/usr/bin/env python3
"""Install rating review service + schedule every 4 days at 23:00 MSK + /review."""
from pathlib import Path

ROOT = Path("/root/avito-bot")
SRC = Path("/tmp/rating_review_service.py")
DST = ROOT / "app/services/rating_review_service.py"

if not SRC.is_file():
    raise SystemExit(f"missing {SRC}")
DST.write_text(SRC.read_text(encoding="utf-8"), encoding="utf-8")
print("OK wrote rating_review_service.py")

main = ROOT / "app/main.py"
mt = main.read_text(encoding="utf-8")

loop_fn = '''
async def rating_review_watch_loop():
    """Every 4 days at 23:00 MSK — LLM review of dialogue ratings → Telegram."""
    from app.services.rating_review_service import rating_review_watch_task

    await rating_review_watch_task()


'''

if "rating_review_watch_loop" not in mt:
    anchor = "async def pending_reply_watch_loop():"
    if anchor not in mt:
        raise SystemExit("pending_reply_watch_loop not found in main.py")
    # insert after pending_reply_watch_loop block
    end = mt.find("async def _sync_telegram_commands():")
    if end < 0:
        raise SystemExit("_sync_telegram_commands not found")
    mt = mt[:end] + loop_fn + mt[end:]
    print("OK main loop fn")
else:
    print("SKIP main loop fn")

old_start = """    promise_task = asyncio.create_task(pending_reply_watch_loop())
    logger.info("pending_reply_watch_started")

    yield
"""
new_start = """    promise_task = asyncio.create_task(pending_reply_watch_loop())
    logger.info("pending_reply_watch_started")
    rating_task = asyncio.create_task(rating_review_watch_loop())
    logger.info("rating_review_watch_started")

    yield
"""
if "rating_review_watch_started" not in mt:
    if old_start not in mt:
        raise SystemExit("lifespan start anchor not found")
    mt = mt.replace(old_start, new_start, 1)
    print("OK main start task")
else:
    print("SKIP main start")

old_stop = """    promise_task.cancel()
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
    logger.info("application_stopped")
"""
new_stop = """    promise_task.cancel()
    rating_task.cancel()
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
    try:
        await rating_task
    except asyncio.CancelledError:
        pass
    logger.info("application_stopped")
"""
if "await rating_task" not in mt:
    if old_stop not in mt:
        raise SystemExit("lifespan stop anchor not found")
    mt = mt.replace(old_stop, new_stop, 1)
    print("OK main stop task")
else:
    print("SKIP main stop")

main.write_text(mt, encoding="utf-8")

# --- webhook help + /review ---
wh = ROOT / "app/api/webhook.py"
wt = wh.read_text(encoding="utf-8")

old_help = (
    '"/dialogues — последние оценённые диалоги\\n"\n'
    '                "/export — выгрузить последние чаты в текстовые файлы\\n"\n'
)
new_help = (
    '"/dialogues — последние оценённые диалоги\\n"\n'
    '                "/review — разбор оценок (плохое vs отличное) сейчас\\n"\n'
    '                "(авто: каждые 4 дня в 23:00 МСК)\\n"\n'
    '                "/export — выгрузить последние чаты в текстовые файлы\\n"\n'
)
if "/review — разбор" not in wt:
    if old_help not in wt:
        raise SystemExit("help block not found")
    wt = wt.replace(old_help, new_help, 1)
    print("OK help")
else:
    print("SKIP help")

review_handler = r'''
        elif text.startswith("/review") or text.startswith("/rating_report"):
            from app.services.rating_review_service import run_rating_review

            await _send("⏳ Смотрю оценки диалогов и готовлю разбор…")
            try:
                stats = await run_rating_review(force=True)
                await _send(
                    "✅ Разбор отправлен.\n"
                    f"Плохих: {stats.get('bad')} · "
                    f"средних: {stats.get('mid')} · "
                    f"отличных: {stats.get('good')}"
                )
            except Exception as e:
                await _send(f"❌ Не удалось сделать разбор: {e}")
'''

if 'text.startswith("/review")' not in wt:
    anchor = '        elif text.startswith("/dialogues"):'
    if anchor not in wt:
        raise SystemExit("/dialogues handler not found")
    wt = wt.replace(anchor, review_handler + "\n" + anchor, 1)
    print("OK /review handler")
else:
    print("SKIP /review handler")

wh.write_text(wt, encoding="utf-8")
print("DONE")
