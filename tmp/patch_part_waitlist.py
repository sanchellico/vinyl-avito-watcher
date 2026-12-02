#!/usr/bin/env python3
"""Install part waitlist: remember catalog misses → ping when lot appears."""
from pathlib import Path

ROOT = Path("/root/avito-bot")
SRC = Path("/tmp/part_waitlist_service.py")
DST = ROOT / "app/services/part_waitlist_service.py"

if not SRC.is_file():
    raise SystemExit(f"missing {SRC}")
DST.write_text(SRC.read_text(encoding="utf-8"), encoding="utf-8")
print("OK wrote part_waitlist_service.py")

# --- NOT_FOUND copy: mention remember ---
faq = ROOT / "app/services/faq_rules.py"
ft = faq.read_text(encoding="utf-8")

replacements = [
    (
        'DISPLAY_NOT_FOUND = (\n'
        '    "Сейчас в каталоге дисплеев на эту модель не вижу. "\n'
        '    "Напишите, если поискать под заказ или другой вариант."\n'
        ')\n',
        'DISPLAY_NOT_FOUND = (\n'
        '    "Сейчас в каталоге дисплеев на эту модель не вижу. "\n'
        '    "Запомнил запрос — если появится, напишу. "\n'
        '    "Могу и под заказ поискать, если актуально."\n'
        ')\n',
    ),
    (
        'BATTERY_NOT_FOUND = (\n'
        '    "Сейчас в каталоге аккумуляторов на эту модель не вижу. "\n'
        '    "Напишите, если поискать под заказ или другой вариант."\n'
        ')\n',
        'BATTERY_NOT_FOUND = (\n'
        '    "Сейчас в каталоге аккумуляторов на эту модель не вижу. "\n'
        '    "Запомнил запрос — если появится, напишу. "\n'
        '    "Могу и под заказ поискать, если актуально."\n'
        ')\n',
    ),
    (
        'HOUSING_NOT_FOUND = (\n'
        '    "Сейчас в каталоге корпусов на эту модель не вижу. "\n'
        '    "Напишите, если поискать под заказ или другой вариант."\n'
        ')\n',
        'HOUSING_NOT_FOUND = (\n'
        '    "Сейчас в каталоге корпусов на эту модель не вижу. "\n'
        '    "Запомнил запрос — если появится, напишу. "\n'
        '    "Могу и под заказ поискать, если актуально."\n'
        ')\n',
        ),
    (
        'MOTHERBOARD_NOT_FOUND = (\n'
        '    "Сейчас в каталоге материнских плат на эту модель не вижу. "\n'
        '    "Могу поискать под заказ — напишите, рабочая нужна или для swap?"\n'
        ')\n',
        'MOTHERBOARD_NOT_FOUND = (\n'
        '    "Сейчас в каталоге материнских плат на эту модель не вижу. "\n'
        '    "Запомнил запрос — если появится, напишу. "\n'
        '    "Могу поискать под заказ — напишите, рабочая нужна или для swap?"\n'
        ')\n',
    ),
]
for old, new in replacements:
    if new.strip() in ft:
        print("SKIP faq already patched fragment")
        continue
    if old not in ft:
        raise SystemExit(f"faq fragment not found:\n{old[:80]}")
    ft = ft.replace(old, new, 1)
    print("OK faq NOT_FOUND")
faq.write_text(ft, encoding="utf-8")

# --- conversation_service: remember on empty catalog ---
cs = ROOT / "app/services/conversation_service.py"
ct = cs.read_text(encoding="utf-8")

HELPER = '''
    def _remember_waitlist(
        self,
        avito_chat_id: str,
        query: str,
        *,
        part: str = "",
        model: str = "",
        source: str = "catalog_miss",
    ) -> None:
        """Remember unmet part request for later catalog match."""
        try:
            from app.services.part_waitlist_service import remember_request

            remember_request(
                avito_chat_id=avito_chat_id,
                query=query or "",
                part=part or "",
                model=model or "",
                source=source,
            )
        except Exception as e:
            logger.warning(
                "waitlist_remember_failed",
                chat_id=avito_chat_id,
                error=str(e),
            )

'''

if "def _remember_waitlist(" not in ct:
    anchor = "    async def _deliver_bot_reply("
    if anchor not in ct:
        raise SystemExit("_deliver_bot_reply not found")
    ct = ct.replace(anchor, HELPER + anchor, 1)
    print("OK _remember_waitlist helper")
else:
    print("SKIP helper")

# Housing not found
old_h = '''            if not search_results:
                text = f"{greeting_prefix}{HOUSING_NOT_FOUND}"
            else:
                block = format_housing_catalog_block(
                    search_results, color=color
                )
                text = f"{greeting_prefix}{block}"
'''
new_h = '''            if not search_results:
                text = f"{greeting_prefix}{HOUSING_NOT_FOUND}"
                self._remember_waitlist(
                    avito_chat_id, query, source="housing_miss"
                )
            else:
                block = format_housing_catalog_block(
                    search_results, color=color
                )
                text = f"{greeting_prefix}{block}"
'''
if "source=\"housing_miss\"" not in ct and "source='housing_miss'" not in ct:
    if old_h not in ct:
        raise SystemExit("housing NOT_FOUND block not found")
    ct = ct.replace(old_h, new_h, 1)
    print("OK housing remember")
else:
    print("SKIP housing")

old_b = '''            if not search_results:
                return {"text": f"{greeting_prefix}{BATTERY_NOT_FOUND}"}
            block = format_battery_catalog_block(search_results)
            return {"text": f"{greeting_prefix}{block}"}
'''
new_b = '''            if not search_results:
                self._remember_waitlist(
                    avito_chat_id, query, source="battery_miss"
                )
                return {"text": f"{greeting_prefix}{BATTERY_NOT_FOUND}"}
            block = format_battery_catalog_block(search_results)
            return {"text": f"{greeting_prefix}{block}"}
'''
if "source=\"battery_miss\"" not in ct:
    if old_b not in ct:
        raise SystemExit("battery NOT_FOUND block not found")
    ct = ct.replace(old_b, new_b, 1)
    print("OK battery remember")
else:
    print("SKIP battery")

old_d = '''            if not search_results:
                return {"text": f"{greeting_prefix}{DISPLAY_NOT_FOUND}"}
            block = format_display_catalog_block(search_results)
            return {"text": f"{greeting_prefix}{block}"}
'''
new_d = '''            if not search_results:
                self._remember_waitlist(
                    avito_chat_id, query, source="display_miss"
                )
                return {"text": f"{greeting_prefix}{DISPLAY_NOT_FOUND}"}
            block = format_display_catalog_block(search_results)
            return {"text": f"{greeting_prefix}{block}"}
'''
if "source=\"display_miss\"" not in ct:
    if old_d not in ct:
        raise SystemExit("display NOT_FOUND block not found")
    ct = ct.replace(old_d, new_d, 1)
    print("OK display remember")
else:
    print("SKIP display")

old_m = '''        if not search_results:
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NOT_FOUND}"}

        set_motherboard_catalog_pending(
'''
new_m = '''        if not search_results:
            self._remember_waitlist(
                avito_chat_id, query, source="motherboard_miss"
            )
            return {"text": f"{greeting_prefix}{MOTHERBOARD_NOT_FOUND}"}

        set_motherboard_catalog_pending(
'''
if "source=\"motherboard_miss\"" not in ct:
    if old_m not in ct:
        raise SystemExit("motherboard NOT_FOUND block not found")
    ct = ct.replace(old_m, new_m, 1)
    print("OK motherboard remember")
else:
    print("SKIP motherboard")

# seller catalog empty
old_s = '''        else:
            await self.telegram.send_to_all_admins(
                f"\\U0001F6A8 <b>Каталог: по команде продавца ничего не найдено</b>\\n\\n"
                f"\\U0001F50D {query}\\n"
                f"\\u2753 {(seller_message or '')[:200]}\\n\\n"
                f"<code>reply:{avito_chat_id}</code>"
            )
            text = (
                f"В активном каталоге сейчас ничего не нашёл по «{query}». "
                f"Проверьте наличие вручную."
            )
'''
# Try both escaped and real unicode versions from file
if "source=\"seller_catalog_miss\"" not in ct:
    marker = "Каталог: по команде продавца ничего не найдено"
    idx = ct.find(marker)
    if idx < 0:
        raise SystemExit("seller catalog miss marker not found")
    # find text = ( after else for empty results
    # Insert remember just before send_to_all_admins of this block
    insert_at = ct.rfind("else:", 0, idx)
    # safer: insert right after the if search_results / else branch start near marker
    # Find the await self.telegram before marker
    tg_at = ct.rfind("await self.telegram.send_to_all_admins(", 0, idx)
    if tg_at < 0:
        raise SystemExit("telegram send before seller miss not found")
    remember_call = (
        "            self._remember_waitlist(\n"
        "                avito_chat_id, query, source=\"seller_catalog_miss\"\n"
        "            )\n"
    )
    ct = ct[:tg_at] + remember_call + ct[tg_at:]
    print("OK seller catalog remember")
else:
    print("SKIP seller catalog")

cs.write_text(ct, encoding="utf-8")

# --- catalog_import_service: track new/reactivated + process waitlist ---
ci = ROOT / "app/services/catalog_import_service.py"
it = ci.read_text(encoding="utf-8")

old_import_loop = '''async def import_items(path: Path) -> None:
    listings = parse_xlsx(path)
    now = datetime.utcnow()
    inserted = 0
    updated = 0

    async with async_session_maker() as session:
        async with session.begin():
            for avito_item_id, data in listings.items():
                result = await session.execute(
                    select(Item).where(Item.avito_item_id == avito_item_id)
                )
                row = result.scalar_one_or_none()

                if row:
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
'''

new_import_loop = '''async def import_items(path: Path) -> dict:
    listings = parse_xlsx(path)
    now = datetime.utcnow()
    inserted = 0
    updated = 0
    fresh_items: list[dict] = []

    async with async_session_maker() as session:
        async with session.begin():
            for avito_item_id, data in listings.items():
                result = await session.execute(
                    select(Item).where(Item.avito_item_id == avito_item_id)
                )
                row = result.scalar_one_or_none()

                if row:
                    was_active = int(row.is_active or 0)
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
                    # New to waitlist: became active again, or freshly active with new title
                    if int(data.get("is_active") or 0) == 1 and was_active != 1:
                        fresh_items.append(
                            {
                                "avito_item_id": avito_item_id,
                                "title": data["title"],
                                "url": row.url or data.get("url") or "",
                                "price_rub": data.get("price_rub"),
                                "is_active": 1,
                            }
                        )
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
                    if int(data.get("is_active") or 0) == 1:
                        fresh_items.append(
                            {
                                "avito_item_id": avito_item_id,
                                "title": data["title"],
                                "url": data.get("url") or "",
                                "price_rub": data.get("price_rub"),
                                "is_active": 1,
                            }
                        )
'''

if "fresh_items: list[dict]" not in it:
    if old_import_loop not in it:
        raise SystemExit("import_items loop not found")
    it = it.replace(old_import_loop, new_import_loop, 1)
    print("OK import loop fresh_items")
else:
    print("SKIP import loop")

# After meta redis + print, run waitlist and return meta
old_tail = '''    print(
        f"Imported from {path.name}: parsed={len(listings)} "
        f"inserted={inserted} updated={updated} deactivated_stale={deactivated} "
        f"active={active_in_file}"
    )
'''
new_tail = '''    print(
        f"Imported from {path.name}: parsed={len(listings)} "
        f"inserted={inserted} updated={updated} deactivated_stale={deactivated} "
        f"active={active_in_file}"
    )

    waitlist_stats = {"matched": 0, "sent": 0, "skipped": 0, "open_left": 0}
    if fresh_items:
        try:
            from app.services.part_waitlist_service import process_new_items

            waitlist_stats = await process_new_items(fresh_items)
            print(
                f"waitlist: fresh={len(fresh_items)} "
                f"matched={waitlist_stats.get('matched')} "
                f"sent={waitlist_stats.get('sent')}"
            )
        except Exception as e:
            print(f"waitlist_process_failed: {e}")
            waitlist_stats = {"error": str(e)}

    meta["fresh_for_waitlist"] = len(fresh_items)
    meta["waitlist_matched"] = waitlist_stats.get("matched", 0)
    meta["waitlist_sent"] = waitlist_stats.get("sent", 0)
    try:
        from app.core.config import get_settings as _gs2
        import redis as _redis2

        _r2 = _redis2.from_url(_gs2().REDIS_URL, decode_responses=True)
        _r2.hset(
            "bot:catalog_meta",
            mapping={k: str(v) for k, v in meta.items()},
        )
        _r2.close()
    except Exception:
        pass
    return meta
'''

if "waitlist_process_failed" not in it:
    if old_tail not in it:
        raise SystemExit("import_items print tail not found")
    it = it.replace(old_tail, new_tail, 1)
    print("OK import waitlist process")
else:
    print("SKIP import waitlist")

# Fix: meta is built before our tail — ensure meta exists. It does.
# But return type — callers that ignore return are fine.
# Bug: `fresh_items` is inside first session block scope — it's defined before
# the deactivate block, so available at end. Good.

ci.write_text(it, encoding="utf-8")

# --- webhook: /catalog reply + /waitlist ---
wh = ROOT / "app/api/webhook.py"
wt = wh.read_text(encoding="utf-8")

old_cat_ok = '''                    await _send(
                        "✅ Каталог обновлён из XLSX\\n\\n"
                        f"Файл: <code>{meta.get('filename') or doc.file_name}</code>\\n"
                        f"Распознано: <b>{meta.get('parsed', '?')}</b>\\n"
                        f"Добавлено: <b>{meta.get('inserted', '?')}</b>\\n"
                        f"Обновлено: <b>{meta.get('updated', '?')}</b>\\n"
                        f"Снято с витрины: <b>{meta.get('deactivated_stale', '?')}</b>\\n"
                        f"Активных сейчас: <b>{meta.get('active', '?')}</b>\\n\\n"
                        "Поиск и ссылки в автоответах уже смотрят только на эту базу."
                    )
'''
# File has real newlines in the string content - match without double escapes
old_cat_ok2 = (
    '                    await _send(\n'
    '                        "✅ Каталог обновлён из XLSX\\n\\n"\n'
    '                        f"Файл: <code>{meta.get(\'filename\') or doc.file_name}</code>\\n"\n'
    '                        f"Распознано: <b>{meta.get(\'parsed\', \'?\')}</b>\\n"\n'
    '                        f"Добавлено: <b>{meta.get(\'inserted\', \'?\')}</b>\\n"\n'
    '                        f"Обновлено: <b>{meta.get(\'updated\', \'?\')}</b>\\n"\n'
    '                        f"Снято с витрины: <b>{meta.get(\'deactivated_stale\', \'?\')}</b>\\n"\n'
    '                        f"Активных сейчас: <b>{meta.get(\'active\', \'?\')}</b>\\n\\n"\n'
    '                        "Поиск и ссылки в автоответах уже смотрят только на эту базу."\n'
    '                    )\n'
)

new_cat_ok = (
    '                    await _send(\n'
    '                        "✅ Каталог обновлён из XLSX\\n\\n"\n'
    '                        f"Файл: <code>{meta.get(\'filename\') or doc.file_name}</code>\\n"\n'
    '                        f"Распознано: <b>{meta.get(\'parsed\', \'?\')}</b>\\n"\n'
    '                        f"Добавлено: <b>{meta.get(\'inserted\', \'?\')}</b>\\n"\n'
    '                        f"Обновлено: <b>{meta.get(\'updated\', \'?\')}</b>\\n"\n'
    '                        f"Снято с витрины: <b>{meta.get(\'deactivated_stale\', \'?\')}</b>\\n"\n'
    '                        f"Активных сейчас: <b>{meta.get(\'active\', \'?\')}</b>\\n"\n'
    '                        f"Новых/вернувшихся лотов: <b>{meta.get(\'fresh_for_waitlist\', \'?\')}</b>\\n"\n'
    '                        f"Лист ожидания — совпадений: <b>{meta.get(\'waitlist_matched\', \'0\')}</b>, "\n'
    '                        f"написали клиентам: <b>{meta.get(\'waitlist_sent\', \'0\')}</b>\\n\\n"\n'
    '                        "Поиск и ссылки в автоответах уже смотрят только на эту базу."\n'
    '                    )\n'
)

if "waitlist_matched" not in wt:
    if old_cat_ok2 not in wt:
        # try reading exact snippet
        i = wt.find("Каталог обновлён из XLSX")
        if i < 0:
            raise SystemExit("catalog success reply not found")
        print("WARN catalog reply — dumping nearby for manual")
        print(repr(wt[i - 40 : i + 500]))
        raise SystemExit("catalog success exact block mismatch")
    wt = wt.replace(old_cat_ok2, new_cat_ok, 1)
    print("OK catalog reply waitlist stats")
else:
    print("SKIP catalog reply")

if "/waitlist" not in wt or 'startswith("/waitlist")' not in wt:
    help_old = (
        '"/dialogues — последние оценённые диалоги\\n"\n'
        '                "/review — разбор оценок (плохое vs отличное) сейчас\\n"\n'
    )
    help_new = (
        '"/dialogues — последние оценённые диалоги\\n"\n'
        '                "/waitlist — лист ожидания (запросы без наличия)\\n"\n'
        '                "/review — разбор оценок (плохое vs отличное) сейчас\\n"\n'
    )
    if help_old in wt:
        wt = wt.replace(help_old, help_new, 1)
        print("OK help waitlist")
    else:
        print("WARN help block — trying softer insert")
        if "/waitlist — лист" not in wt:
            needle = '"/dialogues — последние оценённые диалоги\\n"\n'
            if needle in wt:
                wt = wt.replace(
                    needle,
                    needle
                    + '                "/waitlist — лист ожидания (запросы без наличия)\\n"\n',
                    1,
                )
                print("OK help waitlist soft")

    handler = r'''
        elif text.startswith("/waitlist"):
            from app.services.part_waitlist_service import list_open

            rows = list_open(limit=20)
            if not rows:
                await _send(
                    "Лист ожидания пуст.\n"
                    "Заполняется, когда клиент просит запчасть, а в каталоге пусто."
                )
            else:
                lines = [f"📋 <b>Лист ожидания</b> ({len(rows)}):\n"]
                for r in rows:
                    lines.append(
                        f"• {r.get('part')} {r.get('model')} — "
                        f"<code>reply:{r.get('avito_chat_id')}</code>"
                    )
                await _send("\n".join(lines))
'''
    if 'startswith("/waitlist")' not in wt:
        anchor = '        elif text.startswith("/dialogues"):'
        if anchor not in wt:
            raise SystemExit("/dialogues for waitlist insert not found")
        wt = wt.replace(anchor, handler + "\n" + anchor, 1)
        print("OK /waitlist handler")
else:
    print("SKIP /waitlist")

wh.write_text(wt, encoding="utf-8")
print("DONE")
