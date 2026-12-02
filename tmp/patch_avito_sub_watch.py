#!/usr/bin/env python3
"""Install Avito tariff-lapse watcher on the server."""
from pathlib import Path

ROOT = Path("/root/avito-bot")

(ROOT / "app/services/avito_subscription_watch.py").write_text(
    '''"""Detect Avito messenger-tariff lapse and notify Telegram admins.

The messenger API (read chats / send replies) is part of the Avito
"Максимальная" subscription. When it ends, Avito answers 402
(sometimes 403 with a tariff message). Incoming webhooks also stop,
so the bot looks dead. This watcher probes the chats endpoint and
also records failures from send/read calls.
"""
from __future__ import annotations

import re
import time

import structlog

logger = structlog.get_logger()

STATE_KEY = "bot:avito_sub:state"
ALERT_TS_KEY = "bot:avito_sub:alert_ts"
REMIND_SEC = 6 * 3600

_SUB_RE = re.compile(
    r"подписк|тариф|максимальн|payment required|messenger",
    re.IGNORECASE,
)


def is_subscription_block(status: int, body: str) -> bool:
    if status == 402:
        return True
    if status in (400, 403) and _SUB_RE.search(body or ""):
        return True
    return False


def _redis():
    import redis
    from app.core.config import get_settings

    return redis.from_url(get_settings().REDIS_URL, decode_responses=True)


async def _notify(text: str) -> None:
    from app.core.config import get_settings
    from app.core.tg_http import tg_async_client

    settings = get_settings()
    if not settings.telegram_bot_token:
        return
    admins = [
        x.strip()
        for x in (settings.telegram_admin_ids or "").split(",")
        if x.strip()
    ]
    api = (
        "https://tg-proxy.sanchellico.workers.dev/bot"
        + settings.telegram_bot_token
        + "/sendMessage"
    )
    async with tg_async_client(timeout=20) as client:
        for admin_id in admins:
            try:
                await client.post(
                    api,
                    json={
                        "chat_id": admin_id,
                        "text": text,
                        "parse_mode": "HTML",
                        "disable_web_page_preview": True,
                    },
                )
            except Exception as e:
                logger.warning(
                    "avito_sub_notify_failed", admin=admin_id, error=str(e)
                )


async def record_access(ok: bool, status: int, detail: str) -> None:
    """ok=True means messenger API answered. ok=False means tariff block."""
    state = "ok" if ok else "down"
    now = time.time()
    try:
        r = _redis()
        prev = r.get(STATE_KEY) or "unknown"
        last = float(r.get(ALERT_TS_KEY) or 0)
        r.set(STATE_KEY, state)
        if state == "down":
            if prev != "down" or (now - last) >= REMIND_SEC:
                snippet = (detail or "").replace("<", "")[:180]
                await _notify(
                    "⚠️ <b>Авито: мессенджер API недоступен</b>\\n\\n"
                    "Похоже, закончилась подписка «Максимальная». "
                    "Пока её не продлить, бот не получает чаты и не может отвечать.\\n\\n"
                    f"Код API: <b>{status}</b>\\n"
                    f"<code>{snippet}</code>\\n\\n"
                    "Продлите подписку в кабинете Авито. "
                    "Как только API снова ответит, пришлю подтверждение."
                )
                r.set(ALERT_TS_KEY, str(now))
                logger.warning(
                    "avito_subscription_down", status=status, prev=prev
                )
        elif state == "ok" and prev == "down":
            await _notify(
                "✅ <b>Авито: мессенджер API снова доступен</b>\\n"
                "Подписка, похоже, продлена. Бот может читать чаты и отвечать."
            )
            r.set(ALERT_TS_KEY, str(now))
            logger.info("avito_subscription_recovered")
        r.close()
    except Exception as e:
        logger.warning("avito_sub_record_failed", error=str(e))


async def note_http(status: int, body: str) -> None:
    if is_subscription_block(status, body or ""):
        await record_access(False, status, body or "")
    elif status == 200:
        await record_access(True, status, "")


async def probe_once() -> None:
    from app.services.avito_service import AvitoService

    svc = AvitoService()
    try:
        token = await svc.get_token()
        url = (
            f"{svc.base_url}/messenger/v2/accounts/{svc.user_id}/chats"
            "?limit=1"
        )
        response = await svc.client.get(
            url, headers={"Authorization": f"Bearer {token}"}
        )
        await note_http(response.status_code, response.text or "")
        if response.status_code not in (200, 402, 403):
            logger.info(
                "avito_sub_probe",
                status=response.status_code,
                body=(response.text or "")[:160],
            )
    finally:
        await svc.close()


def current_state() -> str:
    try:
        r = _redis()
        state = r.get(STATE_KEY) or "unknown"
        r.close()
        return state
    except Exception:
        return "unknown"
''',
    encoding="utf-8",
)
print("wrote watch service")

p = ROOT / "app/services/avito_service.py"
text = p.read_text(encoding="utf-8")
old = '''        response = await self.client.post(
            f"{self.base_url}/messenger/v1/accounts/{self.user_id}/chats/{chat_id}/messages",
            json={"message": {"text": text}, "type": "text"},
            headers={"Authorization": f"Bearer {token}"}
        )
        response.raise_for_status()
        return response.json()
'''
new = '''        response = await self.client.post(
            f"{self.base_url}/messenger/v1/accounts/{self.user_id}/chats/{chat_id}/messages",
            json={"message": {"text": text}, "type": "text"},
            headers={"Authorization": f"Bearer {token}"}
        )
        try:
            from app.services.avito_subscription_watch import note_http
            await note_http(response.status_code, response.text or "")
        except Exception:
            pass
        response.raise_for_status()
        return response.json()
'''
if old not in text:
    raise SystemExit("send_message block missing")
text = text.replace(old, new, 1)

old2 = '''            r = await self.client.get(
                f"{self.base_url}/messenger/v2/accounts/{self.user_id}/chats/{chat_id}",
                headers={"Authorization": f"Bearer {token}"}
            )
            if r.status_code == 200:
'''
new2 = '''            r = await self.client.get(
                f"{self.base_url}/messenger/v2/accounts/{self.user_id}/chats/{chat_id}",
                headers={"Authorization": f"Bearer {token}"}
            )
            try:
                from app.services.avito_subscription_watch import note_http
                await note_http(r.status_code, r.text or "")
            except Exception:
                pass
            if r.status_code == 200:
'''
if old2 not in text:
    raise SystemExit("get_chat_context block missing")
p.write_text(text.replace(old2, new2, 1), encoding="utf-8")
print("patched avito_service")

main = ROOT / "app/main.py"
mt = main.read_text(encoding="utf-8")
if "async def avito_subscription_watch_task" not in mt:
    fn = '''
async def avito_subscription_watch_task():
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
    mt = mt.replace(
        "async def _sync_telegram_commands",
        fn + "async def _sync_telegram_commands",
        1,
    )
oldm = '''    # Start background token refresh
    refresh_task = asyncio.create_task(token_refresh_task())
    logger.info("token_refresh_task_started")

    yield
    
    # Shutdown
    refresh_task.cancel()
    try:
        await refresh_task
    except asyncio.CancelledError:
        pass
'''
newm = '''    # Start background token refresh
    refresh_task = asyncio.create_task(token_refresh_task())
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
if oldm not in mt:
    raise SystemExit("lifespan block missing")
main.write_text(mt.replace(oldm, newm, 1), encoding="utf-8")
print("patched main")

wh = ROOT / "app/api/webhook.py"
wt = wh.read_text(encoding="utf-8")
needle = "            quiet_mode = await is_quiet_mode()\n"
insert = '''            quiet_mode = await is_quiet_mode()
            _sub_line = ""
            try:
                from app.services.avito_subscription_watch import current_state
                _st = current_state()
                if _st == "down":
                    _sub_line = "⚠️ Авито API мессенджера: недоступен (проверьте подписку Максимальная)\\n"
                elif _st == "ok":
                    _sub_line = "✅ Авито API мессенджера: доступен\\n"
            except Exception:
                _sub_line = ""
'''
if "_sub_line" not in wt:
    if needle not in wt:
        raise SystemExit("status quiet_mode missing")
    wt = wt.replace(needle, insert, 1)
    oldc = 'f"{_catalog_line}"\n'
    newc = 'f"{_catalog_line}"\n                f"{_sub_line}"\n'
    if oldc not in wt:
        raise SystemExit("catalog line missing")
    wt = wt.replace(oldc, newc, 1)
    wh.write_text(wt, encoding="utf-8")
    print("patched status")
else:
    print("status already patched")

print("DONE")
