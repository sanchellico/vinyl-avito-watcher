#!/usr/bin/env python3
from pathlib import Path

gate = Path("/root/avito-bot/app/services/office_invite_gate.py")
src = gate.read_text(encoding="utf-8")
old = '''def is_gate_active(now: Optional[datetime] = None) -> bool:
    """True on Mon–Fri 10:00 ≤ t < 16:00 MSK."""
    now = now or datetime.now(MSK)
    if now.tzinfo is None:
        now = now.replace(tzinfo=MSK)
    else:
        now = now.astimezone(MSK)
    if now.weekday() >= 5:
        return False
    return GATE_HOUR_START <= now.hour < GATE_HOUR_END
'''
new = '''def is_gate_active(now: Optional[datetime] = None) -> bool:
    """True every day 10:00 ≤ t < 16:00 MSK (weekdays and weekends)."""
    now = now or datetime.now(MSK)
    if now.tzinfo is None:
        now = now.replace(tzinfo=MSK)
    else:
        now = now.astimezone(MSK)
    return GATE_HOUR_START <= now.hour < GATE_HOUR_END
'''
if old not in src:
    raise SystemExit("is_gate_active block not found")
src = src.replace(old, new, 1)
src = src.replace(
    "On weekdays 10:00–16:00 MSK the bot must NOT send the office address / visit\n"
    "invite until the seller confirms in Telegram with ok / да / +.\n"
    "After 16:00 and on weekends the gate is off (notify + invite as before).",
    "Every day 10:00–16:00 MSK (including weekends) the bot must NOT send the office\n"
    "address / visit invite until the seller confirms in Telegram with ok / да / +.\n"
    "After 16:00 the gate is off (notify + invite as before).",
)
src = src.replace(
    "Будни 10–16: адрес клиенту уйдёт только после вашего «ок».",
    "10–16 МСК (в т.ч. выходные): адрес клиенту уйдёт только после вашего «ок».",
)
gate.write_text(src, encoding="utf-8")
print("OK office_invite_gate.py")

conv = Path("/root/avito-bot/app/services/conversation_service.py")
c = conv.read_text(encoding="utf-8")
c2 = c.replace(
    "Send address/visit invite, or hold until Telegram ok/да/+ (weekdays 10–16).",
    "Send address/visit invite, or hold until Telegram ok/да/+ (daily 10–16, incl. weekends).",
)
c2 = c2.replace(
    "ВРЕМЕННЫЙ БАРЬЕР ОФИСА (будни 10–16 МСК):\n",
    "ВРЕМЕННЫЙ БАРЬЕР ОФИСА (ежедневно 10–16 МСК, включая выходные):\n",
)
if c2 == c:
    print("WARN conversation_service: no text changes")
else:
    conv.write_text(c2, encoding="utf-8")
    print("OK conversation_service.py")

prompt = Path("/root/avito-bot/app/services/llm_prompts.py")
p = prompt.read_text(encoding="utf-8")
old_p = (
    "--- БАРЬЕР ОФИСА (БУДНИ 10–16 МСК) ---\n"
    "В будни с 10:00 до 16:00 по Москве НЕ называй адрес офиса и НЕ зови «приезжайте сейчас», пока продавец не подтвердил приём.\n"
    "Клиенту: «уточню, можно ли принять — напишу». Адрес/график уходят отдельно после «ок» продавца в Telegram.\n"
    "После 16:00 и в выходные — обычные правила (адрес можно назвать).\n"
    "Если в контексте уже подтвердили визит — можно дать адрес.\n"
)
new_p = (
    "--- БАРЬЕР ОФИСА (ЕЖЕДНЕВНО 10–16 МСК, В Т.Ч. ВЫХОДНЫЕ) ---\n"
    "С 10:00 до 16:00 по Москве (включая субботу и воскресенье) НЕ называй адрес офиса и НЕ зови «приезжайте сейчас», пока продавец не подтвердил приём.\n"
    "Клиенту: «уточню, можно ли принять — напишу». Адрес/график уходят отдельно после «ок» продавца в Telegram.\n"
    "После 16:00 — обычные правила (адрес можно назвать).\n"
    "Если в контексте уже подтвердили визит — можно дать адрес.\n"
)
if old_p not in p:
    raise SystemExit("llm_prompts block not found")
prompt.write_text(p.replace(old_p, new_p, 1), encoding="utf-8")
print("OK llm_prompts.py")
