#!/usr/bin/env python3
import asyncio
import sys

sys.path.insert(0, "/app")
from app.services.faq_rules import (
    is_display_stock_request,
    answer_display_module_confirm_followup,
    display_catalog_query,
    is_housing_stock_request,
)
from app.services.avito_service import AvitoService

title = "Корпус iPhone 13 оригинал в сборе"
hist = [
    {"role": "user", "content": "У меня кстати еще и дисплей разбит"},
    {
        "role": "assistant",
        "content": "Правильно ли я понимаю, что вас интересует дисплейный модуль для iPhone 13?",
    },
]

for m in [
    "Может есть у вас тоже",
    "Найдется экран?",
    "Да",
    "да есть",
]:
    print(
        repr(m),
        "follow",
        answer_display_module_confirm_followup(m, hist),
        "disp_req",
        is_display_stock_request(m, title=title, history=hist),
        "hous",
        is_housing_stock_request(m, title, ""),
    )

print("query", display_catalog_query("Найдется экран?", hist, title=title))


async def main():
    a = AvitoService()
    q = display_catalog_query("", hist, title=title)
    print("search q", q)
    res = await a.search_items(q, limit=10)
    print("n", len(res or []))
    for r in (res or [])[:5]:
        print("-", r.get("title"), r.get("price"))


asyncio.run(main())
