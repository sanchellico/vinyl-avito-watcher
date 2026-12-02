#!/usr/bin/env python3
from app.services.faq_rules import (
    wants_housing_and_display_install,
    wants_housing_and_rear_cover_install,
    answer_housing_rear_cover_combo_install,
    answer_display_intact_aside,
    answer_install_pricing,
    answer_rear_glass_service_quote,
    is_display_stock_request,
)

title = "Корпус iPhone 15 plus рама оригинал со шлейфами"
price = "7300"
hist = [
    {"role": "user", "content": "А крышка есть зеленая ?"},
    {"role": "assistant", "content": "Вот варианты по корпусу..."},
    {"role": "user", "content": "Крышку надо"},
    {
        "role": "assistant",
        "content": "Задняя крышка iPhone 15 plus оригинал в сборе — 7600₽",
    },
    {"role": "user", "content": "Заднее стекло"},
    {
        "role": "assistant",
        "content": "Замена задней крышки/панели на iPhone 15 Plus — ориентир около 5 000 ₽.",
    },
]

print(
    "intact stock?",
    is_display_stock_request("Дисплей на удивление выжил", title, hist),
)
print(
    "aside:",
    (answer_display_intact_aside("Дисплей на удивление выжил", title, "", price, hist) or "")[
        :200
    ],
)
print()
h2 = hist + [
    {"role": "user", "content": "Дисплей на удивление выжил"},
    {"role": "user", "content": "Корпус и крышка"},
]
print(
    "wants display combo?",
    wants_housing_and_display_install("Сколько вместе с работами", title, h2),
)
print(
    "wants cover combo?",
    wants_housing_and_rear_cover_install("Сколько вместе с работами", title, h2),
)
print(
    "quote:",
    (
        answer_housing_rear_cover_combo_install(
            "Сколько вместе с работами", title, "", price, h2
        )
        or ""
    )[:280],
)
print()
print(
    "5000 ask:",
    (
        answer_install_pricing(
            message="5000₽ работа и + запчасти ?",
            title=title,
            price=price,
            history=h2 + [{"role": "user", "content": "Корпус и заднюю крышку"}],
        )
        or ""
    )[:280],
)
print()
print(
    "rear alone after combo intent:",
    answer_rear_glass_service_quote("И заднюю панель еще", title, h2),
)
print(
    "panel+housing:",
    (
        answer_housing_rear_cover_combo_install(
            "Корпус и заднюю крышку", title, "", price, h2
        )
        or ""
    )[:240],
)
