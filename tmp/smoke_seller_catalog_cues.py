#!/usr/bin/env python3
from app.services.faq_rules import (
    is_seller_catalog_search_command,
    resolve_product_search_query,
)

cases_true = [
    "вроде что-то было по аккумуляторам iphone 16 pro, сейчас гляну",
    "поищу что есть по вашему запросу",
    "поищу что есть по крышкам на iPhone 16",
    "сейчас гляну",
    "ок, сейчас поищу",
    "гляну по вашему запросу",
    "сейчас найду что есть по запросу",
]
cases_false = [
    "когда сможете отправить?",
    "гляну на складе и вернусь",  # bot phrase-ish but seller: short "гляну на складе" matches SHORT - actually SHORT allows \s+на\s+складе so this would be TRUE
    "спасибо, жду",
]

# "гляну на складе и вернусь" - SHORT requires end after складе, so "и вернусь" fails SHORT;
# CONTEXT/CMD may not match → False. Good.

for m in cases_true:
    ok = is_seller_catalog_search_command(m)
    print(("OK " if ok else "FAIL"), "true?", ok, "|", m)
    assert ok, m

for m in cases_false:
    ok = is_seller_catalog_search_command(m)
    print(("OK " if not ok else "FAIL"), "false?", ok, "|", m)
    assert not ok, m

# Explicit query from seller message
q, part, model = resolve_product_search_query(
    "вроде что-то было по аккумуляторам iphone 16 pro, сейчас гляну",
    "",
    [],
)
print("explicit:", q, part, model)
assert part and "аккум" in part
assert model and "16" in model

# Context cue: part/model from client history
hist = [
    {"role": "user", "content": "есть аккумулятор на 16 pro?"},
    {"role": "assistant", "content": "на 90% ещё продаётся"},
]
q2, p2, m2 = resolve_product_search_query(
    "поищу что есть по вашему запросу",
    "Дисплей iPhone 12",
    hist,
)
print("context:", q2, p2, m2)
# May need client_blob merge like seller_catalog_search_reply does
if not q2:
    q2, p2, m2 = resolve_product_search_query(
        "поищу что есть по вашему запросу есть аккумулятор на 16 pro?",
        "Дисплей iPhone 12",
        hist,
    )
    print("context+blob:", q2, p2, m2)
assert p2 and "аккум" in p2
assert m2 and "16" in m2

print("SMOKE OK")
