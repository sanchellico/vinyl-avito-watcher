#!/usr/bin/env python3
"""Housing «в наличии?» → fixed: должен быть, да + Авито Доставка."""
from pathlib import Path

faq = Path("/root/avito-bot/app/services/faq_rules.py")
ft = faq.read_text(encoding="utf-8")

block = '''
HOUSING_AVAIL_REPLY = (
    "Должен быть, да. Можете заказать Авито Доставкой."
)


def answer_housing_availability(
    message: str = "",
    title: str = "",
    description: str = "",
) -> Optional[str]:
    """Голое «в наличии?» / «не продали?» на лоте корпуса — без уточнения модели.

    Поиск другого корпуса («корпус на 14», «а красный есть?») — не сюда.
    """
    if not is_housing_listing(title, description):
        return None
    t = _t(message)
    if not t or len(t) > 160:
        return None
    if listing_temporarily_unavailable(title, description):
        return None  # OOS — общий glance
    if not (
        AVAILABILITY_Q_RE.search(t)
        or re.search(r"не\\s+продали|ещ[её]\\s+есть", t)
    ):
        return None
    # Явный поиск другого/варианта корпуса — старый confirm/каталог flow
    if extract_requested_housing_color(t) and re.search(
        r"есть|найд|ищу|нужн|хотел", t
    ):
        return None
    msg_model = _extract_model_from_texts(message or "")
    title_model = _extract_model_from_texts(title or "")
    if msg_model and title_model:
        nm = re.sub(r"\\s+", " ", _normalize_model_text(msg_model)).strip()
        nt = re.sub(r"\\s+", " ", _normalize_model_text(title_model)).strip()
        if nm and nt and nm != nt:
            return None
    if _HOUSING_STOCK_PART_RE.search(t) and re.search(
        r"на\\s+(?:айфон|iphone|\\d)|для\\s+(?:айфон|iphone|\\d)|друг\\w*\\s+корпус|ещё\\s+корпус|еще\\s+корпус",
        t,
    ):
        return None
    return HOUSING_AVAIL_REPLY

'''

if "HOUSING_AVAIL_REPLY" not in ft:
    anchor = "def is_housing_stock_request("
    if anchor not in ft:
        raise SystemExit("is_housing_stock_request not found")
    ft = ft.replace(anchor, block + "\n" + anchor, 1)
    faq.write_text(ft, encoding="utf-8")
    print("OK faq housing avail")
else:
    print("SKIP faq")

cs = Path("/root/avito-bot/app/services/conversation_service.py")
ct = cs.read_text(encoding="utf-8")

if "answer_housing_availability" not in ct:
    ct = ct.replace(
        "    is_housing_stock_request,\n",
        "    is_housing_stock_request,\n"
        "    answer_housing_availability,\n",
        1,
    )
    old = '''        if not is_housing_stock_request(
            current_message, title, description
        ):
            return None

        q = housing_confirm_question(current_message, title)
        if not q:
            return {"text": f"{greeting_prefix}{HOUSING_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}
'''
    new = '''        # «В наличии?» на лоте корпуса — сразу доставка, без уточнения модели
        hous_avail = answer_housing_availability(
            current_message, title, description
        )
        if hous_avail:
            return {"text": f"{greeting_prefix}{hous_avail}"}

        if not is_housing_stock_request(
            current_message, title, description
        ):
            return None

        q = housing_confirm_question(current_message, title)
        if not q:
            return {"text": f"{greeting_prefix}{HOUSING_NEED_MODEL}"}
        return {"text": f"{greeting_prefix}{q}"}
'''
    if old not in ct:
        raise SystemExit("housing final branch not found")
    ct = ct.replace(old, new, 1)
    cs.write_text(ct, encoding="utf-8")
    print("OK wire")
else:
    print("SKIP wire")

print("DONE")
