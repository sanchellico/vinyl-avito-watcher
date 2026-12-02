#!/usr/bin/env python3
from pathlib import Path

p = Path("/root/avito-bot/app/services/part_waitlist_service.py")
t = p.read_text(encoding="utf-8")
old = '''def build_client_message(req: Dict[str, Any], item: Dict[str, Any]) -> str:
    part = req.get("part") or "запчасть"
    model = req.get("model") or ""
    color = (req.get("color") or "").strip()
    pretty = model
    if pretty.lower().startswith("iphone"):
        pretty = "iPhone" + pretty[6:]
    title = (item.get("title") or "").strip()
    url = (item.get("url") or "").strip()
    price = item.get("price_rub")
    price_s = f"{int(price)} ₽" if price is not None else ""

    if color and part in ("корпус", "крышк"):
        lines = [
            f"Добрый день! Актуально ли ещё по корпусу {pretty} — "
            f"есть вот такой вариант в {color} цвете?"
        ]
'''
new = '''_COLOR_PREPOSITIONAL = {
    "чёрный": "чёрном",
    "черный": "чёрном",
    "белый": "белом",
    "синий": "синем",
    "зелёный": "зелёном",
    "зеленый": "зелёном",
    "красный": "красном",
    "золотой": "золотом",
    "розовый": "розовом",
    "фиолетовый": "фиолетовом",
    "титан": "титановом",
    "серый": "сером",
}


def _color_prep(color: str) -> str:
    c = (color or "").strip().lower()
    return _COLOR_PREPOSITIONAL.get(c, c)


def build_client_message(req: Dict[str, Any], item: Dict[str, Any]) -> str:
    part = req.get("part") or "запчасть"
    model = req.get("model") or ""
    color = (req.get("color") or "").strip()
    pretty = model
    if pretty.lower().startswith("iphone"):
        pretty = "iPhone" + pretty[6:]
    title = (item.get("title") or "").strip()
    url = (item.get("url") or "").strip()
    price = item.get("price_rub")
    price_s = f"{int(price)} ₽" if price is not None else ""

    if color and part in ("корпус", "крышк"):
        lines = [
            f"Добрый день! Актуально ли ещё по корпусу {pretty} — "
            f"есть вот такой вариант в {_color_prep(color)} цвете?"
        ]
'''
if old not in t:
    raise SystemExit("block not found")
p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("OK")
