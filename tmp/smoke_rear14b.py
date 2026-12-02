#!/usr/bin/env python3
from app.services.faq_rules import (
    answer_face_id_price_range,
    answer_rear_glass_service_quote,
    is_rear_glass_service_price_question,
)

msg = "В сколько стоит заменить заднюю панель на iPhone 14? 🤔"
title = "Ремонт iPhone с выездом, ремонт Face ID, сложный"
print("rear_q", is_rear_glass_service_price_question(msg))
print("face", answer_face_id_price_range(msg, history=[], title=title))
q = answer_rear_glass_service_quote(msg)
print("quote", q)

msg13 = "сколько стоит заменить заднюю крышку на iPhone 13 Pro"
q13 = answer_rear_glass_service_quote(msg13)
print("quote13", q13)
