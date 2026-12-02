#!/usr/bin/env python3
"""Phones: pickup discount capped at 1500₽; parts/accessories keep ~6.5%."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
AVITO = Path("/root/avito-bot/app/services/avito_service.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old not found in {path}")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1, got {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


# --- 1) faq_rules: phone detect + capped discount + answer_pickup_item_price ---
must_replace(
    FAQ,
    '''def _pickup_discount_price(price_str: str) -> Optional[int]:
    digits = re.sub(r"\\D", "", price_str or "")
    if not digits:
        return None
    p = int(digits)
    discount = max(100, int(round(p * 0.065 / 100)) * 100)
    return int(round((p - discount) / 100)) * 100


def try_faq_response(
    *,
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    alternative: Optional[Dict] = None,
    is_front_glass_context: bool = False,
) -> Optional[str]:
''',
    '''PHONE_CATEGORY_RE = re.compile(r"телефон", re.IGNORECASE)

# Title looks like a whole device (not a spare part / accessory listing).
_PHONE_TITLE_DEVICE_RE = re.compile(
    r"\biphone\b|\bайфон\b|\bsamsung\b|\bgalaxy\b|\bxiaomi\b|\bredmi\b|"
    r"\bpixel\b|\bhonor\b|\brealme\b|\bтелефон\b|\bсмартфон\b",
    re.IGNORECASE,
)
_PHONE_TITLE_PART_BLOCK_RE = re.compile(
    r"дисплей|экран|аккумулятор|\bакб\b|батаре|камер|корпус|шлейф|крышк|"
    r"плат[аы]|разъ[её]м|стекл|тачскрин|динамик|вибро|антенн|кнопк|"
    r"симов|sim[\s-]?лоток|зарядк|кабел|чехол|плёнк|пленк|адаптер|"
    r"программатор|инструмент|контроллер",
    re.IGNORECASE,
)

PICKUP_PRICE_PHONE_CAP_RUB = 1500

_PICKUP_PRICE_Q_RE = re.compile(
    r"(?:скольк|какая\s+цена|по\s+чём|почем|цена|стоим|торг|скидк).{0,40}самовывоз|"
    r"самовывоз.{0,40}(?:скольк|цена|стоим|скидк|торг|дешев)|"
    r"при\s+самовывозе|"
    r"самовывозом\s+(?:скольк|поч[её]м|какая)|"
    r"а\s+самовывоз",
    re.IGNORECASE,
)


def is_phone_listing(category: str = "", title: str = "") -> bool:
    """True for Avito sheet «Телефоны» (whole devices), not parts/accessories."""
    if PHONE_CATEGORY_RE.search(category or ""):
        return True
    t = title or ""
    if not t:
        return False
    if _PHONE_TITLE_PART_BLOCK_RE.search(t):
        return False
    return bool(_PHONE_TITLE_DEVICE_RE.search(t))


def _pickup_discount_price(
    price_str: str,
    *,
    category: str = "",
    title: str = "",
) -> Optional[int]:
    digits = re.sub(r"\\D", "", price_str or "")
    if not digits:
        return None
    p = int(digits)
    discount = max(100, int(round(p * 0.065 / 100)) * 100)
    # Телефоны: скидка при самовывозе не больше 1500 ₽
    if is_phone_listing(category, title):
        discount = min(discount, PICKUP_PRICE_PHONE_CAP_RUB)
    return int(round((p - discount) / 100)) * 100


def answer_pickup_item_price(
    message: str,
    *,
    price: str = "",
    category: str = "",
    title: str = "",
    description: str = "",
    history: Optional[List[Dict[str, Any]]] = None,
    is_front_glass: bool = False,
) -> Optional[str]:
    """«Сколько при самовывозе?» по цене товара (не работа/установка)."""
    msg = message or ""
    if not price or not _PICKUP_PRICE_Q_RE.search(msg):
        return None
    if _is_repair_install_context(
        msg, title, history, is_front_glass=is_front_glass
    ):
        return None
    pickup = _pickup_discount_price(price, category=category, title=title)
    if not pickup:
        return None
    return f"При самовывозе — {pickup} ₽."


def try_faq_response(
    *,
    message: str,
    title: str = "",
    description: str = "",
    price: str = "",
    category: str = "",
    alternative: Optional[Dict] = None,
    is_front_glass_context: bool = False,
) -> Optional[str]:
''',
    "faq_pickup_phone_cap",
)

must_replace(
    FAQ,
    '''    if re.search(r"самовывоз", msg) and price:
        if _is_repair_install_context(message, title, None, is_front_glass=is_front_glass_context):
            return None
        pickup = _pickup_discount_price(price)
        if pickup:
            return f"При самовывозе — {pickup} ₽."
''',
    '''    if re.search(r"самовывоз", msg) and price:
        if _is_repair_install_context(message, title, None, is_front_glass=is_front_glass_context):
            return None
        pickup = _pickup_discount_price(price, category=category, title=title)
        if pickup:
            return f"При самовывозе — {pickup} ₽."
''',
    "faq_try_faq_pickup_call",
)


# --- 2) avito_service: load category into chat context ---
must_replace(
    AVITO,
    '''                # Fetch item description from DB
                item_id = ctx_value.get("id")
                if item_id:
                    result["description"] = await self._get_item_description_from_db(item_id)
                
                _chat_context_cache[chat_id] = result
''',
    '''                # Fetch item description + category from DB
                item_id = ctx_value.get("id")
                if item_id:
                    db_meta = await self._get_item_meta_from_db(item_id)
                    result["description"] = db_meta.get("description") or ""
                    result["category"] = db_meta.get("category") or ""
                
                _chat_context_cache[chat_id] = result
''',
    "avito_ctx_category",
)

must_replace(
    AVITO,
    '''        return {"item_id": None, "title": "", "price": "", "url": "", "description": "", "client_name": "Клиент", "fetched_at": now}

    async def _get_item_description_from_db(self, item_id: int) -> str:
        """Get item description from local DB"""
        try:
            from app.core.database import async_session_maker
            from app.models import Item
            from sqlalchemy import select

            async with async_session_maker() as session:
                result = await session.execute(
                    select(Item.description).where(Item.avito_item_id == item_id)
                )
                row = result.scalar_one_or_none()
                if row:
                    return row
        except Exception as e:
            logger.warning("item_description_db_failed", item_id=item_id, error=str(e))
        return ""
''',
    '''        return {
            "item_id": None,
            "title": "",
            "price": "",
            "url": "",
            "description": "",
            "category": "",
            "client_name": "Клиент",
            "fetched_at": now,
        }

    async def _get_item_meta_from_db(self, item_id: int) -> dict:
        """Get item description + category from local DB."""
        try:
            from app.core.database import async_session_maker
            from app.models import Item
            from sqlalchemy import select

            async with async_session_maker() as session:
                result = await session.execute(
                    select(Item.description, Item.category).where(
                        Item.avito_item_id == item_id
                    )
                )
                row = result.one_or_none()
                if row:
                    return {
                        "description": row[0] or "",
                        "category": row[1] or "",
                    }
        except Exception as e:
            logger.warning("item_meta_db_failed", item_id=item_id, error=str(e))
        return {"description": "", "category": ""}

    async def _get_item_description_from_db(self, item_id: int) -> str:
        """Get item description from local DB"""
        meta = await self._get_item_meta_from_db(item_id)
        return meta.get("description") or ""
''',
    "avito_meta_helper",
)


# --- 3) conversation_service: import + wire + pass category to item context ---
must_replace(
    CONV,
    '''    answer_parts_price_bargain,
    needs_parts_bargain_master_summon,
''',
    '''    answer_parts_price_bargain,
    answer_pickup_item_price,
    needs_parts_bargain_master_summon,
''',
    "conv_import_pickup",
)

must_replace(
    CONV,
        '''        title = chat_ctx.get("title", "")
        price = chat_ctx.get("price", "")
        if title:
            item_context_parts.append(f"Товар в объявлении: {title}")
        if price:
            item_context_parts.append(f"Цена: {price}")
        
        client_name = chat_ctx.get("client_name", "")
        if client_name and client_name != "Клиент":
            item_context_parts.append(f"Имя клиента: {client_name}")
        
        description = chat_ctx.get("description", "")
        if description:
            item_context_parts.append(f"Описание объявления: {description}")
''',
        '''        title = chat_ctx.get("title", "")
        price = chat_ctx.get("price", "")
        category = chat_ctx.get("category", "") or ""
        if title:
            item_context_parts.append(f"Товар в объявлении: {title}")
        if price:
            item_context_parts.append(f"Цена: {price}")
        if category:
            item_context_parts.append(f"Раздел каталога: {category}")
        
        client_name = chat_ctx.get("client_name", "")
        if client_name and client_name != "Клиент":
            item_context_parts.append(f"Имя клиента: {client_name}")
        
        description = chat_ctx.get("description", "")
        if description:
            item_context_parts.append(f"Описание объявления: {description}")
''',
    "conv_category_ctx",
)

must_replace(
    CONV,
    '''            if early_install:
                if _is_battery_listing_or_msg(current_message, title):
                    early_install = (
                        f"{early_install.rstrip()} {battery_install_prep_tip()}"
                    )
                return {"text": f"{greeting_prefix}{early_install}"}

            # --- Итого / «на круг» / торг по установке (самовывоз, без «доставка финальная») ---
''',
    '''            if early_install:
                if _is_battery_listing_or_msg(current_message, title):
                    early_install = (
                        f"{early_install.rstrip()} {battery_install_prep_tip()}"
                    )
                return {"text": f"{greeting_prefix}{early_install}"}

            # --- Цена товара при самовывозе (телефоны ≤1500₽ скидки; запчасти ~6.5%) ---
            pickup_price = answer_pickup_item_price(
                current_message,
                price=price,
                category=category,
                title=title,
                description=description,
                history=history,
                is_front_glass=is_fg_early,
            )
            if pickup_price:
                return {"text": f"{greeting_prefix}{pickup_price}"}

            # --- Итого / «на круг» / торг по установке (самовывоз, без «доставка финальная») ---
''',
    "conv_wire_pickup",
)


# --- 4) llm_prompts: phone cap rule ---
must_replace(
    PROMPT,
    '''ВАЖНО: Если клиент спрашивает "а сколько при самовывозе?" про ЦЕНУ ТОВАРА — называй цену на 6-7% меньше от указанной, с округлением до 100 ₽. Например: цена 7500 → скидка ~500 → при самовывозе 7000 ₽.
''',
    '''ВАЖНО: Если клиент спрашивает "а сколько при самовывозе?" про ЦЕНУ ТОВАРА:
- раздел «Телефоны» (целый телефон/смартфон, не запчасть) — скидка НЕ больше 1500 ₽ от цены объявления, округление до 100 ₽. Пример: 37 600 → при самовывозе 36 100 ₽. НЕ округляй до «около 35 000».
- разделы «Аксессуары» / «Запчасти» и прочие запчасти — по-старому: на 6-7% меньше, округление до 100 ₽. Пример: 7500 → скидка ~500 → 7000 ₽.
''',
    "prompt_phone_cap",
)

must_replace(
    PROMPT,
    '''Отвечай как на торг по запчасти: для доставки цена финальная, при самовывозе возможна небольшая скидка (6–7%). Либо зови мастера на 3–5% — но не режь цену сам.
''',
    '''Отвечай как на торг по запчасти: для доставки цена финальная, при самовывозе возможна небольшая скидка (запчасти/аксессуары 6–7%; телефоны — не больше 1500 ₽). Либо зови мастера на 3–5% — но не режь цену сам.
''',
    "prompt_bargain_phone_note",
)

print("ALL OK")
