#!/usr/bin/env python3
"""Visit-closed notice: two duty phrases, random pick + LLM choice."""
from pathlib import Path

TN = Path("/root/avito-bot/app/services/temp_notice_service.py")
CS = Path("/root/avito-bot/app/services/conversation_service.py")

tn = TN.read_text(encoding="utf-8")
cs = CS.read_text(encoding="utf-8")

# --- temp_notice_service: import random ---
if "\nimport random\n" not in tn:
    tn = tn.replace("import json\n", "import json\nimport random\n", 1)

OLD_BUILD = '''def build_visit_notice(return_dt: datetime) -> str:
    """Client wants to visit / pickup."""
    return (
        "К сожалению, сейчас меня нет в городе — в офисе принять не смогу. "
        f"Приехать в мастерскую или отправить заказ смогу только "
        f"{weekday_from(return_dt)} ({format_date_ru(return_dt)})."
    )
'''

NEW_BUILD = '''def build_visit_notice(return_dt: datetime) -> str:
    """Client wants to visit / pickup — variant A (classic)."""
    return (
        "К сожалению, сейчас меня нет в городе — в офисе принять не смогу. "
        f"Приехать в мастерскую или отправить заказ смогу только "
        f"{weekday_from(return_dt)} ({format_date_ru(return_dt)})."
    )


def build_visit_notice_alt(return_dt: datetime) -> str:
    """Client wants to visit / pickup — variant B (no point coming)."""
    return (
        "К сожалению, подъезжать смысла нет — в офисе никого не будет. "
        f"Приехать в мастерскую или отправить заказ смогу только "
        f"{weekday_from(return_dt)} ({format_date_ru(return_dt)})."
    )


def visit_notice_variants(return_dt: datetime) -> list[str]:
    """Both duty phrases for LLM / random send."""
    return [
        build_visit_notice(return_dt),
        build_visit_notice_alt(return_dt),
    ]


def pick_visit_notice(return_dt: datetime) -> str:
    """Random duty phrase (old ↔ new)."""
    return random.choice(visit_notice_variants(return_dt))


def get_return_dt() -> Optional[datetime]:
    """Return morning while notice is active, else None."""
    r = _client()
    try:
        payload = _decode_payload(r.get(KEY))
    finally:
        r.close()
    if not payload:
        return None
    raw_date = payload.get("return_date")
    if not raw_date:
        return None
    try:
        return datetime.fromisoformat(raw_date).replace(tzinfo=MSK)
    except ValueError:
        return None
'''

if OLD_BUILD not in tn:
    raise SystemExit("FAIL: build_visit_notice not found")
tn = tn.replace(OLD_BUILD, NEW_BUILD, 1)

OLD_GET = '''def get_temp_notice() -> Optional[str]:
    r = _client()
    try:
        payload = _decode_payload(r.get(KEY))
        return payload["text"] if payload else None
    finally:
        r.close()
'''

NEW_GET = '''def get_temp_notice() -> Optional[str]:
    """Visit notice while closed. Randomly picks classic ↔ alt when date known."""
    r = _client()
    try:
        payload = _decode_payload(r.get(KEY))
    finally:
        r.close()
    if not payload:
        return None
    raw_date = payload.get("return_date")
    if raw_date:
        try:
            dt = datetime.fromisoformat(raw_date).replace(tzinfo=MSK)
            return pick_visit_notice(dt)
        except ValueError:
            pass
    return payload.get("text")
'''

if OLD_GET not in tn:
    raise SystemExit("FAIL: get_temp_notice not found")
tn = tn.replace(OLD_GET, NEW_GET, 1)

# set_temp_notice empty text → pick_visit_notice
tn = tn.replace(
    "    if not text:\n        text = build_visit_notice(until)\n",
    "    if not text:\n        text = pick_visit_notice(until)\n",
    1,
)

TN.write_text(tn, encoding="utf-8")
print("OK temp_notice_service.py")

# --- conversation_service: after address photo — just notice, no double concat ---
OLD_AFTER = '''                # Режим отсутствия: не приглашать подъехать — сразу notice
                _after_photo = ADDRESS_AFTER_PHOTO_TEXT
                if _temp_notice:
                    _after_photo = (
                        f"{_temp_notice} "
                        "Завтра подъезжать смысла нет — в офисе никого не будет."
                    )
                after.append(
                    {"type": "text", "content": _after_photo}
                )
'''

NEW_AFTER = '''                # Режим отсутствия: дежурная фраза (classic ↔ alt), не «подъезжайте»
                _after_photo = (
                    _temp_notice if _temp_notice else ADDRESS_AFTER_PHOTO_TEXT
                )
                after.append(
                    {"type": "text", "content": _after_photo}
                )
'''

if OLD_AFTER not in cs:
    raise SystemExit("FAIL: after_photo closed block not found")
cs = cs.replace(OLD_AFTER, NEW_AFTER, 1)

# --- LLM: two variants to choose from ---
OLD_LLM = '''        try:
            from app.services.temp_notice_service import get_temp_notice, get_return_phrase
            _tn = get_temp_notice()
            if _tn:
                _ret = get_return_phrase() or "в день возвращения"
                system_content += (
                    "\\n\\nВРЕМЕННЫЙ РЕЖИМ (ОБЯЗАТЕЛЬНО СОБЛЮДАТЬ):\\n"
                    f"{_tn}\\n"
                    f"Меня нет в городе, вернусь {_ret}. Не предлагай приехать / забрать раньше этой даты. "
                    "Не называй обычный график работы и не называй другой день возврата. "
                    f"Если спрашивают про доставку — Авито-доставку можно оформлять, отправка {_ret}.\\n"
                    "ЗАПРЕЩЕНО писать «отправлю в ближайшее время», «постараюсь сегодня», «крайний срок — завтра». "
                    f"На «оплатил» / «когда отправите» отвечай: можно оформить доставку сейчас, отправка {_ret}.\\n"
                )
        except Exception:
            pass
'''

NEW_LLM = '''        try:
            from app.services.temp_notice_service import (
                get_temp_notice,
                get_return_phrase,
                get_return_dt,
                visit_notice_variants,
            )
            _tn = get_temp_notice()
            if _tn:
                _ret = get_return_phrase() or "в день возвращения"
                _rdt = get_return_dt()
                _variants = visit_notice_variants(_rdt) if _rdt else [_tn]
                if len(_variants) >= 2:
                    _duty = (
                        "Дежурные фразы про отсутствие (выбери ОДИН вариант случайно, "
                        "не смешивай и не переписывай дату):\\n"
                        f"1) {_variants[0]}\\n"
                        f"2) {_variants[1]}\\n"
                    )
                else:
                    _duty = f"Дежурная фраза: {_tn}\\n"
                system_content += (
                    "\\n\\nВРЕМЕННЫЙ РЕЖИМ (ОБЯЗАТЕЛЬНО СОБЛЮДАТЬ):\\n"
                    f"{_duty}"
                    f"Меня нет в городе, вернусь {_ret}. Не предлагай приехать / забрать раньше этой даты. "
                    "Не называй обычный график работы и не называй другой день возврата. "
                    f"Если спрашивают про доставку — Авито-доставку можно оформлять, отправка {_ret}.\\n"
                    "ЗАПРЕЩЕНО писать «отправлю в ближайшее время», «постараюсь сегодня», «крайний срок — завтра». "
                    f"На «оплатил» / «когда отправите» отвечай: можно оформить доставку сейчас, отправка {_ret}.\\n"
                )
        except Exception:
            pass
'''

if OLD_LLM not in cs:
    raise SystemExit("FAIL: LLM temp notice block not found")
cs = cs.replace(OLD_LLM, NEW_LLM, 1)

CS.write_text(cs, encoding="utf-8")
print("OK conversation_service.py")
