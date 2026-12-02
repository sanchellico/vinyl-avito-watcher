#!/usr/bin/env python3
"""Never send office address in Avito chat — pickup order unlocks it; chat share = 24h block."""
from __future__ import annotations

from pathlib import Path

FAQ = Path("/root/avito-bot/app/services/faq_rules.py")
CONV = Path("/root/avito-bot/app/services/conversation_service.py")
PROMPT = Path("/root/avito-bot/app/services/llm_prompts.py")
GATE = Path("/root/avito-bot/app/services/office_invite_gate.py")
WEBHOOK = Path("/root/avito-bot/app/api/webhook.py")


def must_replace(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"FAIL {label}: old block not found in {path}")
    path.write_text(text.replace(old, new, 1))
    print(f"OK {label}")


ADDRESS_OLD = '''def answer_office_find_question(message: str) -> Optional[str]:
    if not is_client_on_site_signal(message):
        return None
    return "На втором этаже — серая железная дверь, офис 244."


ADDRESS_DIRECTIONS_RE = re.compile(
    r"(?:какой|где).{0,15}(?:адрес|находит)|где\\s+вы\\s+наход|"
    r"как\\s+до\\s+вас|как\\s+добраться|как\\s+вас\\s+найти",
    re.IGNORECASE,
)


def answer_address_directions(message: str) -> Optional[str]:
    if not ADDRESS_DIRECTIONS_RE.search(_t(message)):
        return None
    return 'ул. Ефимова 1/4, БЦ «Сенная-4», 2 этаж, офис 244, рядом с м. Сенная Площадь. Ориентир: на втором этаже — серая железная дверь.'
'''

ADDRESS_NEW = '''# Авито блокирует диалог ~на сутки, если продавец пишет адрес в чате.
# Адрес клиент видит только после оформления самовывоза в Авито.
ADDRESS_VIA_AVITO_PICKUP_REPLY = (
    "К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого "
    "блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите "
    "в Авито заказ на самовывоз — адрес откроется у вас в заказе."
)

ADDRESS_ON_SITE_NO_CHAT_REPLY = (
    "В чате адрес и ориентиры подсказать не могу — Авито после этого блокирует диалог "
    "примерно на сутки. Если уже оформили самовывоз, смотрите адрес в заказе на Авито; "
    "если ещё нет — оформите самовывоз, и пункт выдачи станет виден там."
)


def answer_office_find_question(message: str) -> Optional[str]:
    if not is_client_on_site_signal(message):
        return None
    return ADDRESS_ON_SITE_NO_CHAT_REPLY


ADDRESS_DIRECTIONS_RE = re.compile(
    r"(?:какой|где).{0,15}(?:адрес|находит)|где\\s+вы\\s+наход|"
    r"как\\s+до\\s+вас|как\\s+добраться|как\\s+вас\\s+найти",
    re.IGNORECASE,
)


def answer_address_directions(message: str) -> Optional[str]:
    if not ADDRESS_DIRECTIONS_RE.search(_t(message)):
        return None
    return ADDRESS_VIA_AVITO_PICKUP_REPLY
'''

must_replace(FAQ, ADDRESS_OLD, ADDRESS_NEW, "faq address → avito pickup only")


# try_faq_response hardcoded address pair
must_replace(
    FAQ,
    '''        (r"(?:какой|где).{0,15}(?:адрес|находит)|где\\s+вы\\s+наход|как\\s+до\\s+вас|как\\s+добраться|как\\s+вас\\s+найти",
         'ул. Ефимова 1/4, БЦ «Сенная-4», 2 этаж, офис 244, рядом с м. Сенная Площадь. Ориентир: на втором этаже — серая железная дверь.'),''',
    '''        (r"(?:какой|где).{0,15}(?:адрес|находит)|где\\s+вы\\s+наход|как\\s+до\\s+вас|как\\s+добраться|как\\s+вас\\s+найти",
         ADDRESS_VIA_AVITO_PICKUP_REPLY),''',
    "try_faq_response address pair",
)


# Always sanitize address leaks (not only during 10–16 gate)
must_replace(
    GATE,
    '''def sanitize_address_leak(text: str, chat_id: str = "") -> str:
    """If gate is on and chat not approved, strip leaked address/invite copy."""
    if not text or not needs_gate(chat_id):
        return text
    if not ADDRESS_LEAK_RE.search(text):
        return text
    return HOLDING_REPLY
''',
    '''def sanitize_address_leak(text: str, chat_id: str = "") -> str:
    """Never let office address / door cues leave the bot into Avito chat."""
    if not text or not ADDRESS_LEAK_RE.search(text):
        return text
    try:
        from app.services.faq_rules import ADDRESS_VIA_AVITO_PICKUP_REPLY
        return ADDRESS_VIA_AVITO_PICKUP_REPLY
    except Exception:
        return (
            "К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого "
            "блокирует диалог примерно на сутки. Оформите самовывоз в Авито — адрес "
            "откроется у вас в заказе."
        )
''',
    "always strip address leaks",
)


# Expand leak regex a bit (БЦ Сенная, м. Сенная)
must_replace(
    GATE,
    '''ADDRESS_LEAK_RE = re.compile(
    r"ефимова|сенная-?4|офис\\s*№?\\s*244|офис\\s+244|"
    r"работаем\\s+пн|по\\s+предварительной\\s+записи|"
    r"желательно\\s+предупредить\\s+о\\s+визите",
    re.IGNORECASE,
)
''',
    '''ADDRESS_LEAK_RE = re.compile(
    r"ефимова|сенная-?4|б\\s*/?\\s*ц\\s*«?сенная|м\\.?\\s*сенная|"
    r"офис\\s*№?\\s*244|офис\\s+244|серая\\s+железная\\s+дверь|"
    r"работаем\\s+пн|по\\s+предварительной\\s+записи|"
    r"желательно\\s+предупредить\\s+о\\s+визите",
    re.IGNORECASE,
)
''',
    "expand address leak regex",
)


# Admin alert copy
must_replace(
    GATE,
    '''        f"10–16 МСК (в т.ч. выходные): адрес клиенту уйдёт только после вашего «ок».\\n\\n"
        f"👤 {client_name or 'Клиент'}\\n"
        f"📦 {title or 'Не указан'}\\n"
        f"💬 {(client_message or '')[:300]}\\n\\n"
        f"Ответьте на это сообщение:\\n"
        f"<b>ок</b> / <b>да</b> / <b>+</b> — отправить адрес/приглашение\\n"
        f"<b>нет</b> — отказать в визите сейчас\\n"
''',
    '''        f"10–16 МСК (в т.ч. выходные): ответ клиенту уйдёт только после вашего «ок».\\n"
        f"⚠️ Адрес в чат Авито не пишем — блокирует диалог ~на сутки; клиенту "
        f"нужно оформить самовывоз в Авито.\\n\\n"
        f"👤 {client_name or 'Клиент'}\\n"
        f"📦 {title or 'Не указан'}\\n"
        f"💬 {(client_message or '')[:300]}\\n\\n"
        f"Ответьте на это сообщение:\\n"
        f"<b>ок</b> / <b>да</b> / <b>+</b> — отправить ответ (без адреса, про самовывоз)\\n"
        f"<b>нет</b> — отказать в визите сейчас\\n"
''',
    "admin alert no-address policy",
)


# Webhook: on confirm, never send raw address — force pickup reply
must_replace(
    WEBHOOK,
    '''                    if is_confirm(text):
                        invite = (_pend.get("invite_text") or "").strip()
                        if not invite:
                            clear_pending(avito_chat_id)
                            await _send("❌ Нет текста приглашения в ожидании")
                            return {"status": "ok"}
                        try:
                            await avito.send_message(avito_chat_id, invite)
                            _register_bot_message(avito_chat_id, invite)
                            mark_approved(avito_chat_id)
                            clear_pending(avito_chat_id)
                            _activate_human_takeover(avito_chat_id)
                            await _persist_human_takeover(session, avito_chat_id)
                            await _send(
                                "✅ Адрес/приглашение отправлено клиенту "
                                "(подтверждение офиса)"
                            )
''',
    '''                    if is_confirm(text):
                        invite = (_pend.get("invite_text") or "").strip()
                        if not invite:
                            clear_pending(avito_chat_id)
                            await _send("❌ Нет текста приглашения в ожидании")
                            return {"status": "ok"}
                        try:
                            from app.services.office_invite_gate import (
                                ADDRESS_LEAK_RE as _ADDR_LEAK,
                            )
                            from app.services.faq_rules import (
                                ADDRESS_VIA_AVITO_PICKUP_REPLY as _NO_ADDR,
                            )
                            # Адрес в чат Авито не отправляем — блокировка диалога
                            if _ADDR_LEAK.search(invite):
                                invite = _NO_ADDR
                            await avito.send_message(avito_chat_id, invite)
                            _register_bot_message(avito_chat_id, invite)
                            mark_approved(avito_chat_id)
                            clear_pending(avito_chat_id)
                            _activate_human_takeover(avito_chat_id)
                            await _persist_human_takeover(session, avito_chat_id)
                            await _send(
                                "✅ Ответ клиенту отправлен (без адреса — самовывоз через Авито)"
                            )
''',
    "webhook confirm strips address",
)


# conversation_service LLM gate instructions
must_replace(
    CONV,
    '''                    "НЕ называй адрес (Ефимова / Сенная / офис 244) и НЕ приглашай "
                    "приезжать «сейчас» / «в офис», пока продавец не подтвердил приём. "
                    "Адрес клиенту уйдёт отдельно после подтверждения продавца.\\n"
''',
    '''                    "ЗАПРЕЩЕНО называть адрес (Ефимова / Сенная / офис 244) и ориентиры двери — "
                    "Авито блокирует диалог примерно на сутки. Клиенту: оформить самовывоз "
                    "в Авито — адрес откроется в заказе. НЕ зови «приезжайте сейчас» без "
                    "подтверждения продавца.\\n"
''',
    "llm office-gate instruction",
)


# LLM prompts: main address section + earlier mentions
must_replace(
    PROMPT,
    '''- НЕ вставляй адрес сервис-центра в каждый ответ. Адрес давай ТОЛЬКО когда клиент прямо спрашивает "какой адрес?" или "где вы находитесь?"
''',
    '''- ЗАПРЕЩЕНО сообщать адрес сервис-центра, улицу, БЦ, офис, метро и ориентиры двери в чате Авито — после этого Авито блокирует диалог примерно на сутки.
- На «какой адрес?» / «где вы?» отвечай: адрес в чате назвать нельзя; нужно оформить самовывоз в Авито — тогда адрес откроется в заказе.
''',
    "prompt forbid address always",
)


must_replace(
    PROMPT,
    '''Адрес: ул. Ефимова 1/4, Б/Ц «Сенная-4», 2 этаж, офис №244 (м. Сенная Площадь, Санкт-Петербург). Ориентир: серая железная дверь (таблички «Айдасервис» нет)
''',
    '''Адрес в чат Авито НЕ ПИШИ (Ефимова / Сенная / офис 244 и т.п.) — блокировка диалога ~на сутки.
Клиенту на вопрос про адрес: оформить самовывоз в Авито — адрес откроется в заказе.
''',
    "prompt remove literal address",
)


must_replace(
    PROMPT,
    '''--- АДРЕС ---
Вопрос: Какой адрес? / Где вы находитесь? / Как вас найти? / Как добраться?
Ответ: ул. Ефимова 1/4, БЦ «Сенная-4», 2 этаж, офис 244, рядом с м. Сенная Площадь. Ориентир: на втором этаже — серая железная дверь.
''',
    '''--- АДРЕС (ЖЁСТКИЙ ЗАПРЕТ) ---
Вопрос: Какой адрес? / Где вы находитесь? / Как вас найти? / Как добраться?
ЗАПРЕЩЕНО писать улицу, БЦ, офис, метро, дверь.
Ответ: К сожалению, адрес в чате назвать не могу: по новым правилам Авито после этого блокирует диалог примерно на сутки. Чтобы увидеть, откуда забрать лот, оформите в Авито заказ на самовывоз — адрес откроется у вас в заказе.
''',
    "prompt ADDRESS section",
)


must_replace(
    PROMPT,
    '''С 10:00 до 16:00 по Москве (включая субботу и воскресенье) НЕ называй адрес офиса и НЕ зови «приезжайте сейчас», пока продавец не подтвердил приём.
Клиенту: «уточню, можно ли принять — напишу». Адрес/график уходят отдельно после «ок» продавца в Telegram.
После 16:00 — обычные правила (адрес можно назвать).
Если в контексте уже подтвердили визит — можно дать адрес.
''',
    '''С 10:00 до 16:00 по Москве (включая субботу и воскресенье) НЕ зови «приезжайте сейчас», пока продавец не подтвердил приём.
Клиенту: «уточню, можно ли принять — напишу».
Адрес в чат НЕ называй никогда (ни до, ни после 16:00, ни после «ок»): только самовывоз через Авито.
''',
    "prompt office hours no address ever",
)

print("ALL PATCHES APPLIED")
