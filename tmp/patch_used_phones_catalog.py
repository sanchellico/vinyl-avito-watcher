#!/usr/bin/env python3
"""«Есть б/у телефоны?» → «Какие-то есть — сейчас посмотрю.» + подборка лотов-телефонов."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
AVITO = Path("/root/avito-bot/app/services/avito_service.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"OK {label}")


# --- faq_rules: detector + formatter near is_phone_listing ---
must_replace(
    FAQ,
    '''def is_phone_listing(category: str = "", title: str = "") -> bool:
    """True for Avito sheet «Телефоны» (whole devices), not parts/accessories."""
    if PHONE_CATEGORY_RE.search(category or ""):
        return True
    t = title or ""
    if not t:
        return False
    if _PHONE_TITLE_PART_BLOCK_RE.search(t):
        return False
    return bool(_PHONE_TITLE_DEVICE_RE.search(t))
''',
    '''def is_phone_listing(category: str = "", title: str = "") -> bool:
    """True for Avito sheet «Телефоны» (whole devices), not parts/accessories."""
    # Category alone is NOT enough: Avito sheet «Телефоны» often holds parts too.
    t = title or ""
    if t and _PHONE_TITLE_PART_BLOCK_RE.search(t):
        return False
    if PHONE_CATEGORY_RE.search(category or ""):
        # Need a device-looking title (or empty title → trust category only if no part words)
        if not t:
            return True
        return bool(_PHONE_TITLE_DEVICE_RE.search(t)) or bool(
            re.search(r"\\biphone\\b|\\bайфон\\b|\\bгб\\b|\\bgb\\b|esim|sim", t, re.I)
        )
    if not t:
        return False
    return bool(_PHONE_TITLE_DEVICE_RE.search(t))


# --- Б/У / целые телефоны в продаже -----------------------------------------
USED_PHONES_LOOK_REPLY = "Какие-то есть — сейчас посмотрю."
USED_PHONES_LOOK_VARIANTS = (
    USED_PHONES_LOOK_REPLY,
    "Да, б/у телефоны бывают — сейчас посмотрю, что есть.",
    "Какие-то аппараты есть — сейчас гляну по каталогу.",
)
USED_PHONES_CATALOG_INTRO = "Вот что сейчас есть из телефонов:"
USED_PHONES_NOT_FOUND = (
    "В активном каталоге целых телефонов сейчас не вижу — уточню и вернусь."
)

_USED_PHONES_ASK_RE = re.compile(
    r"(?:"
    r"(?:б/?\\s*у|бу|подержанн\\w*|б\\s*у)\\s*"
    r"(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,30}"
    r"(?:б/?\\s*у|бу|подержанн\\w*)"
    r"|цел\\w*\\s+(?:телефон|смартфон|айфон|iphone)\\w*"
    r"|(?:готов\\w*|собран\\w*)\\s+(?:телефон|смартфон|айфон)\\w*"
    r"|(?:телефон|смартфон|айфон|iphone)\\w*.{0,40}"
    r"(?:в\\s+продаж|прода[её]т|на\\s+продаж|в\\s+наличи|есть\\s+ли)"
    r"|(?:есть|имеете|прода[её]те?|покаж|скин|подбер|интересу)."
    r"{0,50}(?:телефон|смартфон|айфон)\\w*"
    r")",
    re.IGNORECASE,
)

# «б/у дисплей / корпус / АКБ» — не про целые телефоны
_USED_PHONES_PART_GUARD_RE = re.compile(
    r"дисплей|экран|аккумулятор|\\bакб\\b|батаре|камер|корпус|шлейф|крышк|"
    r"плат[аы]|разъ[её]м|стекл|тачскрин|динамик|вибро|антенн|кнопк|"
    r"запчаст|модул",
    re.IGNORECASE,
)


def is_used_phones_stock_ask(message: str) -> bool:
    """Клиент спрашивает про б/у / целые телефоны в продаже (не запчасть)."""
    t = _t(message or "").strip()
    if not t or len(t) > 400:
        return False
    if _USED_PHONES_PART_GUARD_RE.search(t):
        # «телефон» в «для телефона» при запросе запчасти — не наш кейс
        return False
    if not _USED_PHONES_ASK_RE.search(t):
        return False
    # Нужен намёк на телефон/айфон как товар, не «номер телефона»
    if re.search(r"номер\\s+(?:телефона|тел)|whatsapp|ватсап|телеграм", t):
        return False
    return True


def pick_used_phones_look_reply() -> str:
    import random

    return random.choice(USED_PHONES_LOOK_VARIANTS)


def format_phone_devices_catalog_block(results: list) -> str:
    if not results:
        return USED_PHONES_NOT_FOUND
    lines = [USED_PHONES_CATALOG_INTRO]
    for sr in results:
        price = sr.get("price")
        price_s = f"{price}₽" if price is not None else "—"
        lines.append(
            f"• {sr.get('title') or 'Лот'} — {price_s}\\n"
            f"{sr.get('url') or ''}"
        )
    return "\\n".join(lines).strip()
''',
    "faq_used_phones",
)


# --- avito_service: list whole-phone devices ---
must_replace(
    AVITO,
    '''    async def search_items(self, query: str, limit: int = 3) -> list:
        """Search items in DB by keywords. Returns list of {avito_item_id, title, price, url}"""
''',
    '''    async def list_phone_devices(self, limit: int = 40) -> list:
        """Active whole-phone lots (sheet «Телефоны»), not spare parts misfiled there."""
        try:
            from app.core.database import async_session_maker
            from app.models import Item
            from sqlalchemy import select
            from app.services.faq_rules import is_phone_listing

            async with async_session_maker() as session:
                result = await session.execute(
                    select(Item)
                    .where(Item.is_active == 1)
                    .order_by(Item.price_rub.asc().nullslast())
                )
                rows = result.scalars().all()
            out = []
            for item in rows:
                title = item.title or ""
                category = item.category or ""
                if not is_phone_listing(category, title):
                    continue
                # Prefer phone categories; still allow title-detected devices
                cat_l = category.lower()
                if "телефон" not in cat_l and "iphone" not in title.lower() and "айфон" not in title.lower():
                    continue
                url = item.url or (
                    f"https://www.avito.ru/{item.avito_item_id}"
                    if item.avito_item_id
                    else ""
                )
                out.append(
                    {
                        "avito_item_id": item.avito_item_id,
                        "title": title,
                        "price": item.price_rub,
                        "url": url,
                        "category": category,
                        "description": item.description or "",
                    }
                )
                if len(out) >= limit:
                    break
            return out
        except Exception as e:
            logger.error("list_phone_devices_failed", error=str(e))
            return []

    async def search_items(self, query: str, limit: int = 3) -> list:
        """Search items in DB by keywords. Returns list of {avito_item_id, title, price, url}"""
''',
    "avito_list_phones",
)


# --- conversation_service: imports ---
must_replace(
    CONV,
    '''    answer_pickup_item_price,
''',
    '''    answer_pickup_item_price,
    is_used_phones_stock_ask,
    pick_used_phones_look_reply,
    format_phone_devices_catalog_block,
    USED_PHONES_NOT_FOUND,
''',
    "conv_imports",
)


# Wire after address/office block, before OOS — find a stable anchor
# Use the oos_sim / avail section start: "После «Должен быть… доставкой хотите?»"
# Better: right before "# --- После «Должен быть" or before housing stock.
# Put early after address: after office_find / visit, before oos.

anchor = '''        # --- После «Должен быть… доставкой хотите?» ---
        avail_delivery = answer_avail_delivery_followup(current_message, history)
'''

insert = '''        # --- Б/У / целые телефоны в продаже → «сейчас посмотрю» + подборка ---
        if is_used_phones_stock_ask(current_message):
            phones = await self.avito.list_phone_devices(limit=40)
            if item_id:
                phones = [
                    p
                    for p in (phones or [])
                    if str(p.get("avito_item_id")) != str(item_id)
                ]
            look = pick_used_phones_look_reply()
            catalog = format_phone_devices_catalog_block(phones)
            if not phones:
                await self.telegram.send_to_all_admins(
                    f"\\U0001F4F1 <b>Клиент спросил про б/у телефоны — в каталоге пусто</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\u2753 {(current_message or '')[:200]}"
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
            return {
                "text": f"{greeting_prefix}{look}",
                "after_send": [
                    {"type": "text", "content": catalog},
                ],
            }

''' + anchor

must_replace(CONV, anchor, insert, "conv_wire")

import py_compile

for p in (FAQ, CONV, AVITO):
    py_compile.compile(str(p), doraise=True)
    print(f"COMPILE_OK {p.name}")
