#!/usr/bin/env python3
from pathlib import Path
import shutil
import sys

ROOT = Path("/root/avito-bot")

# 1) helper module
src_helper = Path("/tmp/avito-bot-fix/tg_http.py")
dst_helper = ROOT / "app/core/tg_http.py"
shutil.copyfile(src_helper, dst_helper)
print("wrote", dst_helper)

# 2) webhook.py
path = ROOT / "app/api/webhook.py"
src = path.read_text(encoding="utf-8")
if "tg_async_client" not in src:
    if "from app.core.config import get_settings" not in src:
        print("FAIL: config import missing in webhook", file=sys.stderr)
        sys.exit(1)
    src = src.replace(
        "from app.core.config import get_settings",
        "from app.core.config import get_settings\nfrom app.core.tg_http import tg_async_client",
        1,
    )
    n1 = src.count("async with httpx.AsyncClient(timeout=25) as client:")
    src = src.replace(
        "async with httpx.AsyncClient(timeout=25) as client:",
        "async with tg_async_client(timeout=25) as client:",
    )
    n2 = src.count(
        "async with httpx.AsyncClient(timeout=15) as client:\n                await client.post(url, json=payload)"
    )
    src = src.replace(
        "async with httpx.AsyncClient(timeout=15) as client:\n                await client.post(url, json=payload)",
        "async with tg_async_client(timeout=15) as client:\n                await client.post(url, json=payload)",
    )
    src = src.replace(
        'logger.error("telegram_webhook_error", error=str(e))',
        'logger.error("telegram_webhook_error", error=repr(e), error_type=type(e).__name__)',
    )
    path.write_text(src, encoding="utf-8")
    print(f"webhook patched (25s={n1}, send={n2})")
else:
    print("webhook already patched")

# 3) tg_polling.py
path = ROOT / "tg_polling.py"
src = path.read_text(encoding="utf-8")
if "_tg_client" not in src:
    old = '''async def run_polling():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    webhook_url = os.environ.get("APP_WEBHOOK_URL", "http://webhook:8000/api/v1/telegram/webhook")

    if not token:
        print("ERROR: TELEGRAM_BOT_TOKEN not set", flush=True)
        sys.exit(1)

    api_url = f"{PROXY_BASE}{token}"

    # Delete external webhook so getUpdates works
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post(f"{api_url}/deleteWebhook", json={"drop_pending_updates": True})
        print(f"Delete webhook: {r.json()}", flush=True)

    offset = 0
    print(f"Telegram polling started, forwarding to {webhook_url}", flush=True)
    print(f"allowed_updates={ALLOWED_UPDATES}", flush=True)

    async with httpx.AsyncClient(timeout=60) as client:'''
    new = '''def _tg_client(**kwargs):
    import ssl
    ctx = ssl.create_default_context()
    ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    kwargs.setdefault("verify", ctx)
    return httpx.AsyncClient(**kwargs)


async def run_polling():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    webhook_url = os.environ.get("APP_WEBHOOK_URL", "http://webhook:8000/api/v1/telegram/webhook")

    if not token:
        print("ERROR: TELEGRAM_BOT_TOKEN not set", flush=True)
        sys.exit(1)

    api_url = f"{PROXY_BASE}{token}"

    # Delete external webhook so getUpdates works
    async with _tg_client(timeout=30) as client:
        r = await client.post(f"{api_url}/deleteWebhook", json={"drop_pending_updates": True})
        print(f"Delete webhook: {r.json()}", flush=True)

    offset = 0
    print(f"Telegram polling started, forwarding to {webhook_url}", flush=True)
    print(f"allowed_updates={ALLOWED_UPDATES}", flush=True)

    async with _tg_client(timeout=60) as client:'''
    if old not in src:
        print("FAIL: tg_polling pattern missing", file=sys.stderr)
        sys.exit(1)
    path.write_text(src.replace(old, new), encoding="utf-8")
    print("tg_polling patched")
else:
    print("tg_polling already patched")

# 4) main.py
path = ROOT / "app/main.py"
src = path.read_text(encoding="utf-8")
if "tg_async_client" not in src:
    if "from app.core.config import get_settings" in src:
        src = src.replace(
            "from app.core.config import get_settings",
            "from app.core.config import get_settings\nfrom app.core.tg_http import tg_async_client",
            1,
        )
    src = src.replace(
        "async with httpx.AsyncClient(timeout=15) as client:",
        "async with tg_async_client(timeout=15) as client:",
        1,
    )
    path.write_text(src, encoding="utf-8")
    print("main patched")
else:
    print("main already patched")

# 5) stock_channel_service.py
path = ROOT / "app/services/stock_channel_service.py"
src = path.read_text(encoding="utf-8")
if "tg_async_client" not in src and "tg-proxy" in src:
    src = src.replace(
        "async with httpx.AsyncClient(timeout=45.0) as client:",
        "from app.core.tg_http import tg_async_client\n"
        "            async with tg_async_client(timeout=45.0) as client:",
    )
    path.write_text(src, encoding="utf-8")
    print("stock patched")
else:
    print("stock skip/already")

print("DONE")
