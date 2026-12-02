#!/usr/bin/env python3
from app.services.faq_rules import (
    is_phone_listing,
    _pickup_discount_price,
    answer_pickup_item_price,
)

assert is_phone_listing("Телефоны", "iPhone 14 Pro Max 256GB")
assert is_phone_listing("Телефоны-Мобильные телефоны", "iPhone 12")
assert not is_phone_listing("Аксессуары-Запчасти", "Дисплей iPhone 14 Pro Max")
assert not is_phone_listing("Аксессуары-Запчасти", "Аккумулятор iPhone 11")
assert is_phone_listing("", "iPhone 14 Pro Max 128GB Purple")
assert not is_phone_listing("", "Дисплей iPhone 14 Pro Max оригинал")

phone = _pickup_discount_price(
    "37600", category="Телефоны", title="iPhone 14 Pro Max"
)
assert phone == 36100, phone  # 37600 - 1500

part = _pickup_discount_price(
    "7500", category="Аксессуары-Запчасти", title="Дисплей iPhone 12"
)
assert part == 7000, part  # ~6.5%

part2 = _pickup_discount_price(
    "37600", category="Аксессуары-Запчасти", title="Дисплей iPhone 14 Pro Max"
)
assert part2 == 35200, part2  # 6.5% of 37600 = 2400

r = answer_pickup_item_price(
    "а сколько при самовывозе?",
    price="37 600 ₽",
    category="Телефоны",
    title="iPhone 14 Pro Max 256",
)
assert r == "При самовывозе — 36100 ₽.", r

r2 = answer_pickup_item_price(
    "а сколько при самовывозе?",
    price="7500",
    category="Аксессуары-Запчасти",
    title="Аккумулятор iPhone 11",
)
assert r2 == "При самовывозе — 7000 ₽.", r2

print("SMOKE OK", phone, part, part2, r, r2)
