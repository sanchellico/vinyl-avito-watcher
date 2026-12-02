#!/usr/bin/env python3
from app.services.faq_rules import (
    answer_install_total_followup,
    answer_parts_price_bargain,
    _bare_price_offer,
    _extract_client_price_offer,
    is_install_service_context,
    _history_has_install_quote,
    BARGAIN_RE,
    INSTALL_TOTAL_CONFIRM_RE,
    is_parts_price_bargain,
)

hist = [
    {"role": "user", "content": "А сколько стоит установка?"},
    {
        "role": "assistant",
        "content": "Стоимость замены — 3000 ₽ плюс стоимость запчасти. Если меняют несколько деталей сразу — скидка на работу.",
    },
    {"role": "user", "content": "Получается 2125+3000?"},
    {"role": "assistant", "content": "Да, 5 500 ₽."},
    {"role": "user", "content": "5125₽ же )"},
]
msg = "5125₽ же )"
print("offer", _extract_client_price_offer(msg), _bare_price_offer(msg))
print("confirm", bool(INSTALL_TOTAL_CONFIRM_RE.search(msg.lower())))
print("bargain", bool(BARGAIN_RE.search(msg.lower())))
print(
    "install_ctx",
    is_install_service_context(
        msg, "Шлейф беспроводной зарядки iPhone 14 Plus", hist
    ),
)
print("has_quote", _history_has_install_quote(hist))
print(
    "total",
    answer_install_total_followup(
        message=msg,
        title="Шлейф беспроводной зарядки iPhone 14 Plus оригинал",
        description="",
        price="2500",
        history=hist,
    ),
)
print("is_parts", is_parts_price_bargain(msg, hist, "Шлейф"))
print("parts", answer_parts_price_bargain(msg, hist, "Шлейф"))

# Also test 2125+3000 confirm path
msg2 = "Получается 2125+3000?"
print(
    "confirm2",
    answer_install_total_followup(
        message=msg2,
        title="Шлейф беспроводной зарядки iPhone 14 Plus оригинал",
        description="",
        price="2500",
        history=hist[:-2],
    ),
)
