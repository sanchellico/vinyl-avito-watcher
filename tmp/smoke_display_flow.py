#!/usr/bin/env python3
from app.services.faq_rules import (
    is_display_stock_request,
    display_module_confirm_question,
    display_catalog_query,
    format_display_catalog_block,
    answer_display_module_confirm_followup,
    is_motherboard_stock_request,
    DISPLAY_CATALOG_INTRO,
)

msg = "У вас есть экран для 14 Pro?"
assert is_display_stock_request(msg), msg
assert not is_motherboard_stock_request(msg)
assert not is_display_stock_request("есть в наличии?")
assert not is_display_stock_request("можно переклей стекла на 14 pro?")

q = display_module_confirm_question(msg)
assert q and "дисплейный модуль для iPhone 14 Pro" in q, q
print("confirm:", q)

hist = [{"role": "assistant", "content": q}]
assert answer_display_module_confirm_followup("да", hist) == "__SEARCH__"
assert answer_display_module_confirm_followup("верно", hist) == "__SEARCH__"
assert "стекло" in (answer_display_module_confirm_followup("нет", hist) or "")

assert display_catalog_query("да", hist) == "дисплей iphone 14 pro"

block = format_display_catalog_block(
    [{"title": "Дисплей 14 Pro", "price": 9000, "url": "https://x"}]
)
assert DISPLAY_CATALOG_INTRO in block
assert "https://x" in block
print("SMOKE OK")
print(block)
