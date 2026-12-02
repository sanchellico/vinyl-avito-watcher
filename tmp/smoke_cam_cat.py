#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine
from app.services.faq_rules import (
    is_camera_catalog_request,
    camera_catalog_query,
    answer_main_camera_availability,
    needs_camera_type_clarify,
    filter_camera_catalog_results,
    format_camera_catalog_block,
)

hist = [
    {"role": "user", "content": "есть у вас запчасти на 13 про макс?"},
    {"role": "assistant", "content": "подскажите что нужно"},
    {
        "role": "user",
        "content": "Ну получается нужна камера новая задняя, и щас скину видео",
    },
]


async def main():
    print("is_cat", is_camera_catalog_request(hist[-1]["content"], hist))
    print("query", camera_catalog_query(hist[-1]["content"], hist))
    print("mca", answer_main_camera_availability(hist[-1]["content"]))
    print(
        "bare clarify",
        needs_camera_type_clarify("Есть камера на iPhone 13 Pro Max еще?"),
    )
    print(
        "typed",
        is_camera_catalog_request("есть основная камера на 13 pro max?"),
    )
    print(
        "price follow",
        is_camera_catalog_request(
            "Сколько стоит",
            hist + [{"role": "assistant", "content": "да в наличии"}],
        ),
    )
    q = camera_catalog_query(hist[-1]["content"], hist)
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text(
                    """
            SELECT title, price_rub, url FROM items
            WHERE is_active = true
              AND title ILIKE '%основная камера%'
              AND title ILIKE '%13%'
              AND title ILIKE '%max%'
            ORDER BY price_rub LIMIT 5
            """
                )
            )
        ).all()
        results = [
            {"title": r[0], "price": r[1], "url": r[2]} for r in rows
        ]
        results = filter_camera_catalog_results(results, "main")
        print("block:\n", format_camera_catalog_block(results))
        print("query was", q)


asyncio.run(main())
