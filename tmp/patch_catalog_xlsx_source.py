#!/usr/bin/env python3
"""Make Avito autoload XLSX the sole assortment source for bot catalog search/links."""
from __future__ import annotations

from pathlib import Path

ROOT = Path("/root/avito-bot")


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}: {path}")


# --- 1) sync_avito_items.py: never invent/reactivate assortment from API ---
SYNC = ROOT / "sync_avito_items.py"
SYNC.write_text(
    '''#!/usr/bin/env python3
"""Refresh price/url for catalog rows that already exist.

Assortment (which lots are active) is owned exclusively by
`import_avito_xlsx.py` from the seller Avito автозагрузка XLSX.
This script must NOT insert new lots, reactivate removed ones, or
deactivate based on the Avito API — otherwise search/auto-reply links
drift from the autoload feed.
"""
from __future__ import annotations

import asyncio
from datetime import datetime

from sqlalchemy import select

from app.core.database import async_session_maker
from app.models import Item
from app.services.avito_service import AvitoService


async def fetch_active_listings(svc: AvitoService) -> list[dict]:
    token = await svc.get_token()
    page = 1
    listings: list[dict] = []

    while True:
        response = await svc.client.get(
            "https://api.avito.ru/core/v1/items",
            headers={"Authorization": f"Bearer {token}"},
            params={"page": page, "per_page": 100, "status": "active"},
        )
        response.raise_for_status()
        payload = response.json()
        batch = payload.get("resources") or []
        if not batch:
            break

        listings.extend(batch)
        print(f"Fetched page {page}: {len(batch)} items")
        if len(batch) < 100:
            break
        page += 1

    return listings


async def sync_items() -> None:
    svc = AvitoService()
    try:
        listings = await fetch_active_listings(svc)
        now = datetime.utcnow()
        updated = 0
        skipped_unknown = 0

        async with async_session_maker() as session:
            async with session.begin():
                for listing in listings:
                    avito_item_id = int(listing["id"])
                    title = (listing.get("title") or "").strip()
                    price = listing.get("price")
                    url = listing.get("url")

                    result = await session.execute(
                        select(Item).where(Item.avito_item_id == avito_item_id)
                    )
                    row = result.scalar_one_or_none()
                    if not row:
                        # Not in XLSX catalog — do not invent assortment via API.
                        skipped_unknown += 1
                        continue

                    # Keep XLSX is_active / description untouched.
                    if title:
                        row.title = title[:500]
                    if price is not None:
                        row.price_rub = int(price)
                    if url:
                        row.url = url
                    row.updated_at = now
                    updated += 1

        print(
            f"Done (price/url only, assortment=xlsx): fetched={len(listings)} "
            f"updated={updated} skipped_not_in_catalog={skipped_unknown}"
        )
    finally:
        await svc.close()


if __name__ == "__main__":
    asyncio.run(sync_items())
''',
    encoding="utf-8",
)
print(f"OK rewrote {SYNC}")


# --- 2) import_avito_xlsx.py: preserve full URLs + Redis catalog meta ---
IMP = ROOT / "import_avito_xlsx.py"
old_import_loop = '''                if row:
                    row.title = data["title"]
                    row.description = data["description"]
                    row.price_rub = data["price_rub"]
                    row.category = data["category"]
                    row.condition = data["condition"]
                    row.url = data["url"] or row.url
                    row.is_active = data["is_active"]
                    row.updated_at = now
                    updated += 1
                else:
                    session.add(
                        Item(
                            avito_item_id=avito_item_id,
                            title=data["title"],
                            description=data["description"],
                            price_rub=data["price_rub"],
                            category=data["category"],
                            condition=data["condition"],
                            url=data["url"],
                            is_active=data["is_active"],
                            created_at=now,
                            updated_at=now,
                        )
                    )
                    inserted += 1

    # Drop stale actives not in this export (catalog = file as source of truth)
    deactivated = 0
    keep_ids = set(listings.keys())
    async with async_session_maker() as session:
        async with session.begin():
            result = await session.execute(select(Item).where(Item.is_active == 1))
            for row in result.scalars().all():
                if row.avito_item_id not in keep_ids:
                    row.is_active = 0
                    row.updated_at = now
                    deactivated += 1

    print(
        f"Imported from {path.name}: parsed={len(listings)} "
        f"inserted={inserted} updated={updated} deactivated_stale={deactivated}"
    )
'''

new_import_loop = '''                if row:
                    row.title = data["title"]
                    row.description = data["description"]
                    row.price_rub = data["price_rub"]
                    row.category = data["category"]
                    row.condition = data["condition"]
                    # Prefer longer/full Avito URL already known from API sync.
                    new_url = data.get("url") or ""
                    old_url = row.url or ""
                    if new_url and (not old_url or len(new_url) >= len(old_url)):
                        row.url = new_url
                    elif not old_url and new_url:
                        row.url = new_url
                    row.is_active = data["is_active"]
                    row.updated_at = now
                    updated += 1
                else:
                    session.add(
                        Item(
                            avito_item_id=avito_item_id,
                            title=data["title"],
                            description=data["description"],
                            price_rub=data["price_rub"],
                            category=data["category"],
                            condition=data["condition"],
                            url=data["url"],
                            is_active=data["is_active"],
                            created_at=now,
                            updated_at=now,
                        )
                    )
                    inserted += 1

    # Drop stale actives not in this export (catalog = file as source of truth)
    deactivated = 0
    keep_ids = set(listings.keys())
    async with async_session_maker() as session:
        async with session.begin():
            result = await session.execute(select(Item).where(Item.is_active == 1))
            for row in result.scalars().all():
                if row.avito_item_id not in keep_ids:
                    row.is_active = 0
                    row.updated_at = now
                    deactivated += 1

    # Only "Активно" rows from the file stay searchable.
    active_in_file = sum(1 for d in listings.values() if d.get("is_active") == 1)
    meta = {
        "source": "xlsx",
        "filename": path.name,
        "parsed": len(listings),
        "inserted": inserted,
        "updated": updated,
        "deactivated_stale": deactivated,
        "active": active_in_file,
        "imported_at": now.isoformat(timespec="seconds") + "Z",
    }
    try:
        from app.core.config import get_settings
        import redis as _redis

        settings = get_settings()
        r = _redis.from_url(settings.REDIS_URL, decode_responses=True)
        r.hset("bot:catalog_meta", mapping={k: str(v) for k, v in meta.items()})
        r.close()
    except Exception as e:
        print(f"catalog_meta_redis_failed: {e}")

    print(
        f"Imported from {path.name}: parsed={len(listings)} "
        f"inserted={inserted} updated={updated} deactivated_stale={deactivated} "
        f"active={active_in_file}"
    )
'''

replace_once(IMP, old_import_loop, new_import_loop, "import_avito_xlsx upsert+meta")


# --- 3) webhook: /catalog accepts attached xlsx ---
WH = ROOT / "app/api/webhook.py"

old_text_line = '''        chat_id = update.message.chat_id
        user_id = update.message.from_user.id if update.message.from_user else None
        text = (update.message.text or "").strip()
'''

new_text_line = '''        chat_id = update.message.chat_id
        user_id = update.message.from_user.id if update.message.from_user else None
        text = (update.message.text or update.message.caption or "").strip()
        document = update.message.document
'''

replace_once(WH, old_text_line, new_text_line, "webhook caption+document")

old_help = '''                "/ad — генератор описания объявления Avito\\n"
                "В Авито-чате: <code>_</code> — бот молчит навсегда; <code>..</code> — снова отвечает\\n"
                "/status — статус бота\\n"
'''

new_help = '''                "/ad — генератор описания объявления Avito\\n"
                "/catalog — обновить базу объявлений (пришли .xlsx автозагрузки)\\n"
                "В Авито-чате: <code>_</code> — бот молчит навсегда; <code>..</code> — снова отвечает\\n"
                "/status — статус бота\\n"
'''

replace_once(WH, old_help, new_help, "help catalog")

# Insert /catalog handler before /ad
old_ad = '''        elif text.startswith("/ad") or text.startswith("/desc"):
            from app.services import ad_description_service as ads
            await ads.set_state(user_id, {"step": "part"})
            prompt, kb = ads.start_prompt()
            await _send(prompt, reply_markup=kb)
'''

new_ad = '''        elif text.startswith("/catalog"):
            # Assortment source of truth: Avito автозагрузка XLSX.
            # Attach the export to a message with caption /catalog.
            from pathlib import Path as _Path
            from import_avito_xlsx import import_items

            doc = document
            if not doc or not (doc.file_name or "").lower().endswith((".xlsx", ".xls")):
                await _send(
                    "📦 Чтобы обновить каталог объявлений, пришлите файл "
                    "<b>автозагрузки Avito</b> (.xlsx) с подписью "
                    "<code>/catalog</code>.\\n\\n"
                    "После импорта поиск и ссылки в автоответах сразу "
                    "используют только лоты из этого файла "
                    "(лишние активные в БД деактивируются)."
                )
            else:
                await _send(f"⏳ Импортирую каталог из <code>{doc.file_name}</code>…")
                try:
                    async with tg_async_client(timeout=60) as client:
                        gf = await client.get(f"{api}/getFile", params={"file_id": doc.file_id})
                        gf.raise_for_status()
                        file_path = (gf.json().get("result") or {}).get("file_path")
                        if not file_path:
                            raise RuntimeError(f"getFile empty: {gf.text[:300]}")
                        # Prefer proxy file download (same base as Bot API).
                        dl = await client.get(f"{api}/{file_path}")
                        if dl.status_code >= 400:
                            dl = await client.get(
                                f"https://tg-proxy.sanchellico.workers.dev/file/bot"
                                f"{settings.telegram_bot_token}/{file_path}"
                            )
                        dl.raise_for_status()
                        dest = _Path("/tmp/avito_autoload.xlsx")
                        dest.write_bytes(dl.content)
                    await import_items(dest)
                    # Re-read meta for reply
                    try:
                        import redis as _redis
                        from app.core.config import get_settings as _gs
                        _r = _redis.from_url(_gs().REDIS_URL, decode_responses=True)
                        meta = _r.hgetall("bot:catalog_meta") or {}
                        _r.close()
                    except Exception:
                        meta = {}
                    await _send(
                        "✅ Каталог обновлён из XLSX\\n\\n"
                        f"Файл: <code>{meta.get('filename') or doc.file_name}</code>\\n"
                        f"Распознано: <b>{meta.get('parsed', '?')}</b>\\n"
                        f"Добавлено: <b>{meta.get('inserted', '?')}</b>\\n"
                        f"Обновлено: <b>{meta.get('updated', '?')}</b>\\n"
                        f"Снято с витрины: <b>{meta.get('deactivated_stale', '?')}</b>\\n"
                        f"Активных сейчас: <b>{meta.get('active', '?')}</b>\\n\\n"
                        "Поиск и ссылки в автоответах уже смотрят только на эту базу."
                    )
                except Exception as e:
                    logger.error("catalog_import_failed", error=str(e))
                    await _send(f"❌ Не удалось импортировать каталог: {e}")

        elif text.startswith("/ad") or text.startswith("/desc"):
            from app.services import ad_description_service as ads
            await ads.set_state(user_id, {"step": "part"})
            prompt, kb = ads.start_prompt()
            await _send(prompt, reply_markup=kb)
'''

replace_once(WH, old_ad, new_ad, "webhook /catalog handler")

# Enrich /status with catalog meta
old_status_tail = '''            quiet_mode = await is_quiet_mode()
            await _send(
                f"✅ Бот работает\\n\\n"
                f"📨 Сообщений сегодня: {total}\\n"
                f"🤫 Чатов на паузе (takeover): {paused_chats}\\n"
                f"{'⏸ Автоответы ВЫКЛЮЧЕНЫ' if global_pause else '▶️ Автоответы включены'}\\n"
                f"{_closed_line}"
                f"{'🔇 Тихий режим (только важные)' if quiet_mode else '🔔 Все уведомления'}"
            )
'''

new_status_tail = '''            quiet_mode = await is_quiet_mode()
            _catalog_line = ""
            try:
                import redis as _redis
                _r = _redis.from_url(settings.REDIS_URL, decode_responses=True)
                _cm = _r.hgetall("bot:catalog_meta") or {}
                _r.close()
                if _cm:
                    _catalog_line = (
                        f"📦 Каталог XLSX: активных {_cm.get('active', '?')} "
                        f"(обновлён {_cm.get('imported_at', '?')})\\n"
                    )
            except Exception:
                _catalog_line = ""
            await _send(
                f"✅ Бот работает\\n\\n"
                f"📨 Сообщений сегодня: {total}\\n"
                f"🤫 Чатов на паузе (takeover): {paused_chats}\\n"
                f"{'⏸ Автоответы ВЫКЛЮЧЕНЫ' if global_pause else '▶️ Автоответы включены'}\\n"
                f"{_closed_line}"
                f"{_catalog_line}"
                f"{'🔇 Тихий режим (только важные)' if quiet_mode else '🔔 Все уведомления'}"
            )
'''

replace_once(WH, old_status_tail, new_status_tail, "status catalog meta")


# --- 4) slash menu ---
MAIN = ROOT / "app/main.py"
old_cmds = '''    commands = [
        {"command": "ad", "description": "Генератор описания объявления"},
        {"command": "status", "description": "Статус бота"},
'''
new_cmds = '''    commands = [
        {"command": "ad", "description": "Генератор описания объявления"},
        {"command": "catalog", "description": "Обновить каталог из XLSX автозагрузки"},
        {"command": "status", "description": "Статус бота"},
'''
replace_once(MAIN, old_cmds, new_cmds, "setMyCommands catalog")

# Host helper for CLI updates (scp + this script)
helper = ROOT / "update_catalog_from_xlsx.sh"
helper.write_text(
    '''#!/bin/bash
# Usage: ./update_catalog_from_xlsx.sh /path/to/avito_autoload.xlsx
set -euo pipefail
SRC="${1:-/tmp/avito_autoload.xlsx}"
if [[ ! -f "$SRC" ]]; then
  echo "File not found: $SRC" >&2
  exit 1
fi
cp "$SRC" /tmp/avito_autoload.xlsx
docker cp /tmp/avito_autoload.xlsx avito-webhook:/tmp/avito_autoload.xlsx
docker cp /root/avito-bot/import_avito_xlsx.py avito-webhook:/tmp/import_avito_xlsx.py
docker exec -e PYTHONPATH=/app -w /tmp avito-webhook \\
  python /tmp/import_avito_xlsx.py /tmp/avito_autoload.xlsx
''',
    encoding="utf-8",
)
helper.chmod(0o755)
print(f"OK wrote {helper}")
print("DONE")

