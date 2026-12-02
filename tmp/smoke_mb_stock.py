#!/usr/bin/env python3
from app.services.faq_rules import (
    is_motherboard_stock_request,
    motherboard_catalog_query,
    format_motherboard_catalog_block,
    pick_cheapest_catalog_item,
    answer_motherboard_purpose_followup,
    MOTHERBOARD_PURPOSE_Q,
    MOTHERBOARD_WORKING_REPLY,
    availability_glance_reply,
)

msg = "Слушай у тебя плата есть iPhone 12?"
assert is_motherboard_stock_request(msg), msg
assert not is_motherboard_stock_request("есть в наличии?")
assert not is_motherboard_stock_request("когда оплата?")
assert motherboard_catalog_query(msg) == "материнская плата iphone 12"

results = [
    {"title": "Плата A", "price": 5000, "url": "https://a"},
    {"title": "Плата B", "price": 3200, "url": "https://b"},
    {"title": "Плата C", "price": 4100, "url": "https://c"},
]
block = format_motherboard_catalog_block(results)
assert "Может, что-то из этого ещё осталось" in block
assert MOTHERBOARD_PURPOSE_Q in block
assert "https://b" in block
cheap = pick_cheapest_catalog_item(results)
assert cheap["url"] == "https://b"

hist = [{"role": "assistant", "content": block}]
assert answer_motherboard_purpose_followup("для swap", hist) == "__SWAP__"
assert answer_motherboard_purpose_followup("свап", hist) == "__SWAP__"
assert answer_motherboard_purpose_followup("рабочая", hist) == MOTHERBOARD_WORKING_REPLY
assert "70%" in MOTHERBOARD_WORKING_REPLY
assert "Face ID" in MOTHERBOARD_WORKING_REPLY
assert "неделя" in MOTHERBOARD_WORKING_REPLY

# Glance still works for plain availability
g = availability_glance_reply("есть?", "Дисплей iPhone 12", "")
assert g
print("SMOKE OK")
print(block[:200])
