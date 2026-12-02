#!/usr/bin/env python3
import asyncio
from sqlalchemy import text
from app.core.database import engine
from app.services.faq_rules import (
    answer_face_id_price_range,
    answer_rear_glass_service_quote,
    is_rear_glass_service_price_question,
    is_one_piece_rear_glass_model,
    _has_face_id_topic,
    _REAR_GLASS_SERVICE_RE,
    _t,
)

msg = "В сколько стоит заменить заднюю панель на iPhone 14? 🤔"
print("rear_q", is_rear_glass_service_price_question(msg))
print("rear_re", bool(_REAR_GLASS_SERVICE_RE.search(_t(msg))))
q = answer_rear_glass_service_quote(msg)
print("quote", q)
print("one_piece 14", is_one_piece_rear_glass_model("iphone 14"))
print("one_piece 14 plus", is_one_piece_rear_glass_model("iphone 14 plus"))
print("one_piece 14 pro", is_one_piece_rear_glass_model("iphone 14 pro"))
print("one_piece 15", is_one_piece_rear_glass_model("iphone 15"))
print("face_topic msg", _has_face_id_topic(_t(msg)))


async def main():
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                text(
                    """
            SELECT c.avito_chat_id, i.title, m.content, m.sender_type, m.created_at
            FROM conversations c
            LEFT JOIN items i ON i.id = c.item_id
            LEFT JOIN messages m ON m.conversation_id = c.id
            WHERE c.avito_chat_id LIKE 'u2i-lTkNkPIg%'
            ORDER BY m.created_at
            """
                )
            )
        ).all()
        title = None
        hist = []
        for r in rows:
            title = r[1]
            print(f"[{r[4]}] {r[3]}: {(r[2] or '')[:200]}")
            if r[3] == "USER":
                hist.append({"role": "user", "content": r[2]})
            elif r[3] == "BOT":
                hist.append({"role": "assistant", "content": r[2]})
        print("TITLE", title)
        print(
            "face_range",
            answer_face_id_price_range(msg, history=hist[:-1], title=title or ""),
        )


asyncio.run(main())
