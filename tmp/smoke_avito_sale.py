#!/usr/bin/env python3
import sys
sys.path.insert(0, "/app")
from app.services.faq_rules import (
    answer_install_total_followup,
    answer_parts_price_bargain,
    answer_avito_sale_price_correction,
    extract_client_sum_expression,
)

title = "Шлейф беспроводной зарядки iPhone 14 Plus оригинал"
hist_base = [
    {"role": "user", "content": "А сколько стоит установка?"},
    {
        "role": "assistant",
        "content": "Стоимость замены — 3000 ₽ плюс стоимость запчасти. Если меняют несколько деталей сразу — скидка на работу.",
    },
]

print("sum", extract_client_sum_expression("Получается 2125+3000?"))

r1 = answer_install_total_followup(
    message="Получается 2125+3000?",
    title=title,
    description="",
    price="2500",
    history=hist_base,
)
print("confirm_sum:", r1)

hist2 = hist_base + [
    {"role": "user", "content": "Получается 2125+3000?"},
    {"role": "assistant", "content": "Да, 5 500 ₽."},
]
r2 = answer_avito_sale_price_correction("5125₽ же )", hist2, title=title)
print("sale_corr:", r2)

r3 = answer_install_total_followup(
    message="5125₽ же )",
    title=title,
    description="",
    price="2500",
    history=hist2,
)
print("total_after:", r3)

r4 = answer_parts_price_bargain("5125₽ же )", hist2, title)
print("parts:", r4)

# Non-install sale correction
hist3 = [
    {"role": "assistant", "content": "При самовывозе — 7 000 ₽."},
]
r5 = answer_avito_sale_price_correction(
    "в объявлении 6125 со скидкой", hist3, title=title
)
print("pickup_sale:", r5)
