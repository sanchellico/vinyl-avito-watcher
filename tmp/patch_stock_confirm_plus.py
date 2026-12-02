#!/usr/bin/env python3
"""Stock confirm via Telegram «+» + soft address alert labels."""
from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
GATE = Path("/root/avito-bot/app/services/office_invite_gate.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found in {path}")
    if text.count(old) != 1:
        raise SystemExit(f"FAIL {label}: expected 1 match, got {text.count(old)} in {path}")
    path.write_text(text.replace(old, new), encoding="utf-8")
    print(f"OK {label}")


# --- 1) Soften address alert labels (ask ≠ driving) ---
must_replace(
    GATE,
    '"address": "спрашивает адрес / едет",',
    '"address": "спрашивает адрес",',
    "admin_alert_address_label",
)
must_replace(
    GATE,
    '"address": "клиент спрашивает адрес / едет",',
    '"address": "клиент спрашивает адрес",',
    "normal_alert_address_label",
)

# --- 2) faq_rules: stock confirm replies + pending + detector ---
FAQ_OLD = '''def needs_stock_seller_summon(reply: Optional[str]) -> bool:
    return (reply or "").strip() == STOCK_CHECK_SUMMON_REPLY
'''

FAQ_NEW = '''def needs_stock_seller_summon(reply: Optional[str]) -> bool:
    return (reply or "").strip() == STOCK_CHECK_SUMMON_REPLY


# --- Telegram «+» на уведомлении о наличии → клиенту подтверждение ---
STOCK_CONFIRM_PENDING_KEY = "bot:stock_confirm_pending:{chat_id}"
STOCK_CONFIRM_PENDING_TTL_SEC = 3 * 3600

STOCK_CONFIRMED_VARIANTS = (
    "Да, есть. Можете оформить через Авито Доставку или заказать на самовывоз — "
    "как вам будет комфортнее?",
    "Да, пока в наличии. Можно через Авито Доставку или самовывоз — "
    "как вам удобнее сделать?",
    "Всё ещё в продаже. Можете приобрести через Авито Доставку или заказать "
    "на самовывоз — как вам будет комфортнее?",
)

_STOCK_PRESENCE_ALERT_MARKERS = (
    "проверить наличие на складе",
    "товар не найден в каталоге",
    "наличие на складе",
    "stock_confirm",
)


def pick_stock_confirmed_reply() -> str:
    return random.choice(STOCK_CONFIRMED_VARIANTS)


def is_stock_presence_alert(reply_text: str) -> bool:
    t = (reply_text or "").lower()
    if not t:
        return False
    return any(m in t for m in _STOCK_PRESENCE_ALERT_MARKERS)


def _stock_confirm_pending_key(chat_id: str) -> str:
    return STOCK_CONFIRM_PENDING_KEY.format(chat_id=chat_id)


def set_stock_confirm_pending(chat_id: str, reason: str = "stock") -> None:
    """Mark chat: seller «+» in Telegram should confirm availability to client."""
    if not chat_id:
        return
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        r.setex(
            _stock_confirm_pending_key(chat_id),
            STOCK_CONFIRM_PENDING_TTL_SEC,
            (reason or "stock")[:80],
        )
    except Exception:
        pass


def get_stock_confirm_pending(chat_id: str) -> Optional[str]:
    if not chat_id:
        return None
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        return r.get(_stock_confirm_pending_key(chat_id))
    except Exception:
        return None


def clear_stock_confirm_pending(chat_id: str) -> None:
    if not chat_id:
        return
    try:
        import redis as _redis
        from app.core.config import settings as _settings

        r = _redis.from_url(_settings.REDIS_URL, decode_responses=True)
        r.delete(_stock_confirm_pending_key(chat_id))
    except Exception:
        pass
'''

must_replace(FAQ, FAQ_OLD, FAQ_NEW, "faq_stock_confirm_helpers")

# Ensure random is imported in faq_rules (already used heavily)
faq_text = FAQ.read_text(encoding="utf-8")
if "import random" not in faq_text:
    raise SystemExit("FAIL: random not imported in faq_rules")

# --- 3) conversation_service: import + set pending on stock alerts ---
CONV_IMPORT_OLD = '''    answer_serious_stock_check,
    needs_stock_seller_summon,
'''
CONV_IMPORT_NEW = '''    answer_serious_stock_check,
    needs_stock_seller_summon,
    set_stock_confirm_pending,
'''
must_replace(CONV, CONV_IMPORT_OLD, CONV_IMPORT_NEW, "conv_import_stock_pending")

# Helper snippet after each stock alert send
STOCK_HINT = (
    "\\n\\nОтветьте <b>+</b> — клиенту уйдёт подтверждение наличия "
    "(доставка / самовывоз)."
)

# Serious stock summon block
SERIOUS_OLD = '''            if needs_stock_seller_summon(serious_stock):
                await self.telegram.send_to_all_admins(
                    f"\\U0001F6A8 <b>ВАЖНО — клиент серьёзно настроен, проверить наличие на складе!</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\u2753 {(current_message or '')[:200]}"
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
                from app.api.webhook import (
                    _activate_human_takeover,
                    _persist_human_takeover,
                )
                _activate_human_takeover(avito_chat_id)
                await _persist_human_takeover(self.session, avito_chat_id)
'''

SERIOUS_NEW = '''            if needs_stock_seller_summon(serious_stock):
                await self.telegram.send_to_all_admins(
                    f"\\U0001F6A8 <b>ВАЖНО — клиент серьёзно настроен, проверить наличие на складе!</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\u2753 {(current_message or '')[:200]}"
                    f"\\n\\nОтветьте <b>+</b> — клиенту уйдёт подтверждение наличия "
                    f"(доставка / самовывоз)."
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
                set_stock_confirm_pending(avito_chat_id, "serious_stock")
                from app.api.webhook import (
                    _activate_human_takeover,
                    _persist_human_takeover,
                )
                _activate_human_takeover(avito_chat_id)
                await _persist_human_takeover(self.session, avito_chat_id)
'''
must_replace(CONV, SERIOUS_OLD, SERIOUS_NEW, "serious_stock_pending")

# Three "товар не найден" blocks — make unique enough. Use replace_all carefully.
NOT_FOUND_MARKER = (
    'f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"'
)

conv = CONV.read_text(encoding="utf-8")
if conv.count(NOT_FOUND_MARKER) < 1:
    # try without escaped - the file has real newlines in f-strings
    pass

# Read actual not-found block pattern from file
import re as _re

# Pattern: after send_to_all_admins with "товар не найден", before takeover / return
# We'll insert set_stock_confirm_pending after each such alert.

nf_pattern = _re.compile(
    r'(await self\.telegram\.send_to_all_admins\(\n'
    r'\s*f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"\n'
    r'.*?'
    r'f"<code>reply:\{avito_chat_id\}</code>"\n'
    r'\s*\))\n',
    _re.DOTALL,
)

matches = list(nf_pattern.finditer(conv))
if not matches:
    # File uses real emoji / unicode escapes differently - search simpler
    count = conv.count("ВАЖНО — товар не найден в каталоге")
    print(f"not_found_alert_count={count}")
    if count < 1:
        raise SystemExit("FAIL: no not-found alerts found")

    # Insert pending after each closing of that send block by unique follow-ups
    inserts = 0
    # Approach: after each occurrence of the catalog-not-found subject line's
    # following reply:code closing paren, if set_stock not already next
    needle = 'f"<code>reply:{avito_chat_id}</code>"\n        )'
    # Too ambiguous. Do per unique surrounding context.

    blocks = [
        (
            '''        await self.telegram.send_to_all_admins(
            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
            f"\\U0001F464 {client_name}\\n"
            f"\\U0001F4E6 {title or 'Не указан'}\\n"
            f"\\u2753 {current_message[:200]}\\n"
            f"\\U0001F50D Запрос: {query}\\n\\n"
            f"<code>reply:{avito_chat_id}</code>"
        )
        from app.api.webhook import _human_takeover''',
            '''        await self.telegram.send_to_all_admins(
            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
            f"\\U0001F464 {client_name}\\n"
            f"\\U0001F4E6 {title or 'Не указан'}\\n"
            f"\\u2753 {current_message[:200]}\\n"
            f"\\U0001F50D Запрос: {query}\\n\\n"
            f"Ответьте <b>+</b> — клиенту уйдёт подтверждение наличия "
            f"(доставка / самовывоз).\\n\\n"
            f"<code>reply:{avito_chat_id}</code>"
        )
        set_stock_confirm_pending(avito_chat_id, "not_found_catalog")
        from app.api.webhook import _human_takeover''',
            "not_found_with_query",
        ),
        (
            '''                        await self.telegram.send_to_all_admins(
                            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                            f"\\U0001F464 {client_name}\\n"
                            f"\\U0001F4E6 {title or 'Не указан'}\\n"
                            f"\\u2753 {current_message[:200]}"
                            f"\\n\\n<code>reply:{avito_chat_id}</code>"
                        )
                        from app.api.webhook import _human_takeover
                        import time as _time
                        _human_takeover[avito_chat_id] = _time.time()
                        return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Direct product request with model''',
            '''                        await self.telegram.send_to_all_admins(
                            f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                            f"\\U0001F464 {client_name}\\n"
                            f"\\U0001F4E6 {title or 'Не указан'}\\n"
                            f"\\u2753 {current_message[:200]}"
                            f"\\n\\nОтветьте <b>+</b> — клиенту уйдёт подтверждение наличия "
                            f"(доставка / самовывоз)."
                            f"\\n\\n<code>reply:{avito_chat_id}</code>"
                        )
                        set_stock_confirm_pending(avito_chat_id, "not_found_catalog")
                        from app.api.webhook import _human_takeover
                        import time as _time
                        _human_takeover[avito_chat_id] = _time.time()
                        return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Direct product request with model''',
            "not_found_clarification",
        ),
        (
            '''                await self.telegram.send_to_all_admins(
                    f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\u2753 {current_message[:200]}"
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
                from app.api.webhook import _human_takeover
                import time as _time
                _human_takeover[avito_chat_id] = _time.time()
                return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Клиент хочет Почту России''',
            '''                await self.telegram.send_to_all_admins(
                    f"\\U0001F6A8 <b>ВАЖНО — товар не найден в каталоге!</b>\\n\\n"
                    f"\\U0001F464 {client_name}\\n"
                    f"\\U0001F4E6 {title or 'Не указан'}\\n"
                    f"\\u2753 {current_message[:200]}"
                    f"\\n\\nОтветьте <b>+</b> — клиенту уйдёт подтверждение наличия "
                    f"(доставка / самовывоз)."
                    f"\\n\\n<code>reply:{avito_chat_id}</code>"
                )
                set_stock_confirm_pending(avito_chat_id, "not_found_catalog")
                from app.api.webhook import _human_takeover
                import time as _time
                _human_takeover[avito_chat_id] = _time.time()
                return {"text": f"{greeting_prefix}Гляну на складе, чуть позже вернусь с ответом."}

        # --- Клиент хочет Почту России''',
            "not_found_direct_product",
        ),
    ]

    for old, new, label in blocks:
        must_replace(CONV, old, new, label)
else:
    print(f"regex matched {len(matches)} — unexpected path")
    raise SystemExit("unexpected regex match path")

# --- 4) webhook: handle + on stock alerts ---
WH_OLD = '''                    # Свободный текст продавца — обычная пересылка, снимаем ожидание
                    clear_pending(avito_chat_id)
                    mark_approved(avito_chat_id)

                try:
                    from app.services.avito_service import AvitoService
                    avito = AvitoService()
                    await avito.send_message(avito_chat_id, text)
                    _activate_human_takeover(avito_chat_id)
                    await _persist_human_takeover(session, avito_chat_id)
                    await _send(f"✅ Отправлено клиенту в Авито")
                    logger.info("telegram_reply_to_avito", avito_chat_id=avito_chat_id, text=text[:100])
                except Exception as e:
                    await _send(f"❌ Не удалось отправить: {e}")
                    logger.error("telegram_reply_to_avito_failed", error=str(e))
                return {"status": "ok"}
'''

WH_NEW = '''                    # Свободный текст продавца — обычная пересылка, снимаем ожидание
                    clear_pending(avito_chat_id)
                    mark_approved(avito_chat_id)

                # --- Наличие: «+» на уведомлении → подтвердить клиенту ---
                try:
                    from app.services.office_invite_gate import is_confirm as _is_stock_ok
                    from app.services.faq_rules import (
                        is_stock_presence_alert,
                        get_stock_confirm_pending,
                        clear_stock_confirm_pending,
                        pick_stock_confirmed_reply,
                    )
                    _stock_pend = get_stock_confirm_pending(avito_chat_id)
                    _stock_alert = is_stock_presence_alert(reply_text)
                except Exception:
                    _is_stock_ok = None
                    _stock_pend = None
                    _stock_alert = False
                    pick_stock_confirmed_reply = None
                    clear_stock_confirm_pending = None

                if (
                    _is_stock_ok
                    and _is_stock_ok(text)
                    and (_stock_pend or _stock_alert)
                    and pick_stock_confirmed_reply
                ):
                    try:
                        from app.services.avito_service import AvitoService
                        avito = AvitoService()
                        stock_msg = pick_stock_confirmed_reply()
                        await avito.send_message(avito_chat_id, stock_msg)
                        _register_bot_message(avito_chat_id, stock_msg)
                        if clear_stock_confirm_pending:
                            clear_stock_confirm_pending(avito_chat_id)
                        # Бот продолжает диалог — снимаем паузу takeover
                        await _clear_human_takeover(session, avito_chat_id)
                        await _send(
                            "✅ Наличие подтверждено клиенту "
                            "(Авито Доставка / самовывоз). Бот снова отвечает."
                        )
                        logger.info(
                            "stock_confirm_plus",
                            avito_chat_id=avito_chat_id,
                            preview=stock_msg[:80],
                        )
                    except Exception as e:
                        await _send(f"❌ Не удалось подтвердить наличие: {e}")
                        logger.error("stock_confirm_plus_failed", error=str(e))
                    return {"status": "ok"}

                try:
                    from app.services.avito_service import AvitoService
                    avito = AvitoService()
                    await avito.send_message(avito_chat_id, text)
                    _activate_human_takeover(avito_chat_id)
                    await _persist_human_takeover(session, avito_chat_id)
                    await _send(f"✅ Отправлено клиенту в Авито")
                    logger.info("telegram_reply_to_avito", avito_chat_id=avito_chat_id, text=text[:100])
                except Exception as e:
                    await _send(f"❌ Не удалось отправить: {e}")
                    logger.error("telegram_reply_to_avito_failed", error=str(e))
                return {"status": "ok"}
'''

must_replace(WEBHOOK, WH_OLD, WH_NEW, "webhook_stock_plus")

print("ALL PATCHES APPLIED")
